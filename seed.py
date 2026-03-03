#!/usr/bin/env python
"""Seed script to populate initial employees into the database."""

from app import create_app
from app.models import db, Employee

# List of initial employees
INITIAL_EMPLOYEES = [
    {'name': 'Ameet Kumar', 'department': 'MES'},
    {'name': 'Barath', 'department': 'MES'},
]


def seed_employees():
    """Add initial employees to database if they don't already exist."""
    app = create_app()
    with app.app_context():
        for emp_data in INITIAL_EMPLOYEES:
            # check if employee already exists
            existing = Employee.query.filter_by(name=emp_data['name']).first()
            if not existing:
                emp = Employee(name=emp_data['name'], department=emp_data['department'])
                db.session.add(emp)
                print(f"Added: {emp_data['name']} ({emp_data['department']})")
            else:
                print(f"Skipped (already exists): {emp_data['name']}")
        db.session.commit()
    print("Seeding complete!")


if __name__ == '__main__':
    seed_employees()
