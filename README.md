# Attendance Management System

A comprehensive **production-grade attendance management system** with face recognition, real-time analytics, reporting, and notification capabilities. Built with Flask, SQLAlchemy, and integrated with optional email/SMS alerts.

## 🚀 Features

### Core Features
- ✅ **Employee Management** - Add, update, and manage employee profiles with departments and shifts
- ✅ **Attendance Tracking** - Manual and face-recognition-based check-in/check-out
- ✅ **Real-Time Dashboard** - Interactive web dashboard with live attendance metrics
- ✅ **Overtime Calculation** - Automatic tracking of working hours and overtime
- ✅ **Late Arrival Detection** - Automatic flagging of late arrivals based on shift policies
- ✅ **Policy Violations** - Track and monitor policy violations with severity levels
- ✅ **Audit Logging** - Full audit trail of all system actions

### Advanced Features
- 📊 **Analytics & Reports** - Daily, weekly, and monthly attendance reports with trends
- 👥 **Shift Management** - Define and manage employee shifts with policy start/end times
- 🔔 **Notifications** - Email and SMS alerts for late arrivals and policy violations
- 🔐 **Admin Panel** - CRUD operations for employees, shifts, and system management
- 🔑 **API Authentication** - Secure API with API key-based authentication
- 📈 **Attendance Trends** - Visual analytics for attendance patterns
- 🗄️ **Data Validation** - Comprehensive validation using Marshmallow schemas
- 🧪 **Comprehensive Testing** - Full test coverage with 30+ unit and integration tests

## 📋 Project Structure

```
.
├── app/
│   ├── __init__.py                 # Application factory and setup
│   ├── models.py                   # Database models (Employee, Attendance, Shift, etc.)
│   ├── routes.py                   # Main API endpoints
│   ├── admin_routes.py             # Admin panel endpoints
│   ├── reporting_routes.py         # Analytics and reporting endpoints
│   ├── shift_routes.py             # Shift management endpoints
│   ├── schemas.py                  # Marshmallow validation schemas
│   ├── face_utils.py               # Face recognition utilities
│   ├── utils.py                    # Helper functions (audit, time calculations)
│   ├── notifications.py            # Email and SMS notification system
│   └── templates/
│       └── dashboard.html          # Interactive web dashboard
├── tests/
│   ├── test_app.py                 # Original tests
│   └── test_comprehensive.py       # Comprehensive test suite (30+ tests)
├── requirements.txt                # Python dependencies
├── run.py                          # Application entry point
├── seed.py                         # Database seed/initialization
└── .env                            # Environment configuration
```

## 🛠️ Installation

### Prerequisites
- Python 3.8+
- Virtual environment tool (venv, virtualenv, or conda)

### 1. Clone and Setup

```bash
git clone <repository-url>
cd CodeSpace
```

### 2. Create Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Create a `.env` file with your configuration:

```bash
# API Configuration
API_KEY=your-secure-api-key-here

# Email Configuration (optional)
ENABLE_EMAIL_NOTIFICATIONS=false
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password

# SMS Configuration (optional)
ENABLE_SMS_NOTIFICATIONS=false
SMS_PROVIDER=twilio
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_PHONE_NUMBER=+1234567890
```

### 5. Initialize Database

```bash
python run.py
# The database will be automatically created
```

## 🚀 Quick Start

### Start the Server

```bash
python run.py
# Server runs on http://localhost:5000
```

### Access the Dashboard

Open your browser and visit:
```
http://localhost:5000/dashboard
```

Set your API key in the dashboard to start using the system.

## 📡 API Endpoints

### Authentication
All API endpoints (except `/` and `/dashboard`) require the `X-API-KEY` header.

### Main Endpoints

#### Employees
- `GET /employees` - List employees with filtering and pagination
  - Query params: `page`, `per_page`, `department`, `status`, `name`
- `POST /employees` - Create new employee
- `GET /employees/<id>/face` - Get employee face encoding
- `POST /employees/<id>/face` - Upload employee face image

#### Attendance
- `POST /attendance/checkin` - Check in employee
- `POST /attendance/checkout` - Check out employee
- `GET /attendance/<emp_id>` - Get employee attendance records
  - Query params: `page`, `per_page`, `start_date`, `end_date`, `event_type`
- `POST /attendance/scan` - Check in via face recognition

#### Shifts
- `GET /shifts` - List all shifts
- `GET /shifts/<id>` - Get shift details
- `GET /shifts/<id>/employees` - Get employees in shift
- `GET /shifts/<id>/working-today` - Get shift status for today

### Admin Endpoints (Require Admin Key)

#### Employee Management
- `POST /admin/employees` - Create employee
- `PUT /admin/employees/<id>` - Update employee
- `DELETE /admin/employees/<id>` - Soft-delete employee
- `GET /admin/employees` - List all employees with advanced filtering

#### Shift Management
- `POST /admin/shifts` - Create shift
- `PUT /admin/shifts/<id>` - Update shift
- `DELETE /admin/shifts/<id>` - Delete shift
- `GET /admin/shifts` - List all shifts

#### Violations & Audit
- `GET /admin/violations` - List policy violations
- `GET /admin/audit-logs` - View audit trail

### Reporting Endpoints

- `GET /reports/daily` - Daily attendance report
  - Query: `date` (YYYY-MM-DD)
- `GET /reports/weekly` - Weekly report
  - Query: `start_date` (YYYY-MM-DD)
- `GET /reports/monthly` - Monthly report
  - Query: `start_date` (YYYY-MM-DD)
- `GET /reports/employee/<id>/summary` - Employee summary
- `GET /reports/trends` - Attendance trends
  - Query: `days` (default: 30)

## 💡 Usage Examples

### Create Employee
```bash
curl -X POST http://localhost:5000/api/employees \
  -H "X-API-KEY: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"name": "John Doe", "department": "Engineering", "email": "john@example.com"}'
```

### Check In
```bash
curl -X POST http://localhost:5000/attendance/checkin \
  -H "X-API-KEY: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"employee_id": 1}'
```

### Get Attendance with Filters
```bash
curl "http://localhost:5000/attendance/1?event_type=in&start_date=2024-01-01&end_date=2024-01-31" \
  -H "X-API-KEY: your-api-key"
```

### Generate Daily Report
```bash
curl "http://localhost:5000/reports/daily?date=2024-01-15" \
  -H "X-API-KEY: your-api-key"
```

## 🎛️ Dashboard Features

The interactive web dashboard includes:

1. **Real-Time Metrics**
   - Present/Absent count
   - Late arrivals today
   - Policy violations

2. **Attendance Tab**
   - View attendance records
   - Filter by date range, employee, event type
   - Pagination support

3. **Employees Tab**
   - List all employees
   - Search and filter by department/status
   - Add new employees
   - View employee details

4. **Reports Tab**
   - Daily/Weekly/Monthly reports
   - Employee summaries
   - Attendance trends

5. **Violations Tab**
   - View policy violations
   - Filter by severity and employee
   - Track violation history

6. **Shifts Tab**
   - View all shifts
   - See employees per shift

## 🔔 Notifications

### Email Notifications
Set `ENABLE_EMAIL_NOTIFICATIONS=true` in `.env` and configure SMTP settings to enable:
- Late arrival alerts
- Policy violation notifications
- Daily summary reports

### SMS Notifications
Set `ENABLE_SMS_NOTIFICATIONS=true` and configure Twilio credentials to enable phone alerts.

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_comprehensive.py -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

**Test Coverage:**
- 30+ unit and integration tests
- Employee CRUD operations
- Attendance tracking
- Shift management
- Admin endpoints
- Reporting functionality
- Authorization and authentication
- Pagination and filtering
- Data validation

## 🗄️ Database Models

### Employee
- Basic info: name, email, phone
- Organization: department, shift
- Face: face_encoding for recognition
- Status: active, inactive, on_leave
- Timestamps: created_at, updated_at

### Attendance
- employee_id: Reference to employee
- timestamp: When check-in/out occurred
- event_type: 'in' or 'out'
- is_late: Automatically detected
- overtime_minutes: Calculated at checkout

### Shift
- name: Shift identifier
- start_time / end_time: Shift hours
- policy_start_hour / policy_end_hour: Expected arrival/departure time

### PolicyViolation
- employee_id: Employee with violation
- violation_type: late_arrival, early_departure, absent
- severity: low, medium, high
- violation_date: When violation occurred

### AuditLog
- action: CREATE, UPDATE, DELETE, CHECKIN, CHECKOUT
- entity_type: Employee, Attendance, Shift
- old_values / new_values: JSON diff
- user_id: Who performed action
- timestamp: When action occurred

## 🔐 Security & Best Practices

1. **API Key Authentication** - Secure all endpoints with API keys
2. **Soft Deletes** - Employees marked inactive, not deleted
3. **Audit Trails** - All changes logged for compliance
4. **Data Validation** - Marshmallow schemas validate all inputs
5. **CORS Enabled** - Dashboard can be hosted separately
6. **Timezone Aware** - All timestamps in UTC

## 🤝 Contributing

To extend the system:

1. Add new routes in `app/routes*.py`
2. Update models in `app/models.py`
3. Add validation in `app/schemas.py`
4. Add tests in `tests/`
5. Update documentation in README.md

## 📄 License

See LICENSE file for details.

## 📞 Support
ameet2002.github.com

For issues or questions, please refer to the documentation or contact the development team.

---

**Version:** 2.0  
**Last Updated:** 2024  
**Maintained By:** Arcolab Team

   - `POST /employees/<id>/face` to upload a face image for an employee (multipart form field named `image` or a JSON `image_base64` value)
   - `POST /attendance/checkin` with `{"employee_id": <id>}` to record a check‑in
   - `POST /attendance/checkout` with `{"employee_id": <id>}` to record a check‑out
   - `GET /attendance/<id>` to fetch attendance records for a given employee
   - `POST /attendance/scan` with an image to perform face‑based clock in/out

5. **Run tests**:

   ```bash
   pytest -q
   ```

6. **Extend the system** – here are some next steps to make this production‑ready:
   - add **authentication & authorization** (JWT, OAuth2, or integration with corporate SSO)
   - build a **web UI** or mobile frontend displaying employee lists, calendars and reports
   - implement **reporting/export** (CSV/Excel/PDF of attendance data and summaries)
   - support **scheduled shifts** and automate check‑out reminders or overtime calculations
   - switch to a managed database (PostgreSQL/MySQL) and configure migrations with Alembic
   - add logging, error tracking, and deploy behind a WSGI server such as Gunicorn
   - containerize the application with Docker and set up CI/CD pipelines

Happy building your Attendance system! 🏢
