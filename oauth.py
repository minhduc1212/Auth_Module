import os
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User, OAuthAccount
from schemas import OAuthRequest, Token, UserResponse
from auth import create_access_token
import httpx

router = APIRouter(prefix="/api/auth", tags=["auth"])

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET")

@router.get("/oauth/config")
def get_oauth_config():
    return {
        "google_client_id": GOOGLE_CLIENT_ID or None,
        "github_client_id": GITHUB_CLIENT_ID or None
    }


async def exchange_google_code(code: str, redirect_uri: str) -> dict:
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET or code.startswith("mock_"):
        # Mock mode for easy testing
        print("Using Mock Google Authentication Flow...")
        return {
            "id": "google-mock-id-12345",
            "email": "google-dev-user@example.com",
            "name": "Google Dev User"
        }
        
    # Real Google Exchange
    async with httpx.AsyncClient() as client:
        # 1. Exchange code for access token
        token_res = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri
            }
        )
        if token_res.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Google token exchange failed: {token_res.text}"
            )
            
        tokens = token_res.json()
        access_token = tokens.get("access_token")
        
        # 2. Get user profile
        profile_res = await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        if profile_res.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to fetch Google user profile"
            )
            
        profile = profile_res.json()
        return {
            "id": profile.get("sub"),
            "email": profile.get("email"),
            "name": profile.get("name")
        }

async def exchange_github_code(code: str, redirect_uri: str) -> dict:
    if not GITHUB_CLIENT_ID or not GITHUB_CLIENT_SECRET or code.startswith("mock_"):
        # Mock mode for easy testing
        print("Using Mock GitHub Authentication Flow...")
        return {
            "id": "github-mock-id-67890",
            "email": "github-dev-user@example.com",
            "name": "GitHub Dev User"
        }
        
    # Real GitHub Exchange
    async with httpx.AsyncClient() as client:
        # 1. Exchange code for access token
        token_res = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": GITHUB_CLIENT_ID,
                "client_secret": GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": redirect_uri
            }
        )
        if token_res.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"GitHub token exchange failed: {token_res.text}"
            )
            
        tokens = token_res.json()
        access_token = tokens.get("access_token")
        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"GitHub OAuth error: {tokens.get('error_description', 'No access token received')}"
            )
            
        # 2. Get user profile
        profile_res = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json"
            }
        )
        if profile_res.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to fetch GitHub user profile"
            )
            
        profile = profile_res.json()
        email = profile.get("email")
        
        # If GitHub email is private, we fetch user's emails explicitly
        if not email:
            email_res = await client.get(
                "https://api.github.com/user/emails",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/json"
                }
            )
            if email_res.status_code == 200:
                emails = email_res.json()
                primary_email = next((e.get("email") for e in emails if e.get("primary")), None)
                email = primary_email or (emails[0].get("email") if emails else None)
                
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not obtain an email address from GitHub account"
            )
            
        return {
            "id": str(profile.get("id")),
            "email": email,
            "name": profile.get("name") or profile.get("login")
        }

@router.post("/oauth", response_model=Token)
async def oauth_login(
    body: OAuthRequest,
    db: Session = Depends(get_db)
):
    provider = body.provider.lower()
    if provider == "google":
        user_info = await exchange_google_code(body.code, body.redirect_uri)
    elif provider == "github":
        user_info = await exchange_github_code(body.code, body.redirect_uri)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth provider '{provider}' is not supported"
        )
        
    email = user_info.get("email")
    provider_user_id = user_info.get("id")
    name = user_info.get("name")
    
    # Check if user already exists
    user = db.query(User).filter(User.email == email).first()
    
    if user:
        if user.status == "suspended":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account has been suspended"
            )
        # Link OAuth account if not already linked
        oauth_account = db.query(OAuthAccount).filter(
            OAuthAccount.user_id == user.id,
            OAuthAccount.provider == provider
        ).first()
        
        if not oauth_account:
            oauth_account = OAuthAccount(
                user_id=user.id,
                provider=provider,
                provider_user_id=provider_user_id
            )
            db.add(oauth_account)
            db.commit()
    else:
        # Create new user
        # First registered user is automatically made admin for local convenience
        user_count = db.query(User).count()
        role = "admin" if user_count == 0 else "user"
        
        user = User(
            email=email,
            full_name=name,
            role=role,
            status="active"
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        
        # Add OAuth account link
        oauth_account = OAuthAccount(
            user_id=user.id,
            provider=provider,
            provider_user_id=provider_user_id
        )
        db.add(oauth_account)
        db.commit()
        
    # Generate access token
    access_token = create_access_token(data={"sub": user.email, "user_id": user.id, "role": user.role})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse.from_orm(user)
    }
