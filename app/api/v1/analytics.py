"""
Analytics routes
"""
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User, UserRole
from app.models.task import Task, TaskStatus
from app.schemas.analytics import AnalyticsResponse, TaskDistribution, OverdueTaskInfo


router = APIRouter()


@router.get("/distribution", response_model=list[TaskDistribution])
async def get_task_distribution(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get task distribution per user"""
    # Get all users
    users = db.query(User).filter(User.is_active == True).all()
    
    distributions = []
    
    for user in users:
        # Get tasks for this user
        user_tasks = db.query(Task).filter(Task.assignee_id == user.id).all()
        
        # Count by status
        tasks_by_status = {
            TaskStatus.TODO.value: sum(1 for t in user_tasks if t.status == TaskStatus.TODO),
            TaskStatus.IN_PROGRESS.value: sum(1 for t in user_tasks if t.status == TaskStatus.IN_PROGRESS),
            TaskStatus.IN_REVIEW.value: sum(1 for t in user_tasks if t.status == TaskStatus.IN_REVIEW),
            TaskStatus.DONE.value: sum(1 for t in user_tasks if t.status == TaskStatus.DONE),
            TaskStatus.CANCELLED.value: sum(1 for t in user_tasks if t.status == TaskStatus.CANCELLED),
        }
        
        distributions.append(TaskDistribution(
            user_id=user.id,
            username=user.username,
            total_tasks=len(user_tasks),
            tasks_by_status=tasks_by_status
        ))
    
    return distributions


@router.get("/overdue", response_model=list[OverdueTaskInfo])
async def get_overdue_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    assignee_id: int = Query(None)
):
    """Get overdue tasks per user"""
    # Query for overdue tasks
    now = datetime.utcnow()
    query = db.query(Task).filter(
        Task.due_date < now,
        Task.status != TaskStatus.DONE,
        Task.status != TaskStatus.CANCELLED
    )
    
    # Filter by assignee if specified
    if assignee_id:
        query = query.filter(Task.assignee_id == assignee_id)
    
    overdue_tasks = query.all()
    
    overdue_list = []
    for task in overdue_tasks:
        if task.assignee and task.due_date:
            days_overdue = (now - task.due_date).days
            overdue_list.append(OverdueTaskInfo(
                task_id=task.id,
                title=task.title,
                assignee_id=task.assignee.id,
                assignee_username=task.assignee.username,
                due_date=task.due_date.isoformat(),
                days_overdue=days_overdue
            ))
    
    return overdue_list


@router.get("/summary", response_model=AnalyticsResponse)
async def get_analytics_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MANAGER]))
):
    """Get comprehensive analytics summary"""
    # Get task distribution
    distributions = await get_task_distribution(db=db, current_user=current_user)
    
    # Get overdue tasks
    overdue_tasks = await get_overdue_tasks(db=db, current_user=current_user)
    
    return AnalyticsResponse(
        task_distribution=distributions,
        overdue_tasks=overdue_tasks,
        total_overdue=len(overdue_tasks)
    )

