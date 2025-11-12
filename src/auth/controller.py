# Standard library imports
from typing import Annotated

# Third-party imports
from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm
from starlette import status

# Local / project imports
from database.core import DbSession
from rate_limiting import limiter

# Custom imports
from . import model, service


# ------------------------------------------------------------
# Create router for authentication endpoints

router = APIRouter(
    prefix="/auth",                                            # All routes will start with /auth
    tags=["auth"],                                             # For documentation grouping
)

# ------------------------------------------------------------
#  Register new user


@router.post("/", status_code=status.HTTP_201_CREATED)
@limiter.limit("5/hour")                                         # Limit: maximum 5 registration requests per hour
async def register_user(
    request: Request,                                            # HTTP request object
    db: DbSession,                                               # Database session dependency
    register_user_request: model.RegisterUserRequest,            # Request body model
):
    """
    Register a new user.
    Calls the register_user function from the service layer.
    """
    service.register_user(db, register_user_request)
    return {"message": "User registered successfully"}


# ------------------------------------------------------------
# Login to get JWT access token


@router.post("/token", response_model=model.Token)
async def login_for_access_token(
    form_data: Annotated[
        OAuth2PasswordRequestForm, Depends()],                 # Extracts form fields: username & password
    db: DbSession,
):
    """
    Login endpoint to generate JWT access token.
    Validates user credentials and returns a signed token.
    """
    return service.login_for_access_token(form_data, db)
