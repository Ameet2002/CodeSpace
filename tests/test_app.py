import base64
import os
import sys

# make sure workspace root is on the import path so we can import the
# `app` package when pytest executes from the tests/ directory
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import create_app
from app.models import db, Employee, Attendance


def setup_module(module):
    # create a fresh app instance configured for testing with an in-memory DB
    global app
    app = create_app({'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:', 'TESTING': True, 'API_KEY': 'secret'})
    with app.app_context():
        # tables are created when the factory runs
        pass


def test_employee_lifecycle():
    client = app.test_client()
    headers = {'X-API-KEY': 'secret'}
    # create employee
    response = client.post('/employees', headers=headers, json={'name': 'Alice', 'department': 'Engineering'})
    assert response.status_code == 201
    emp = response.get_json()
    # verify department is in response
    assert emp['department'] == 'Engineering'

    # list employees
    response = client.get('/employees', headers=headers)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 1
    assert data[0]['name'] == 'Alice'


def test_attendance_flow():
    client = app.test_client()
    headers = {'X-API-KEY': 'secret'}
    # root check
    response = client.get('/', headers=headers)
    assert response.status_code == 200

    # record attendance for existing employee
    # first create employee
    resp = client.post('/employees', headers=headers, json={'name': 'Bob', 'department': 'Operations'})
    emp = resp.get_json()
    emp_id = emp['id']

    resp = client.post('/attendance/checkin', headers=headers, json={'employee_id': emp_id})
    assert resp.status_code == 201
    rec = resp.get_json()
    assert rec['employee_id'] == emp_id

    # fetch attendance list for employee
    resp = client.get(f'/attendance/{emp_id}', headers=headers)
    assert resp.status_code == 200
    records = resp.get_json()
    assert isinstance(records, list)
    assert len(records) == 1
    assert records[0]['employee_id'] == emp_id


def test_face_registration_and_scan(monkeypatch):
    client = app.test_client()
    headers = {'X-API-KEY': 'secret'}
    # create employee
    resp = client.post('/employees', headers=headers, json={'name': 'Charlie', 'department': 'MES'})
    emp = resp.get_json()
    emp_id = emp['id']

    # monkeypatch face utils (and routes) to avoid needing real library or image files
    import app.face_utils as fu
    import app.routes as routes
    dummy = b'encoding'
    for mod in (fu, routes):
        monkeypatch.setattr(mod, 'encode_face', lambda data: dummy)
        monkeypatch.setattr(mod, 'compare_encodings', lambda known, unk, tol=0.6: known == unk)

    # rather than exercise the upload endpoint, set encoding directly
    with app.app_context():
        e = Employee.query.get(emp_id)
        e.face_encoding = dummy
        db.session.commit()

    # scan for check‑in using a dummy base64 payload (value doesn't matter because
    # encode_face is patched)
    payload = {'image_base64': 'aGVsbG8='}  # "hello" in base64
    resp = client.post('/attendance/scan', headers=headers, json=payload)
    assert resp.status_code == 201
    data = resp.get_json()
    assert data['employee']['id'] == emp_id
    assert data['attendance']['event_type'] == 'in'

    # scan again should produce check‑out
    resp = client.post('/attendance/scan', headers=headers, json=payload)
    assert resp.status_code == 201
    assert resp.get_json()['attendance']['event_type'] == 'out'
