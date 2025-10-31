"""
Tests for analytics endpoints
"""
import pytest
from datetime import datetime, timedelta


def test_get_task_distribution(client, auth_headers, admin_headers):
    """Test getting task distribution"""
    # Create tasks for the test user
    client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Todo Task", "status": "todo"}
    )
    client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "In Progress Task", "status": "in_progress"}
    )
    
    # Get distribution
    response = client.get("/api/v1/analytics/distribution", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_overdue_tasks(client, auth_headers):
    """Test getting overdue tasks"""
    # Create an overdue task
    past_date = (datetime.now() - timedelta(days=10)).isoformat()
    client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Overdue Task",
            "due_date": past_date,
            "status": "todo"
        }
    )
    
    # Get overdue tasks
    response = client.get("/api/v1/analytics/overdue", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_get_analytics_summary(client, admin_headers):
    """Test getting analytics summary (admin only)"""
    response = client.get("/api/v1/analytics/summary", headers=admin_headers)
    assert response.status_code == 200
    assert "task_distribution" in response.json()
    assert "overdue_tasks" in response.json()

