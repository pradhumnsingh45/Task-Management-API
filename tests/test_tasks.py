"""
Tests for task endpoints
"""
import pytest
from datetime import datetime, timedelta


def test_create_task(client, auth_headers):
    """Test creating a task"""
    response = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Test Task",
            "description": "Test Description",
            "priority": "high",
            "due_date": (datetime.now() + timedelta(days=7)).isoformat(),
            "tags": "test,important"
        }
    )
    assert response.status_code == 201
    assert response.json()["title"] == "Test Task"
    assert response.json()["priority"] == "high"


def test_get_task(client, auth_headers):
    """Test getting a task"""
    # Create a task first
    create_response = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Get Test Task",
            "description": "Test Description",
            "priority": "medium"
        }
    )
    task_id = create_response.json()["id"]
    
    # Get the task
    response = client.get(f"/api/v1/tasks/{task_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Get Test Task"


def test_update_task(client, auth_headers):
    """Test updating a task"""
    # Create a task first
    create_response = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Update Test Task",
            "description": "Original Description",
            "priority": "low"
        }
    )
    task_id = create_response.json()["id"]
    
    # Update the task
    response = client.put(
        f"/api/v1/tasks/{task_id}",
        headers=auth_headers,
        json={
            "title": "Updated Task Title",
            "priority": "high",
            "status": "in_progress"
        }
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Updated Task Title"
    assert response.json()["priority"] == "high"
    assert response.json()["status"] == "in_progress"


def test_delete_task(client, auth_headers):
    """Test deleting a task"""
    # Create a task first
    create_response = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Delete Test Task",
            "description": "Test Description",
            "priority": "medium"
        }
    )
    task_id = create_response.json()["id"]
    
    # Delete the task
    response = client.delete(f"/api/v1/tasks/{task_id}", headers=auth_headers)
    assert response.status_code == 204
    
    # Verify task is deleted
    get_response = client.get(f"/api/v1/tasks/{task_id}", headers=auth_headers)
    assert get_response.status_code == 404


def test_list_tasks(client, auth_headers):
    """Test listing tasks"""
    # Create some tasks
    for i in range(3):
        client.post(
            "/api/v1/tasks",
            headers=auth_headers,
            json={
                "title": f"Test Task {i+1}",
                "description": "Test Description",
                "priority": "medium"
            }
        )
    
    # List tasks
    response = client.get("/api/v1/tasks", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()["tasks"]) >= 3


def test_create_task_with_dependencies(client, auth_headers):
    """Test creating a task with dependencies"""
    # Create first task
    task1_response = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Task 1",
            "description": "First task",
            "priority": "medium"
        }
    )
    task1_id = task1_response.json()["id"]
    
    # Create second task that depends on task 1
    task2_response = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Task 2",
            "description": "Depends on Task 1",
            "priority": "high",
            "depends_on_task_ids": [task1_id]
        }
    )
    assert task2_response.status_code == 201
    assert len(task2_response.json()["dependencies"]) == 1
    assert task2_response.json()["dependencies"][0]["id"] == task1_id


def test_bulk_update_tasks(client, auth_headers, admin_headers):
    """Test bulk updating tasks"""
    # Create some tasks
    task_ids = []
    for i in range(3):
        response = client.post(
            "/api/v1/tasks",
            headers=auth_headers,
            json={
                "title": f"Bulk Update Task {i+1}",
                "description": "Test Description",
                "priority": "low"
            }
        )
        task_ids.append(response.json()["id"])
    
    # Bulk update (requires admin or manager)
    bulk_response = client.post(
        "/api/v1/tasks/bulk-update",
        headers=admin_headers,
        json={
            "task_ids": task_ids,
            "priority": "urgent",
            "tags": "bulk,updated"
        }
    )
    assert bulk_response.status_code == 200
    assert len(bulk_response.json()) == 3
    assert all(task["priority"] == "urgent" for task in bulk_response.json())


def test_filter_tasks_and(client, auth_headers):
    """Test filtering tasks with AND logic"""
    # Create tasks with different statuses and priorities
    client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "High Priority Todo", "priority": "high", "status": "todo"}
    )
    client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Low Priority Todo", "priority": "low", "status": "todo"}
    )
    client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "High Priority In Progress", "priority": "high", "status": "in_progress"}
    )
    
    # Filter with AND logic: high priority AND todo
    response = client.post(
        "/api/v1/tasks/filter",
        headers=auth_headers,
        json={
            "priority": ["high"],
            "status": ["todo"],
            "logic": "AND"
        }
    )
    assert response.status_code == 200
    assert all(task["priority"] == "high" for task in response.json()["tasks"])
    assert all(task["status"] == "todo" for task in response.json()["tasks"])


def test_filter_tasks_or(client, auth_headers):
    """Test filtering tasks with OR logic"""
    # Create tasks with different statuses
    client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Done Task", "status": "done"}
    )
    client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Todo Task", "status": "todo"}
    )
    
    # Filter with OR logic: done OR cancelled
    response = client.post(
        "/api/v1/tasks/filter",
        headers=auth_headers,
        json={
            "status": ["done", "cancelled"],
            "logic": "OR"
        }
    )
    assert response.status_code == 200
    assert len(response.json()["tasks"]) >= 1

