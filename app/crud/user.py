"""
User CRUD operations
"""
from typing import Optional
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.core.security import get_password_hash


class UserCRUD:
    """User CRUD operations"""
    
    @staticmethod
    def get_by_username(db: Session, username: str) -> Optional[User]:
        """Get user by username"""
        return db.query(User).filter(User.username == username).first()
    
    @staticmethod
    def get_by_email(db: Session, email: str) -> Optional[User]:
        """Get user by email"""
        return db.query(User).filter(User.email == email).first()
    
    @staticmethod
    def get_by_id(db: Session, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return db.query(User).filter(User.id == user_id).first()
    
    @staticmethod
    def create(db: Session, user: UserCreate) -> User:
        """Create a new user"""
        # Check if username exists
        if UserCRUD.get_by_username(db, user.username):
            raise ValueError("Username already exists")
        
        # Check if email exists
        if UserCRUD.get_by_email(db, user.email):
            raise ValueError("Email already exists")
        
        db_user = User(
            username=user.username,
            email=user.email,
            hashed_password=get_password_hash(user.password),
            role=user.role
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    
    @staticmethod
    def update(db: Session, user_id: int, user_update: UserUpdate) -> Optional[User]:
        """Update a user"""
        db_user = UserCRUD.get_by_id(db, user_id)
        if not db_user:
            return None
        
        update_data = user_update.model_dump(exclude_unset=True)
        
        # Check for duplicate username
        if "username" in update_data:
            existing_user = UserCRUD.get_by_username(db, update_data["username"])
            if existing_user and existing_user.id != user_id:
                raise ValueError("Username already exists")
        
        # Check for duplicate email
        if "email" in update_data:
            existing_user = UserCRUD.get_by_email(db, update_data["email"])
            if existing_user and existing_user.id != user_id:
                raise ValueError("Email already exists")
        
        for field, value in update_data.items():
            setattr(db_user, field, value)
        
        db.commit()
        db.refresh(db_user)
        return db_user
    
    @staticmethod
    def list_all(db: Session, skip: int = 0, limit: int = 100) -> list[User]:
        """List all users"""
        return db.query(User).offset(skip).limit(limit).all()

user_crud = UserCRUD()

