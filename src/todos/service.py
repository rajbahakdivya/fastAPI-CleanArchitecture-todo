
# Standard library imports
from datetime import datetime, timezone
from uuid import uuid4, UUID

# Third-party imports
from sqlalchemy.orm import Session
from fastapi import HTTPException

# Local imports
from auth.model import TokenData
from entities.todo import Todo
from exceptions import TodoCreationError, TodoNotFoundError

# Custom imports (specific to this module)
from . import model


# ---------------------------------------------------------------------
#  CREATE A NEW TODO

def create_todo(current_user: TokenData, db: Session, todo: model.TodoCreate) -> Todo:
    """
    Create a new todo item for the currently authenticated user.
    - Uses data from the request model (TodoCreate)
    - Links the todo to the current user's ID
    - Saves it to the database
    """
    try:
        # Create a new Todo instance using data from request model
        new_todo = Todo(**todo.model_dump())
        
        # Associate the todo with the logged-in user's ID
        new_todo.user_id = current_user.get_uuid()

        # Add to database and commit
        db.add(new_todo)
        db.commit()
        db.refresh(new_todo)

        print(f"INFO: Created new todo for user: {current_user.get_uuid()}")
        return new_todo

    except Exception as e:
        # Log and raise custom exception if creation fails
        print(
            f"ERROR: Failed to create todo for user {current_user.get_uuid()}. Error: {str(e)}"
        )
        raise TodoCreationError(str(e))


# ---------------------------------------------------------------------
#  GET ALL TODOS FOR CURRENT USER

def get_todos(current_user: TokenData, db: Session) -> list[model.TodoResponse]:
    """
    Retrieve all todos belonging to the currently logged-in user.
    """
    todos = db.query(Todo).filter(Todo.user_id == current_user.get_uuid()).all()

    print(f"INFO: Retrieved {len(todos)} todos for user: {current_user.get_uuid()}")
    return todos


# ---------------------------------------------------------------------
#  GET A SINGLE TODO BY ID

def get_todo_by_id(current_user: TokenData, db: Session, todo_id: UUID) -> Todo:
    """
    Retrieve a specific todo by its ID for the current user.
    Raises TodoNotFoundError if not found.
    """
    todo = (
        db.query(Todo)
        .filter(Todo.id == todo_id)
        .filter(Todo.user_id == current_user.get_uuid())
        .first()
    )

    if not todo:
        print(f"Todo {todo_id} not found for user {current_user.get_uuid()}")
        raise TodoNotFoundError(todo_id)

    print(f"Retrieved todo {todo_id} for user {current_user.get_uuid()}")
    return todo


# ---------------------------------------------------------------------
#  UPDATE AN EXISTING TODO

def update_todo(
    current_user: TokenData, db: Session, todo_id: UUID, todo_update: model.TodoCreate
) -> Todo:
    """
    Update an existing todo.
    - Only updates fields provided in the request.
    - Verifies the todo belongs to the current user.
    """
    # Extract only provided fields from request
    todo_data = todo_update.model_dump(exclude_unset=True)

    # Update the todo record in the database
    db.query(Todo).filter(
        Todo.id == todo_id, Todo.user_id == current_user.get_uuid()
    ).update(todo_data)

    db.commit()

    print(f"Successfully updated todo {todo_id} for user {current_user.get_uuid()}")
    return get_todo_by_id(current_user, db, todo_id)


# ---------------------------------------------------------------------
#  MARK TODO AS COMPLETED

def complete_todo(current_user: TokenData, db: Session, todo_id: UUID) -> Todo:
    """
    Mark a todo as completed.
    - Updates 'is_completed' flag and 'completed_at' timestamp.
    """
    todo = get_todo_by_id(current_user, db, todo_id)

    # If already complete, just return it
    if todo.is_completed:
        print(f"Debug:Todo {todo_id} is already complete")
        return todo

    # Mark as completed
    todo.is_completed = True

    todo.completed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(todo)

    print(f"Todo {todo_id} marked as completed by user {current_user.get_uuid()}")
    return todo


# ---------------------------------------------------------------------
#  DELETE A TODO

def delete_todo(current_user: TokenData, db: Session, todo_id: UUID) -> None:
    """
    Delete a specific todo belonging to the current user.
    """
    todo = get_todo_by_id(current_user, db, todo_id)

    db.delete(todo)
    db.commit()

    print(f"Todo {todo_id} deleted by user {current_user.get_uuid()}")
