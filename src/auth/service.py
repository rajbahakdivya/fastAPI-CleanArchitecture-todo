# Standard library imports
from datetime import timedelta, datetime, timezone
from typing import Annotated
from uuid import UUID, uuid4
import os

# Third-party imports
from fastapi import Depends
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from passlib.context import CryptContext
import jwt
from jwt import PyJWKError
from sqlalchemy.orm import Session

# Local imports
from database.core import DbSession
from . import model
from exceptions import AuthenticationError
from entities.user import User


# Load environment variables for security configuration

SECRET_KEY = os.getenv("SECRET_KEY")                    # Secret key used for JWT token signing
ALGORITHM = os.getenv("ALGORITHM")                      # Algorithm used for JWT encoding (e.g., "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))       # Token expiry time (default: 30 mins)


# OAuth2PasswordBearer will be used by FastAPI to extract the token from the "Authorization" header
oauth2_bearer = OAuth2PasswordBearer(tokenUrl="auth/token")

# Password hashing context using bcrypt algorithm
bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# -------------------------------------------------------------------
#  PASSWORD MANAGEMENT FUNCTIONS

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain text password against a hashed password.
    Returns True if password matches, otherwise False.
    """
    return bcrypt_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    Hash a plain text password using bcrypt algorithm.
    Returns the hashed password as a string.
    """
    return bcrypt_context.hash(password)


# -------------------------------------------------------------------
#  USER AUTHENTICATION FUNCTION

def authenticate_user(email: str, password: str, db: Session) -> User | bool:
    """
    Authenticate user by verifying their email and password.
    - Fetch user from database by email.
    - Check if password matches the hashed password in DB.
    Returns the User object if valid, otherwise False.
    """
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        print(f"Warning: authentication attempt for the email: {email}")
        return False
    return user


# -------------------------------------------------------------------
#  JWT TOKEN CREATION

def create_access_token(email: str, user_id: UUID, expires_delta: timedelta) -> str:
    """
    Create a JWT access token for an authenticated user.
    - Includes user email and user_id as payload claims.
    - Adds an expiration timestamp.
    """
    encode = {
        "sub": email,  # Subject (user email)
        "id": str(user_id),  # User ID
        "exp": datetime.now(timezone.utc) + expires_delta,  # Expiration time
    }
    # Encode payload into JWT token using the SECRET_KEY and ALGORITHM
    return jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)


# -------------------------------------------------------------------
#  VERIFY TOKEN FUNCTION

def verify_token(token: str) -> model.TokenData:
    """
    Verify the validity of a JWT token.
    - Decodes token using SECRET_KEY and ALGORITHM.
    - Extracts user_id from the token payload.
    Raises AuthenticationError if invalid.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("id")
        return model.TokenData(user_id=user_id)
    except PyJWKError as e:
        print(f"Warning: Token verification failed: {str(e)}")
        raise AuthenticationError()


# -------------------------------------------------------------------
#  USER REGISTRATION FUNCTION

def register_user(
    db: Session, register_user_request: model.RegisterUserRequest
) -> None:
    """
    Register a new user in the system.
    - Hashes the password.
    - Creates a new User object.
    - Adds and commits it to the database.
    """
    try:
        create_user_model = User(
            id=uuid4(),
            email=register_user_request.email,
            first_name=register_user_request.first_name,
            last_name=register_user_request.last_name,
            password_hash=get_password_hash(register_user_request.password),
        )
        db.add(create_user_model)
        db.commit()
    except Exception as e:
        db.rollback
        print(f" Error:Failed to register user: {register_user_request.email}. Error: {str(e)}")
        raise e 
# -------------------------------------------------------------------
#  CURRENT USER RETRIEVAL

def get_current_user(token: Annotated[str, Depends(oauth2_bearer)]) -> model.TokenData:
    """
    Dependency function to retrieve the currently authenticated user.
    - Extracts token from the Authorization header.
    - Verifies the token and returns user data.
    """
    return verify_token(token)


# FastAPI dependency to inject the currently authenticated user into routes
CurrentUser = Annotated[model.TokenData, Depends(get_current_user)]


def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession = Depends(),
) -> model.Token:
    """
    Logs in the user and returns an access token.

    Steps:
    1. Authenticate the user with the given username and password.
    2. If authentication fails, raise an AuthenticationError.
    3. If successful, generate a JWT access token.
    4. Return the token and token type.
    """

    # Step 1: Authenticate user credentials
    user = authenticate_user(form_data.username, form_data.password, db)

    # Step 2: If user not found or invalid password, raise error
    if not user:
        raise AuthenticationError()

    # Step 3: Create JWT access token with expiration
    token = create_access_token(
        user.email, user.id, timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    # Step 4: Return token data model
    return model.Token(access_token=token, token_type="bearer")
