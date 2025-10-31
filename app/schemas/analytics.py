"""
Analytics Pydantic schemas
"""
from typing import List
from pydantic import BaseModel
from app.models.task import TaskStatus


class TaskDistribution(BaseModel):
    """Schema for task distribution analytics"""
    user_id: int
    username: str
    total_tasks: int
    tasks_by_status: dict


class OverdueTaskInfo(BaseModel):
    """Schema for overdue task information"""
    task_id: int
    title: str
    assignee_id: int
    assignee_username: str
    due_date: str
    days_overdue: int
    
    class Config:
        from_attributes = True


class AnalyticsResponse(BaseModel):
    """Schema for analytics response"""
    task_distribution: List[TaskDistribution]
    overdue_tasks: List[OverdueTaskInfo]
    total_overdue: int

