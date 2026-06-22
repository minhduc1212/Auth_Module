import os
from fastapi import FastAPI, Depends, HTTPException, status, Body, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from datetime import datetime

from database import engine, Base, get_db
from models import User
from schemas import (
    UserCreate,
    UserResponse,
    LoginRequest,
    Token,
    PasswordResetRequest,
    PasswordResetConfirm
)
from auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user,
    create_password_reset_token
)
from email_service import send_reset_password_email

# Import other routers
import passkey
import admin
import oauth

# Automatically create all tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Authentication and Passkey Module", version="1.0.0")

# Setup CORS for development with Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount sub-routers
app.include_router(oauth.router) # /api/auth/oauth
app.include_router(passkey.router) # /api/passkey
app.include_router(admin.router) # /api/admin

# Traditional Authentication Endpoints
@app.post("/api/auth/register", response_model=UserResponse)
def register(
    body: UserCreate,
    db: Session = Depends(get_db)
):
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == body.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered"
        )
        
    # First user registered gets the admin role automatically for convenience
    user_count = db.query(User).count()
    role = "admin" if user_count == 0 else "user"
    
    hashed_password = get_password_hash(body.password)
    new_user = User(
        email=body.email,
        hashed_password=hashed_password,
        full_name=body.full_name,
        role=role,
        status="active"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/api/auth/login", response_model=Token)
def login(
    body: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not user.hashed_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password"
        )
        
    if not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password"
        )
        
    if user.status == "suspended":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account has been suspended"
        )
        
    access_token = create_access_token(data={"sub": user.email, "user_id": user.id, "role": user.role})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

@app.get("/api/auth/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@app.post("/api/auth/forgot-password")
def forgot_password(
    request: Request,
    body: PasswordResetRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == body.email).first()
    if not user:
        # Avoid user enumeration by returning success anyway
        return {"status": "success", "message": "If the email exists, a reset link has been generated."}
        
    token, expires = create_password_reset_token()
    user.reset_token = token
    user.reset_token_expires = expires
    db.commit()
    
    # Send email
    origin = request.headers.get("origin") or "http://localhost:5173"
    send_reset_password_email(user.email, token, origin)
    
    return {
        "status": "success", 
        "message": "If the email exists, a reset link has been generated.",
        # Dev helper to let frontend grab the token easily in development environment
        "dev_token_bypass": token 
    }

@app.post("/api/auth/reset-password")
def reset_password(
    body: PasswordResetConfirm,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.reset_token == body.token,
        User.reset_token_expires > datetime.utcnow()
    ).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
        
    user.hashed_password = get_password_hash(body.new_password)
    user.reset_token = None
    user.reset_token_expires = None
    db.commit()
    
    return {"status": "success", "message": "Password has been reset successfully"}

# Serve frontend build static files (Vite output)
dist_path = os.path.join(os.path.dirname(__file__), "frontend", "dist")

if os.path.exists(dist_path):
    app.mount("/assets", StaticFiles(directory=os.path.join(dist_path, "assets")), name="static")
    
    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str):
        # API requests should bypass static mount
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        # Serve the single page index.html for all other routes (Vite routing support)
        index_file = os.path.join(dist_path, "index.html")
        return FileResponse(index_file)
else:
    print(f"\n[WARNING] Frontend production folder '{dist_path}' was not found.")
    print("Launch Vite development server with 'npm run dev' inside the 'frontend' folder,")
    print("or run 'npm run build' inside 'frontend' to compile and serve statically from FastAPI.\n")
