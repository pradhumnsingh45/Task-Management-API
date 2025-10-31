# Task Management API

A RESTful API for task management built with **FastAPI** that supports task CRUD operations, authentication, authorization, bulk updates, advanced filtering, task dependencies, and analytics.

## Features

### Core Requirements

1. **Task CRUD Operations** - Create, read, update, and delete tasks
2. **Authentication & Authorization** - JWT-based auth with role-based access control (Admin, Manager, Member)
3. **Database Design** - SQLAlchemy ORM with proper relationships and constraints
4. **Fast Response Time** - Optimized queries with proper indexing
5. **Bulk Task Updates** - Update multiple tasks simultaneously

### Product Features

Selected **3 features** from the 4 options:

1. **Advanced Filtering with AND/OR Logic** - Filter tasks by multiple criteria (status, priority, assignee, dates, tags) using AND/OR logic
2. **Task Dependencies** - Track which tasks are blocked by other tasks
3. **Analytics API** - Task distribution and overdue tasks per user

**Rationale**: Advanced filtering is essential for task discovery. Task dependencies prevent bottlenecks in complex projects. Analytics provide managers insights into team workload and overdue work.

## Architecture

**Framework**: FastAPI with async support, automatic API documentation, and type validation

**Database**: SQLite with SQLAlchemy ORM, proper foreign keys, indexes, and relationships

**Design Patterns**:
- Separate CRUD classes for each entity
- Business logic in CRUD operations
- Dependency injection for clean dependency management

**Authentication**: JWT tokens with role-based access control:
- Admin: Full system access
- Manager: Bulk update tasks, view analytics
- Member: Create/update own tasks

## Installation

### Prerequisites
- Python 3.9+
- Docker (optional, for containerized deployment)

### Local Setup

```bash
git clone <repository-url>
cd Atlys_Test

python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

pip install -r requirements.txt

uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

### Docker Setup

```bash
docker-compose up -d
```

### API Documentation

Once the server is running, access:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

### Authentication

- `POST /api/v1/auth/register` - Register a new user
- `POST /api/v1/auth/login` - Login and get access token
- `GET /api/v1/auth/me` - Get current user info

### Tasks

- `POST /api/v1/tasks` - Create a new task
- `GET /api/v1/tasks` - List all tasks (with pagination)
- `GET /api/v1/tasks/{task_id}` - Get specific task
- `PUT /api/v1/tasks/{task_id}` - Update task
- `DELETE /api/v1/tasks/{task_id}` - Delete task
- `POST /api/v1/tasks/bulk-update` - Bulk update tasks (Admin/Manager only)
- `POST /api/v1/tasks/filter` - Advanced filtering with AND/OR logic

### Analytics

- `GET /api/v1/analytics/distribution` - Get task distribution per user
- `GET /api/v1/analytics/overdue` - Get overdue tasks
- `GET /api/v1/analytics/summary` - Comprehensive analytics (Admin/Manager only)

## Testing

```bash
pytest
```

## Security

- Passwords hashed using bcrypt
- JWT tokens with expiration
- Role-based access control
- CORS middleware configured
- SQL injection protection via SQLAlchemy ORM

## Database Schema

**users**
- id, username (unique), email (unique), hashed_password, role, is_active, timestamps

**tasks**
- id, title, description, status, priority, due_date, tags, parent_task_id, assignee_id, created_by_id, timestamps

**task_dependencies**
- id, task_id, depends_on_task_id

**task_collaborators** (many-to-many)
- task_id, user_id

**task_history**
- id, task_id, user_id, action, old_value, new_value, created_at

## Configuration

Environment variables:
```
DATABASE_URL=sqlite:///./task_management.db
SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

