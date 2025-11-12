
# Standard library imports
from datetime import datetime
from uuid import UUID

# Third-party
from pydantic import BaseModel, ConfigDict
from typing import Optional

#Local Import
from entities.todo import Priority


class TodoBase(BaseModel):
    description: str
    due_date: Optional[datetime] = None
    priority: Priority = Priority.Medium

class TodoCreate(TodoBase):
    pass

class TodoResponse(TodoBase):
    id: UUID
    is_completed: bool
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
