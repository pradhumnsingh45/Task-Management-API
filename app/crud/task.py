"""
Task CRUD operations
"""
from typing import List, Optional
from datetime import datetime
from sqlalchemy import or_, and_
from sqlalchemy.orm import Session
from app.models.task import Task, TaskDependency, TaskStatus, TaskPriority
from app.schemas.task import TaskCreate, TaskUpdate, TaskFilter, BulkTaskUpdate


class TaskCRUD:
    """Task CRUD operations"""
    
    @staticmethod
    def create(db: Session, task: TaskCreate, created_by_id: int) -> Task:
        """Create a new task"""
        db_task = Task(
            title=task.title,
            description=task.description,
            priority=task.priority,
            due_date=task.due_date,
            parent_task_id=task.parent_task_id,
            assignee_id=task.assignee_id,
            created_by_id=created_by_id,
            tags=task.tags,
            status=TaskStatus.TODO
        )
        db.add(db_task)
        db.flush()
        
        # Add collaborators
        if task.collaborator_ids:
            from app.models.user import User
            collaborators = db.query(User).filter(User.id.in_(task.collaborator_ids)).all()
            db_task.collaborators.extend(collaborators)
        
        # Add dependencies
        if task.depends_on_task_ids:
            for dep_task_id in task.depends_on_task_ids:
                dependency = TaskDependency(
                    task_id=db_task.id,
                    depends_on_task_id=dep_task_id
                )
                db.add(dependency)
        
        db.commit()
        db.refresh(db_task)
        
        # Create history entry
        TaskCRUD._create_history(db, db_task.id, created_by_id, "created", None, None)
        
        return db_task
    
    @staticmethod
    def get_by_id(db: Session, task_id: int) -> Optional[Task]:
        """Get task by ID"""
        return db.query(Task).filter(Task.id == task_id).first()
    
    @staticmethod
    def update(db: Session, task_id: int, task_update: TaskUpdate, user_id: int) -> Optional[Task]:
        """Update a task"""
        db_task = TaskCRUD.get_by_id(db, task_id)
        if not db_task:
            return None
        
        update_data = task_update.model_dump(exclude_unset=True)
        old_data = {}
        
        # Track changes for history
        for field, new_value in update_data.items():
            if hasattr(db_task, field):
                old_value = getattr(db_task, field)
                old_data[field] = old_value
                setattr(db_task, field, new_value)
                
                # Special handling for status changes
                if field == "status":
                    TaskCRUD._create_history(
                        db, task_id, user_id, "status_changed",
                        str(old_value), str(new_value)
                    )
                    if new_value == TaskStatus.DONE:
                        db_task.completed_at = datetime.utcnow()
        
        db.commit()
        db.refresh(db_task)
        
        # Create history entry
        TaskCRUD._create_history(db, task_id, user_id, "updated", None, None)
        
        return db_task
    
    @staticmethod
    def bulk_update(db: Session, bulk_update: BulkTaskUpdate, user_id: int) -> List[Task]:
        """Bulk update tasks"""
        tasks = db.query(Task).filter(Task.id.in_(bulk_update.task_ids)).all()
        
        update_data = bulk_update.model_dump(exclude_unset=True, exclude={"task_ids"})
        
        for task in tasks:
            for field, value in update_data.items():
                if hasattr(task, field):
                    setattr(task, field, value)
            
            # Create history entry
            TaskCRUD._create_history(db, task.id, user_id, "bulk_updated", None, None)
        
        db.commit()
        
        return tasks
    
    @staticmethod
    def delete(db: Session, task_id: int) -> bool:
        """Delete a task"""
        db_task = TaskCRUD.get_by_id(db, task_id)
        if not db_task:
            return False
        
        db.delete(db_task)
        db.commit()
        return True
    
    @staticmethod
    def filter_tasks(db: Session, task_filter: TaskFilter, skip: int = 0, limit: int = 100) -> List[Task]:
        """Filter tasks with AND/OR logic"""
        query = db.query(Task)
        
        if task_filter.logic == "OR":
            # OR logic: task matches if ANY condition is true
            conditions = []
            
            if task_filter.status:
                conditions.append(Task.status.in_(task_filter.status))
            
            if task_filter.priority:
                conditions.append(Task.priority.in_(task_filter.priority))
            
            if task_filter.assignee_id:
                conditions.append(Task.assignee_id.in_(task_filter.assignee_id))
            
            if task_filter.created_by_id:
                conditions.append(Task.created_by_id.in_(task_filter.created_by_id))
            
            if task_filter.parent_task_id is not None:
                conditions.append(Task.parent_task_id == task_filter.parent_task_id)
            
            if task_filter.due_date_from:
                conditions.append(Task.due_date >= task_filter.due_date_from)
            
            if task_filter.due_date_to:
                conditions.append(Task.due_date <= task_filter.due_date_to)
            
            if task_filter.created_from:
                conditions.append(Task.created_at >= task_filter.created_from)
            
            if task_filter.created_to:
                conditions.append(Task.created_at <= task_filter.created_to)
            
            if task_filter.has_dependencies is not None:
                if task_filter.has_dependencies:
                    conditions.append(Task.dependencies.any())
                else:
                    conditions.append(~Task.dependencies.any())
            
            if task_filter.is_overdue:
                current_time = datetime.utcnow()
                conditions.append(
                    and_(Task.due_date < current_time, Task.status != TaskStatus.DONE)
                )
            
            if task_filter.tags:
                from app.models.user import User
                # Tags are stored as comma-separated strings
                for tag in task_filter.tags:
                    conditions.append(Task.tags.contains(tag))
            
            if conditions:
                query = query.filter(or_(*conditions))
        
        else:
            # AND logic: task must match ALL conditions
            if task_filter.status:
                query = query.filter(Task.status.in_(task_filter.status))
            
            if task_filter.priority:
                query = query.filter(Task.priority.in_(task_filter.priority))
            
            if task_filter.assignee_id:
                query = query.filter(Task.assignee_id.in_(task_filter.assignee_id))
            
            if task_filter.created_by_id:
                query = query.filter(Task.created_by_id.in_(task_filter.created_by_id))
            
            if task_filter.parent_task_id is not None:
                query = query.filter(Task.parent_task_id == task_filter.parent_task_id)
            
            if task_filter.due_date_from:
                query = query.filter(Task.due_date >= task_filter.due_date_from)
            
            if task_filter.due_date_to:
                query = query.filter(Task.due_date <= task_filter.due_date_to)
            
            if task_filter.created_from:
                query = query.filter(Task.created_at >= task_filter.created_from)
            
            if task_filter.created_to:
                query = query.filter(Task.created_at <= task_filter.created_to)
            
            if task_filter.has_dependencies is not None:
                if task_filter.has_dependencies:
                    query = query.filter(Task.dependencies.any())
                else:
                    query = query.filter(~Task.dependencies.any())
            
            if task_filter.is_overdue:
                current_time = datetime.utcnow()
                query = query.filter(
                    and_(Task.due_date < current_time, Task.status != TaskStatus.DONE)
                )
            
            if task_filter.tags:
                for tag in task_filter.tags:
                    query = query.filter(Task.tags.contains(tag))
        
        return query.offset(skip).limit(limit).all()
    
    @staticmethod
    def count_filtered(db: Session, task_filter: TaskFilter) -> int:
        """Count filtered tasks"""
        # Reuse filter logic but just count
        query = db.query(Task)
        
        # Apply same filters as in filter_tasks
        if task_filter.logic == "OR":
            conditions = []
            
            if task_filter.status:
                conditions.append(Task.status.in_(task_filter.status))
            
            if task_filter.priority:
                conditions.append(Task.priority.in_(task_filter.priority))
            
            if task_filter.assignee_id:
                conditions.append(Task.assignee_id.in_(task_filter.assignee_id))
            
            if task_filter.created_by_id:
                conditions.append(Task.created_by_id.in_(task_filter.created_by_id))
            
            if task_filter.parent_task_id is not None:
                conditions.append(Task.parent_task_id == task_filter.parent_task_id)
            
            if task_filter.due_date_from:
                conditions.append(Task.due_date >= task_filter.due_date_from)
            
            if task_filter.due_date_to:
                conditions.append(Task.due_date <= task_filter.due_date_to)
            
            if task_filter.created_from:
                conditions.append(Task.created_at >= task_filter.created_from)
            
            if task_filter.created_to:
                conditions.append(Task.created_at <= task_filter.created_to)
            
            if task_filter.has_dependencies is not None:
                if task_filter.has_dependencies:
                    conditions.append(Task.dependencies.any())
                else:
                    conditions.append(~Task.dependencies.any())
            
            if task_filter.is_overdue:
                current_time = datetime.utcnow()
                conditions.append(
                    and_(Task.due_date < current_time, Task.status != TaskStatus.DONE)
                )
            
            if task_filter.tags:
                for tag in task_filter.tags:
                    conditions.append(Task.tags.contains(tag))
            
            if conditions:
                query = query.filter(or_(*conditions))
        else:
            if task_filter.status:
                query = query.filter(Task.status.in_(task_filter.status))
            
            if task_filter.priority:
                query = query.filter(Task.priority.in_(task_filter.priority))
            
            if task_filter.assignee_id:
                query = query.filter(Task.assignee_id.in_(task_filter.assignee_id))
            
            if task_filter.created_by_id:
                query = query.filter(Task.created_by_id.in_(task_filter.created_by_id))
            
            if task_filter.parent_task_id is not None:
                query = query.filter(Task.parent_task_id == task_filter.parent_task_id)
            
            if task_filter.due_date_from:
                query = query.filter(Task.due_date >= task_filter.due_date_from)
            
            if task_filter.due_date_to:
                query = query.filter(Task.due_date <= task_filter.due_date_to)
            
            if task_filter.created_from:
                query = query.filter(Task.created_at >= task_filter.created_from)
            
            if task_filter.created_to:
                query = query.filter(Task.created_at <= task_filter.created_to)
            
            if task_filter.has_dependencies is not None:
                if task_filter.has_dependencies:
                    query = query.filter(Task.dependencies.any())
                else:
                    query = query.filter(~Task.dependencies.any())
            
            if task_filter.is_overdue:
                current_time = datetime.utcnow()
                query = query.filter(
                    and_(Task.due_date < current_time, Task.status != TaskStatus.DONE)
                )
            
            if task_filter.tags:
                for tag in task_filter.tags:
                    query = query.filter(Task.tags.contains(tag))
        
        return query.count()
    
    @staticmethod
    def _create_history(db: Session, task_id: int, user_id: int, action: str, 
                       old_value: Optional[str], new_value: Optional[str]):
        """Create a history entry for task changes"""
        from app.models.task import TaskHistory
        history = TaskHistory(
            task_id=task_id,
            user_id=user_id,
            action=action,
            old_value=old_value,
            new_value=new_value
        )
        db.add(history)
        db.flush()

task_crud = TaskCRUD()

