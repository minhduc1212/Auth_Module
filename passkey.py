import os
import json
from typing import Dict
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from database import get_db
from models import User, PasskeyCredential
from schemas import (
    PasskeyRegisterOptionsResponse,
    PasskeyRegisterVerifyRequest,
    PasskeyLoginOptionsResponse,
    PasskeyLoginVerifyRequest
)
from auth import create_access_token, get_current_user
from webauthn import (
    generate_registration_options,
    verify_registration_response,
    generate_authentication_options,
    verify_authentication_response,
    options_to_json
)
from webauthn.helpers import bytes_to_base64url, base64url_to_bytes
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    UserVerificationRequirement,
    RegistrationCredential,
    AuthenticationCredential
)

router = APIRouter(prefix="/api/passkey", tags=["passkey"])

# In-memory store for WebAuthn challenges. In a multi-node/production setting, 
# this would be in Redis or a DB with TTL.
pending_reg_challenges: Dict[str, str] = {} # email -> challenge (str)
pending_auth_challenges: Dict[str, str] = {} # email -> challenge (str)

RP_ID = os.getenv("RP_ID", "localhost")
RP_NAME = os.getenv("RP_NAME", "Auth Module")

def get_expected_origin(request: Request) -> str:
    # Dynamically extract origin to make local development on 5173 and 8000 work seamlessly
    origin = request.headers.get("origin")
    if origin:
        return origin
    # Fallback to standard local development origins
    return os.getenv("EXPECTED_ORIGIN", "http://localhost:5173")

@router.post("/register/options", response_model=Dict)
def register_options(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Prepare WebAuthn User ID (must be unique and stable bytes)
    # We can encode the user's database ID as bytes
    user_id_bytes = str(current_user.id).encode("utf-8")
    
    # Exclude credentials user already registered
    existing_credentials = [
        PublicKeyCredentialDescriptor(id=base64url_to_bytes(cred.id))
        for cred in current_user.passkeys
    ]
    
    options = generate_registration_options(
        rp_id=RP_ID,
        rp_name=RP_NAME,
        user_id=user_id_bytes,
        user_name=current_user.email,
        user_display_name=current_user.full_name or current_user.email,
        exclude_credentials=existing_credentials,
        authenticator_selection=AuthenticatorSelectionCriteria(
            user_verification=UserVerificationRequirement.PREFERRED
        )
    )
    
    # Store challenge in memory
    pending_reg_challenges[current_user.email] = options.challenge
    
    # Return as JSON string parsed back to dict for FastAPI response
    return json.loads(options_to_json(options))

@router.post("/register/verify")
def register_verify(
    request: Request,
    body: PasskeyRegisterVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    email = current_user.email
    if email not in pending_reg_challenges:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration options were not requested or expired"
        )
        
    expected_challenge = pending_reg_challenges.pop(email)
    expected_origin = get_expected_origin(request)
    
    try:
        credential = RegistrationCredential.parse_obj(body.credential)
        verification = verify_registration_response(
            credential=credential,
            expected_challenge=expected_challenge,
            expected_origin=expected_origin,
            expected_rp_id=RP_ID
        )
        
        # Save new credential
        # Public key is returned in raw bytes, convert to base64url for easy database storage
        public_key_b64 = bytes_to_base64url(verification.credential_public_key)
        cred_id_b64 = bytes_to_base64url(verification.credential_id)
        
        # Serialize transports list to JSON string if it exists
        transports_str = json.dumps(body.credential.get("response", {}).get("transports", []))
        
        new_credential = PasskeyCredential(
            id=cred_id_b64,
            user_id=current_user.id,
            public_key=public_key_b64,
            sign_count=verification.sign_count,
            transports=transports_str
        )
        db.add(new_credential)
        db.commit()
        
        return {"status": "success", "message": "Passkey registered successfully"}
        
    except Exception as e:
        # Put challenge back in case of network error, or let user retry
        print(f"WebAuthn Registration Verification Error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Verification failed: {str(e)}"
        )

@router.post("/login/options", response_model=Dict)
def login_options(
    request: Request,
    email_data: Dict[str, str], # {"email": "..."}
    db: Session = Depends(get_db)
):
    email = email_data.get("email")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is required"
        )
        
    user = db.query(User).filter(User.email == email).first()
    if not user or user.status == "suspended":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found or suspended"
        )
        
    allowed_credentials = [
        PublicKeyCredentialDescriptor(id=base64url_to_bytes(cred.id))
        for cred in user.passkeys
    ]
    
    if not allowed_credentials:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No passkeys registered for this account"
        )
        
    options = generate_authentication_options(
        rp_id=RP_ID,
        allow_credentials=allowed_credentials,
        user_verification=UserVerificationRequirement.PREFERRED
    )
    
    pending_auth_challenges[email] = options.challenge
    return json.loads(options_to_json(options))

@router.post("/login/verify")
def login_verify(
    request: Request,
    body: PasskeyLoginVerifyRequest,
    db: Session = Depends(get_db)
):
    email = body.email
    if email not in pending_auth_challenges:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authentication options were not requested or expired"
        )
        
    user = db.query(User).filter(User.email == email).first()
    if not user or user.status == "suspended":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found or suspended"
        )
        
    # Find matching credential
    cred_id = body.credential.get("id")
    db_credential = db.query(PasskeyCredential).filter(
        PasskeyCredential.id == cred_id, 
        PasskeyCredential.user_id == user.id
    ).first()
    
    if not db_credential:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credential not found for this user"
        )
        
    expected_challenge = pending_auth_challenges.pop(email)
    expected_origin = get_expected_origin(request)
    
    try:
        credential = AuthenticationCredential.parse_obj(body.credential)
        verification = verify_authentication_response(
            credential=credential,
            expected_challenge=expected_challenge,
            expected_origin=expected_origin,
            expected_rp_id=RP_ID,
            credential_public_key=base64url_to_bytes(db_credential.public_key),
            credential_current_sign_count=db_credential.sign_count
        )
        
        # Update signature count
        db_credential.sign_count = verification.new_sign_count
        db_credential.created_at = db_credential.created_at # touch DB session
        db.commit()
        
        # Generate login access token
        access_token = create_access_token(data={"sub": user.email, "user_id": user.id, "role": user.role})
        
        # Build response
        from schemas import UserResponse
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": UserResponse.from_orm(user)
        }
        
    except Exception as e:
        print(f"WebAuthn Login Verification Error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Verification failed: {str(e)}"
        )
