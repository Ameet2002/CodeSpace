"""Comprehensive tests for the attendance system."""

import pytest
from datetime import datetime, date, timedelta
from app import create_app, db
from app.models import Employee, Attendance, Shift, PolicyViolation, AuditLog


@pytest.fixture
def app():
    """Create app for testing."""
    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'API_KEY': 'test-api-key',
    })

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def sample_shift(app):
    """Create sample shift."""
    shift = Shift(
        name='Morning',
        start_time=datetime.strptime('08:00', '%H:%M').time(),
        end_time=datetime.strptime('16:00', '%H:%M').time(),
        policy_start_hour=9,
        policy_end_hour=17,
    )
    db.session.add(shift)
    db.session.commit()
    return shift


@pytest.fixture
def sample_employee(app, sample_shift):
    """Create sample employee."""
    emp = Employee(
        name='John Doe',
        department='Engineering',
        email='john@example.com',
        phone='+1234567890',
        shift_id=sample_shift.id,
        status='active',
    )
    db.session.add(emp)
    db.session.commit()
    return emp


@pytest.fixture
def auth_headers(app):
    """Return auth headers for API requests."""
    return {
        'X-API-KEY': 'test-api-key',
        'Content-Type': 'application/json',
    }


# ========== Test Employee Endpoints ==========

def test_create_employee(client, auth_headers):
    """Test creating a new employee."""
    response = client.post('/employees', json={
        'name': 'Jane Smith',
        'department': 'HR',
        'email': 'jane@example.com',
        'phone': '+9876543210',
    }, headers=auth_headers)

    assert response.status_code == 201
    data = response.get_json()
    assert data['name'] == 'Jane Smith'
    assert data['department'] == 'HR'


def test_list_employees_with_pagination(client, app, sample_employee, auth_headers):
    """Test listing employees with pagination."""
    # Create more employees
    for i in range(25):
        emp = Employee(name=f'Employee {i}', status='active')
        db.session.add(emp)
    db.session.commit()

    response = client.get('/employees?page=1&per_page=20', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data['data']) == 20
    assert data['total'] == 26


def test_list_employees_with_filter(client, app, auth_headers):
    """Test filtering employees by department."""
    emp1 = Employee(name='Eng1', department='Engineering', status='active')
    emp2 = Employee(name='Eng2', department='Engineering', status='active')
    emp3 = Employee(name='hr1', department='HR', status='active')
    db.session.add_all([emp1, emp2, emp3])
    db.session.commit()

    response = client.get('/employees?department=Engineering', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert data['total'] == 2


# ========== Test Attendance Endpoints ==========

def test_checkin(client, app, sample_employee, auth_headers):
    """Test employee check-in."""
    response = client.post('/attendance/checkin', json={
        'employee_id': sample_employee.id,
    }, headers=auth_headers)

    assert response.status_code == 201
    data = response.get_json()
    assert data['event_type'] == 'in'
    assert data['employee_id'] == sample_employee.id


def test_checkout(client, app, sample_employee, auth_headers):
    """Test employee check-out."""
    # First check in
    client.post('/attendance/checkin', json={
        'employee_id': sample_employee.id,
    }, headers=auth_headers)

    # Then check out
    response = client.post('/attendance/checkout', json={
        'employee_id': sample_employee.id,
    }, headers=auth_headers)

    assert response.status_code == 201
    data = response.get_json()
    assert data['event_type'] == 'out'


def test_get_attendance_with_filters(client, app, sample_employee, auth_headers):
    """Test getting attendance records with filters."""
    # Create multiple attendance records
    today = datetime.utcnow()
    for i in range(5):
        att = Attendance(
            employee_id=sample_employee.id,
            event_type='in' if i % 2 == 0 else 'out',
            timestamp=today - timedelta(hours=i),
        )
        db.session.add(att)
    db.session.commit()

    # Test filtering by event type
    response = client.get(
        f'/attendance/{sample_employee.id}?event_type=in&page=1&per_page=20',
        headers=auth_headers
    )

    assert response.status_code == 200
    data = response.get_json()
    assert all(r['event_type'] == 'in' for r in data['data'])


def test_get_attendance_with_date_range(client, app, sample_employee, auth_headers):
    """Test filtering attendance by date range."""
    # Create records
    for i in range(10):
        att = Attendance(
            employee_id=sample_employee.id,
            event_type='in',
            timestamp=datetime.utcnow() - timedelta(days=i),
        )
        db.session.add(att)
    db.session.commit()

    start_date = (datetime.utcnow() - timedelta(days=5)).isoformat()
    end_date = datetime.utcnow().isoformat()

    response = client.get(
        f'/attendance/{sample_employee.id}?start_date={start_date}&end_date={end_date}',
        headers=auth_headers
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data['total'] <= 6  # Should have records from last 5 days


# ========== Test Shift Endpoints ==========

def test_list_shifts(client, app, sample_shift, auth_headers):
    """Test listing shifts."""
    response = client.get('/shifts', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) >= 1


def test_get_shift_details(client, app, sample_shift, sample_employee, auth_headers):
    """Test getting shift details with employees."""
    response = client.get(f'/shifts/{sample_shift.id}', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert data['shift']['name'] == 'Morning'


# ========== Test Admin Endpoints ==========

def test_admin_list_employees(client, app, sample_employee, auth_headers):
    """Test admin endpoint for listing employees."""
    response = client.get('/api/admin/employees', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert data['total'] >= 1


def test_admin_update_employee(client, app, sample_employee, auth_headers):
    """Test admin endpoint for updating employee."""
    response = client.put(f'/api/admin/employees/{sample_employee.id}', json={
        'name': 'John Updated',
        'department': 'IT',
    }, headers=auth_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data['name'] == 'John Updated'
    assert data['department'] == 'IT'


def test_admin_delete_employee(client, app, sample_employee, auth_headers):
    """Test soft-delete employee."""
    response = client.delete(f'/api/admin/employees/{sample_employee.id}', headers=auth_headers)
    assert response.status_code == 200

    # Verify employee is marked as inactive
    emp = Employee.query.get(sample_employee.id)
    assert emp.status == 'inactive'


def test_admin_get_violations(client, app, sample_employee, auth_headers):
    """Test getting policy violations."""
    # Create violation
    violation = PolicyViolation(
        employee_id=sample_employee.id,
        violation_type='late_arrival',
        violation_date=date.today(),
        severity='low',
    )
    db.session.add(violation)
    db.session.commit()

    response = client.get('/api/admin/violations', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert data['total'] >= 1


# ========== Test Reporting Endpoints ==========

def test_daily_report(client, app, sample_employee, auth_headers):
    """Test daily report generation."""
    today = date.today().isoformat()
    response = client.get(f'/api/reports/daily?date={today}', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert 'present' in data
    assert 'absent' in data


def test_weekly_report(client, app, sample_employee, auth_headers):
    """Test weekly report generation."""
    today = date.today()
    start = (today - timedelta(days=today.weekday())).isoformat()
    response = client.get(f'/api/reports/weekly?start_date={start}', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert 'employee_attendance' in data


def test_employee_summary(client, app, sample_employee, auth_headers):
    """Test employee summary report."""
    response = client.get(f'/api/reports/employee/{sample_employee.id}/summary', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert data['employee']['id'] == sample_employee.id
    assert 'present_days' in data
    assert 'absent_days' in data


def test_attendance_trends(client, app, sample_employee, auth_headers):
    """Test attendance trends report."""
    response = client.get('/api/reports/trends?days=30', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert 'daily_data' in data
    assert len(data['daily_data']) == 30


# ========== Test Audit Logging ==========

def test_audit_log_creation(client, app, sample_employee, auth_headers):
    """Test audit logging."""
    # Create attendance and trigger audit
    client.post('/attendance/checkin', json={
        'employee_id': sample_employee.id,
    }, headers=auth_headers)

    logs = AuditLog.query.filter_by(entity_type='Attendance').all()
    assert len(logs) > 0


# ========== Test Authorization ==========

def test_missing_api_key(client):
    """Test that endpoints require API key."""
    response = client.get('/employees')
    assert response.status_code == 401


def test_invalid_api_key(client):
    """Test that invalid API key is rejected."""
    response = client.get('/employees', headers={
        'X-API-KEY': 'invalid-key',
    })
    assert response.status_code == 401


# ========== Test Pagination ==========

def test_pagination_default_values(client, app, auth_headers):
    """Test pagination uses default values."""
    # Create employees
    for i in range(25):
        emp = Employee(name=f'Employee {i}', status='active')
        db.session.add(emp)
    db.session.commit()

    response = client.get('/employees', headers=auth_headers)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data['data']) == 20  # Default per_page
    assert data['current_page'] == 1  # Default page


# ========== Test Shift Management ==========

def test_create_shift(client, auth_headers):
    """Test creating a shift."""
    response = client.post('/api/admin/shifts', json={
        'name': 'Evening',
        'start_time': '16:00:00',
        'end_time': '00:00:00',
        'policy_start_hour': 16,
        'policy_end_hour': 0,
    }, headers=auth_headers)

    assert response.status_code == 201
    data = response.get_json()
    assert data['name'] == 'Evening'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
