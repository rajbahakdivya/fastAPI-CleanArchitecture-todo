
# Third Party Libary Imports
from fastapi import APIRouter, status
from uuid import UUID

# Local Custom models imports (Specific to this module)
from database.core import DbSession
from . import model
from . import service

# Custom models imports (Outside scope of this module)
from auth.service import CurrentUser



router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=model.UserResponse)
def get_current_user(current_user: CurrentUser, db: DbSession):
    return service.get_user_by_id(db, current_user.get_uuid())


@router.put("/change-password", status_code=status.HTTP_200_OK)
def change_password(
    password_change: model.PasswordChange, db: DbSession, current_user: CurrentUser
):
    service.change_password(db, current_user.get_uuid(), password_change)
