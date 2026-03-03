"""Notification system for email and SMS alerts."""

from flask import current_app
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from threading import Thread


def send_async_email(app, msg):
    """Send email asynchronously."""
    with app.app_context():
        try:
            server = smtplib.SMTP(
                current_app.config['MAIL_SERVER'],
                current_app.config['MAIL_PORT']
            )
            server.starttls()
            server.login(
                current_app.config['MAIL_USERNAME'],
                current_app.config['MAIL_PASSWORD']
            )
            server.send_message(msg)
            server.quit()
        except Exception as e:
            print(f"Error sending email: {e}")


def send_email(subject, recipients, body, html_body=None):
    """Send email notification."""
    if not current_app.config.get('ENABLE_EMAIL_NOTIFICATIONS'):
        print(f"Email notifications disabled. Would have sent: {subject}")
        return

    if not isinstance(recipients, list):
        recipients = [recipients]

    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = current_app.config['MAIL_USERNAME']
    msg['To'] = ', '.join(recipients)

    # Attach text and HTML body
    msg.attach(MIMEText(body, 'plain'))
    if html_body:
        msg.attach(MIMEText(html_body, 'html'))

    # Send asynchronously
    Thread(
        target=send_async_email,
        args=(current_app._get_current_object(), msg)
    ).start()


def send_late_arrival_alert(employee):
    """Send alert for late arrival."""
    if employee.email:
        subject = f"Late Arrival Alert - {datetime.utcnow().date()}"
        body = f"""
Dear {employee.name},

You have been marked as arriving late today ({datetime.utcnow().date()}).

Please note this in your records.

Best regards,
Arcolab Attendance System
        """
        html_body = f"""
<html>
    <body>
        <h2>Late Arrival Alert</h2>
        <p>Dear {employee.name},</p>
        <p>You have been marked as arriving late today.</p>
        <p><strong>Date:</strong> {datetime.utcnow().date()}</p>
        <p>Please note this in your records.</p>
        <hr>
        <p>Best regards,<br>Arcolab Attendance System</p>
    </body>
</html>
        """
        send_email(subject, employee.email, body, html_body)


def send_violation_alert(employee, violation):
    """Send alert for policy violation."""
    if employee.email:
        subject = f"Policy Violation Alert - {violation.violation_type}"
        body = f"""
Dear {employee.name},

A policy violation has been recorded against your account:

Violation Type: {violation.violation_type}
Date: {violation.violation_date}
Severity: {violation.severity}
Description: {violation.description or 'N/A'}

Please review and contact your manager if you have any questions.

Best regards,
Arcolab Attendance System
        """
        html_body = f"""
<html>
    <body>
        <h2>Policy Violation Alert</h2>
        <p>Dear {employee.name},</p>
        <p>A policy violation has been recorded against your account.</p>
        <ul>
            <li><strong>Type:</strong> {violation.violation_type}</li>
            <li><strong>Date:</strong> {violation.violation_date}</li>
            <li><strong>Severity:</strong> {violation.severity}</li>
            <li><strong>Description:</strong> {violation.description or 'N/A'}</li>
        </ul>
        <p>Please review and contact your manager if you have any questions.</p>
        <hr>
        <p>Best regards,<br>Arcolab Attendance System</p>
    </body>
</html>
        """
        send_email(subject, employee.email, body, html_body)


def send_daily_summary(recipients, summary_data):
    """Send daily attendance summary to managers."""
    subject = f"Daily Attendance Summary - {datetime.utcnow().date()}"
    
    body = f"""
Daily Attendance Report - {datetime.utcnow().date()}

Present: {summary_data.get('present', 0)}
Absent: {summary_data.get('absent', 0)}
Late Arrivals: {summary_data.get('late_arrivals', 0)}
Violations: {summary_data.get('total_violations', 0)}

For detailed information, please check the dashboard.

Best regards,
Arcolab Attendance System
    """

    html_body = f"""
<html>
    <body>
        <h2>Daily Attendance Summary</h2>
        <p><strong>Date:</strong> {datetime.utcnow().date()}</p>
        <table border="1" cellpadding="10">
            <tr>
                <td><strong>Metric</strong></td>
                <td><strong>Count</strong></td>
            </tr>
            <tr>
                <td>Present</td>
                <td>{summary_data.get('present', 0)}</td>
            </tr>
            <tr>
                <td>Absent</td>
                <td>{summary_data.get('absent', 0)}</td>
            </tr>
            <tr>
                <td>Late Arrivals</td>
                <td>{summary_data.get('late_arrivals', 0)}</td>
            </tr>
            <tr>
                <td style="background: #ffe5e5;">Violations</td>
                <td style="background: #ffe5e5;">{summary_data.get('total_violations', 0)}</td>
            </tr>
        </table>
        <p>For detailed information, please check the dashboard.</p>
        <hr>
        <p>Best regards,<br>Arcolab Attendance System</p>
    </body>
</html>
    """
    
    send_email(subject, recipients, body, html_body)


def send_sms(phone_number, message):
    """Send SMS notification (requires Twilio setup)."""
    if not current_app.config.get('ENABLE_SMS_NOTIFICATIONS'):
        print(f"SMS notifications disabled. Would have sent to {phone_number}: {message}")
        return

    try:
        from twilio.rest import Client
        
        account_sid = current_app.config.get('TWILIO_ACCOUNT_SID')
        auth_token = current_app.config.get('TWILIO_AUTH_TOKEN')
        from_number = current_app.config.get('TWILIO_PHONE_NUMBER')
        
        if not all([account_sid, auth_token, from_number]):
            print("Twilio credentials not configured")
            return

        client = Client(account_sid, auth_token)
        message = client.messages.create(
            body=message,
            from_=from_number,
            to=phone_number
        )
        return message.sid
    except Exception as e:
        print(f"Error sending SMS: {e}")
        return None


def notify_late_arrival(employee):
    """Notify about late arrival via email or SMS."""
    if employee.email:
        send_late_arrival_alert(employee)
    if employee.phone:
        message = f"Hello {employee.name}, you have been marked as arriving late today."
        send_sms(employee.phone, message)


def notify_policy_violation(employee, violation):
    """Notify about policy violation."""
    if employee.email:
        send_violation_alert(employee, violation)
    if employee.phone:
        message = f"Alert: {violation.violation_type} recorded for your account on {violation.violation_date}"
        send_sms(employee.phone, message)
