"""
Task routes
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.crud import task_crud
from app.core.dependencies import get_current_user, require_role
from app.models.user import User, UserRole
from app.models.task import Task
from app.schemas.task import (
    TaskCreate, TaskUpdate, TaskResponse, TaskListResponse,
    BulkTaskUpdate, TaskFilter, SubtaskInfo, DependencyInfo, TaskCollaborator
)


router = APIRouter()


def _task_to_response(db: Session, task: Task) -> TaskResponse:
    """Convert task model to response schema"""
    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        due_date=task.due_date,
        assignee_id=task.assignee_id,
        assignee_username=task.assignee.username if task.assignee else None,
        created_by_id=task.created_by_id,
        created_by_username=task.created_by.username,
        parent_task_id=task.parent_task_id,
        parent_task_title=task.parent_task.title if task.parent_task else None,
        subtasks=[SubtaskInfo(id=st.id, title=st.title, status=st.status) for st in task.subtasks],
        dependencies=[DependencyInfo(id=d.depends_on_task.id, title=d.depends_on_task.title, status=d.depends_on_task.status) for d in task.dependencies],
        collaborators=[TaskCollaborator(id=c.id, username=c.username, email=c.email) for c in task.collaborators],
        tags=task.tags,
        completed_at=task.completed_at,
        created_at=task.created_at,
        updated_at=task.updated_at
    )


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new task"""
    # Verify parent task exists if specified
    if task.parent_task_id:
        parent = task_crud.get_by_id(db, task.parent_task_id)
        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parent task not found"
            )
    
    # Verify dependencies exist
    if task.depends_on_task_ids:
        for dep_id in task.depends_on_task_ids:
            dep_task = task_crud.get_by_id(db, dep_id)
            if not dep_task:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Dependency task {dep_id} not found"
                )
    
    db_task = task_crud.create(db, task, current_user.id)
    return _task_to_response(db, db_task)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific task by ID"""
    task = task_crud.get_by_id(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    return _task_to_response(db, task)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    task_update: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a task"""
    # Check permissions: only assignee, creator, admin, or manager can update
    task = task_crud.get_by_id(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    is_assignee = task.assignee_id == current_user.id
    is_creator = task.created_by_id == current_user.id
    is_admin_or_manager = current_user.role in [UserRole.ADMIN, UserRole.MANAGER]
    
    if not (is_assignee or is_creator or is_admin_or_manager):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this task"
        )
    
    updated_task = task_crud.update(db, task_id, task_update, current_user.id)
    if not updated_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    db.refresh(updated_task)
    return _task_to_response(db, updated_task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a task"""
    # Only admin, manager, or creator can delete
    task = task_crud.get_by_id(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    is_creator = task.created_by_id == current_user.id
    is_admin_or_manager = current_user.role in [UserRole.ADMIN, UserRole.MANAGER]
    
    if not (is_creator or is_admin_or_manager):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this task"
        )
    
    success = task_crud.delete(db, task_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )


@router.post("/bulk-update", response_model=list[TaskResponse])
async def bulk_update_tasks(
    bulk_update: BulkTaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MANAGER]))
):
    """Bulk update multiple tasks"""
    updated_tasks = task_crud.bulk_update(db, bulk_update, current_user.id)
    return [_task_to_response(db, task) for task in updated_tasks]


@router.post("/filter", response_model=TaskListResponse)
async def filter_tasks(
    task_filter: TaskFilter,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100)
):
    """Filter tasks with AND/OR logic"""
    skip = (page - 1) * page_size
    
    tasks = task_crud.filter_tasks(db, task_filter, skip, page_size)
    total = task_crud.count_filtered(db, task_filter)
    
    return TaskListResponse(
        tasks=[_task_to_response(db, task) for task in tasks],
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    assignee_id: Optional[int] = None
):
    """List all tasks (with optional filtering)"""
    skip = (page - 1) * page_size
    
    # Create a simple filter
    task_filter = TaskFilter(assignee_id=[assignee_id] if assignee_id else None)
    
    if assignee_id:
        tasks = task_crud.filter_tasks(db, task_filter, skip, page_size)
        total = task_crud.count_filtered(db, task_filter)
    else:
        # No filter, get all tasks
        tasks = db.query(Task).offset(skip).limit(page_size).all()
        total = db.query(Task).count()
    
    return TaskListResponse(
        tasks=[_task_to_response(db, task) for task in tasks],
        total=total,
        page=page,
        page_size=page_size
    )

