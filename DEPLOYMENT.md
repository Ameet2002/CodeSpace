# Deployment Guide - Arcolab Attendance System

## 📦 Production Deployment

This guide covers deploying the Arcolab Attendance System to a production environment.

## Prerequisites

- Server with Python 3.8+
- PostgreSQL or MySQL (for production)
- Redis (optional, for async tasks)
- Domain name and SSL certificate
- Twilio account (optional, for SMS)

## 1. Server Setup

### Ubuntu/Debian

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install python3 python3-pip python3-venv -y

# Install PostgreSQL
sudo apt install postgresql postgresql-contrib -y

# Install Redis (optional)
sudo apt install redis-server -y

# Install Nginx (for reverse proxy)
sudo apt install nginx -y
```

### Create Application User

```bash
# Create dedicated user
sudo useradd -m -s /bin/bash arcolab
sudo su - arcolab
```

## 2. Clone and Setup Application

```bash
# Clone repository
git clone <repository-url> attendance-system
cd attendance-system

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file with production settings
nano .env
```

## 3. PostgreSQL Configuration

```bash
# Create database and user
sudo -u postgres psql
```

```sql
CREATE USER arcolab WITH PASSWORD 'strong-password';
CREATE DATABASE arcolab OWNER arcolab;
ALTER ROLE arcolab SET client_encoding TO 'utf8';
ALTER ROLE arcolab SET default_transaction_isolation TO 'read committed';
ALTER ROLE arcolab SET default_transaction_deferrable TO on;
ALTER ROLE arcolab SET default_tzinfo TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE arcolab TO arcolab;
\q
```

## 4. Update .env for Production

```bash
# Production API Key (use strong random string)
API_KEY=$(openssl rand -hex 32)

# Database
SQLALCHEMY_DATABASE_URI=postgresql://arcolab:password@localhost/arcolab

# Email Configuration
ENABLE_EMAIL_NOTIFICATIONS=true
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=app-specific-password

# Flask Configuration
FLASK_ENV=production
SECRET_KEY=$(openssl rand -hex 32)
```

## 5. Initialize Database

```bash
source venv/bin/activate
python3 -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"
```

## 6. Setup Systemd Service

Create `/etc/systemd/system/arcolab.service`:

```ini
[Unit]
Description=Arcolab Attendance System
After=network.target

[Service]
User=arcolab
WorkingDirectory=/home/arcolab/attendance-system
Environment="PATH=/home/arcolab/attendance-system/venv/bin"
ExecStart=/home/arcolab/attendance-system/venv/bin/python -m gunicorn \
    --workers 4 \
    --worker-class sync \
    --bind 127.0.0.1:5000 \
    --timeout 120 \
    --access-logfile /var/log/arcolab/access.log \
    --error-logfile /var/log/arcolab/error.log \
    run:app

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Create log directory:
```bash
sudo mkdir -p /var/log/arcolab
sudo chown arcolab:arcolab /var/log/arcolab
```

Enable and start service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable arcolab
sudo systemctl start arcolab
sudo systemctl status arcolab
```

## 7. Configure Nginx

Create `/etc/nginx/sites-available/arcolab`:

```nginx
upstream arcolab {
    server 127.0.0.1:5000;
}

server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    
    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    # SSL certificates (use Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    # Reverse proxy
    location / {
        proxy_pass http://arcolab;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
    }

    # Static files
    location /static/ {
        alias /home/arcolab/attendance-system/app/static/;
        expires 30d;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/arcolab /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

## 8. SSL Certificate (Let's Encrypt)

```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot certonly --nginx -d yourdomain.com -d www.yourdomain.com
```

Auto-renewal:
```bash
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

## 9. Backup Strategy

### Database Backup Script

Create `/home/arcolab/backup-db.sh`:

```bash
#!/bin/bash
BACKUP_DIR="/home/arcolab/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/arcolab_$DATE.sql"

mkdir -p "$BACKUP_DIR"
pg_dump arcolab > "$BACKUP_FILE"
gzip "$BACKUP_FILE"

# Keep only last 30 days
find "$BACKUP_DIR" -type f -mtime +30 -delete

# Optional: Upload to cloud storage
# aws s3 cp "$BACKUP_FILE.gz" s3://your-bucket/backups/
```

Make executable and add to crontab:
```bash
chmod +x /home/arcolab/backup-db.sh
crontab -e
# Add: 0 2 * * * /home/arcolab/backup-db.sh
```

## 10. Monitoring

### Check Service Status
```bash
sudo systemctl status arcolab
sudo journalctl -u arcolab -f
```

### Monitor Logs
```bash
tail -f /var/log/arcolab/access.log
tail -f /var/log/arcolab/error.log
```

### Install Monitoring Tools (Optional)

```bash
# Prometheus for metrics
# Grafana for visualization
# ELK Stack for log aggregation
```

## 11. Security Hardening

### Firewall Configuration

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

### Fail2Ban

```bash
sudo apt install fail2ban -y
sudo systemctl enable fail2ban
sudo systemctl start fail2ban
```

### Keep System Updated

```bash
sudo apt install unattended-upgrades -y
sudo systemctl enable unattended-upgrades
```

## 12. Performance Optimization

### Gunicorn Workers
Adjust in systemd service based on CPU cores:
```
workers = (2 * CPU_CORES) + 1
```

### Database Connection Pooling
In production `.env`:
```
SQLALCHEMY_ENGINE_OPTIONS={
    "pool_size": 20,
    "pool_recycle": 3600,
    "pool_pre_ping": true,
}
```

### Redis Caching (Optional)
```bash
# Install Redis client
pip install redis

# In app: Use Redis for session/cache
```

## 13. Health Checks

Create monitoring endpoint check:
```bash
curl https://yourdomain.com/api/health -H "X-API-KEY: your-api-key"
```

Add to cron for alerting:
```bash
*/5 * * * * curl -f https://yourdomain.com/api/health || alert-admin
```

## 14. Rollback Procedure

### If deployment fails:

```bash
# Stop service
sudo systemctl stop arcolab

# Revert to previous commit
cd /home/arcolab/attendance-system
git revert HEAD
source venv/bin/activate
pip install -r requirements.txt

# Restart
sudo systemctl start arcolab
```

## 15. Post-Deployment Checklist

- [ ] SSL certificate properly installed
- [ ] Database backed up
- [ ] Environment variables configured
- [ ] Admin API key set and documented
- [ ] Email notifications tested
- [ ] Logs being written correctly
- [ ] Performance metrics being collected
- [ ] Monitoring alerts configured
- [ ] Firewall rules applied
- [ ] Regular backup schedule running
- [ ] Health checks passing
- [ ] Dashboard accessible via domain
- [ ] API endpoints responding correctly

## Troubleshooting

### Application not starting
```bash
journalctl -u arcolab -e
# Check logs for errors
```

### Database connection issues
```bash
psql -U arcolab -d arcolab -c "SELECT 1;"
```

### Port already in use
```bash
sudo lsof -i :5000
sudo kill -9 <PID>
```

### Nginx 502 Bad Gateway
```bash
sudo systemctl restart arcolab
sudo systemctl reload nginx
```

---

**Version:** 2.0  
**Last Updated:** March 3, 2024  

For production support, contact the development team.
