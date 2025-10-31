"""
Task Pydantic schemas
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from app.models.task import TaskStatus, TaskPriority


class TaskBase(BaseModel):
    """Base task schema"""
    title: str
    description: Optional[str] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: Optional[datetime] = None
    tags: Optional[str] = None


class TaskCreate(TaskBase):
    """Schema for creating a task"""
    parent_task_id: Optional[int] = None
    assignee_id: Optional[int] = None
    collaborator_ids: Optional[List[int]] = []
    depends_on_task_ids: Optional[List[int]] = []


class TaskUpdate(BaseModel):
    """Schema for updating a task"""
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None
    parent_task_id: Optional[int] = None
    assignee_id: Optional[int] = None
    tags: Optional[str] = None


class BulkTaskUpdate(BaseModel):
    """Schema for bulk updating tasks"""
    task_ids: List[int]
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    assignee_id: Optional[int] = None
    tags: Optional[str] = None


class TaskFilter(BaseModel):
    """Schema for filtering tasks"""
    status: Optional[List[TaskStatus]] = None
    priority: Optional[List[TaskPriority]] = None
    assignee_id: Optional[List[int]] = None
    created_by_id: Optional[List[int]] = None
    parent_task_id: Optional[int] = None
    tags: Optional[List[str]] = None
    due_date_from: Optional[datetime] = None
    due_date_to: Optional[datetime] = None
    created_from: Optional[datetime] = None
    created_to: Optional[datetime] = None
    has_dependencies: Optional[bool] = None
    is_overdue: Optional[bool] = None
    logic: Optional[str] = Field(default="AND", description="Filter logic: AND or OR")


class SubtaskInfo(BaseModel):
    """Schema for subtask information"""
    id: int
    title: str
    status: TaskStatus
    
    class Config:
        from_attributes = True


class DependencyInfo(BaseModel):
    """Schema for dependency information"""
    id: int
    title: str
    status: TaskStatus
    
    class Config:
        from_attributes = True


class TaskCollaborator(BaseModel):
    """Schema for task collaborator"""
    id: int
    username: str
    email: str
    
    class Config:
        from_attributes = True


class TaskResponse(TaskBase):
    """Schema for task response"""
    id: int
    status: TaskStatus
    assignee_id: Optional[int] = None
    assignee_username: Optional[str] = None
    created_by_id: int
    created_by_username: str
    parent_task_id: Optional[int] = None
    parent_task_title: Optional[str] = None
    subtasks: List[SubtaskInfo] = []
    dependencies: List[DependencyInfo] = []
    collaborators: List[TaskCollaborator] = []
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """Schema for task list response"""
    tasks: List[TaskResponse]
    total: int
    page: int
    page_size: int

