
# Standard library imports
from uuid import UUID

# Third-party imports
from sqlalchemy.orm import Session
from fastapi import HTTPException

# Local imports
from entities.user import User
from exceptions import UserNotFoundError, InvalidPasswordError, PasswordMismatchedError
from auth.service import verify_password, get_password_hash

# Custom imports 
from . import model


# ------------------------------------------------------------
# Retrieve user by ID

def get_user_by_id(db: Session, user_id: UUID) -> model.UserResponse:
    """
    Fetch a user from the database by their unique ID.
    Raises UserNotFoundError if the user does not exist.
    """
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        print(f"Warning:User not found with ID: {user_id}")
        raise UserNotFoundError(user_id)

    print(f"Info:Successfully retrieved user with ID: {user_id}")
    return user

# ------------------------------------------------------------
#  Change user password

def change_password(
    db: Session, user_id: UUID, password_change: model.PasswordChange
) -> None:
    """
    Change the password of a user.
    Steps:
    1. Verify current password.
    2. Confirm new password matches confirmation.
    3. Hash and save the new password.
    """
    try:

        user = get_user_by_id(db, user_id)

        # Step 1: Verify current password
        if not verify_password(password_change.current_password, user.password_hash):
            print(f"Waring:Invalid current password provided for user ID: {user_id}")
            raise InvalidPasswordError()

        # Step 2: Verify new passwords match
        if password_change.new_password != password_change.new_password_confirm:
            print(f"Waring:Password mismatch during change attempt for user ID: {user_id}")
            raise PasswordMismatchedError()

        # Step 3: Update the user's password with new hash
        user.password_hash = get_password_hash(password_change.new_password)
        db.commit()

        print(f"Info:Successfully changed password for user ID: {user_id}")

    except Exception as e:
        print(f"Error:Error during password change for user ID: {user_id}. Error: {str(e)}")
        raise HTTPException(
            status_code=500, detail="Password change failed due to a server error."
        )
