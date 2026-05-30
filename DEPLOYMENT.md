# PulseSIEM – Deployment & Production Guide

## Table of Contents
1. [System Requirements](#system-requirements)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Authentication Setup](#authentication-setup)
5. [Running the Application](#running-the-application)
6. [Backup & Recovery](#backup--recovery)
7. [Monitoring & Health Checks](#monitoring--health-checks)
8. [Docker Deployment](#docker-deployment)
9. [Production Deployment](#production-deployment)
10. [Troubleshooting](#troubleshooting)

---

## System Requirements

### Minimum Requirements
- **Python**: 3.10 or higher
- **RAM**: 2 GB
- **Disk Space**: 5 GB (for logs and database)
- **OS**: Windows, Linux, or macOS

### Recommended for Production
- **Python**: 3.12+
- **RAM**: 4-8 GB
- **Disk Space**: 50+ GB
- **CPU**: 4+ cores
- **Database**: SQLite (current) or PostgreSQL (future)
- **Web Server**: Gunicorn/uWSGI behind Nginx/Apache

---

## Installation

### Step 1: Clone/Setup Project
```bash
cd d:\siem_project  # or your installation directory
```

### Step 2: Create Virtual Environment
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux/macOS
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Create Directories
```bash
mkdir -p logs backups data instance
```

---

## Configuration

### Using .env File
1. Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

2. Edit `.env` with your settings:
```env
# Environment
FLASK_ENV=production
FLASK_DEBUG=False

# Security (CHANGE THESE!)
SECRET_KEY=your-very-secure-secret-key-minimum-32-chars
JWT_SECRET=your-very-secure-jwt-secret-key-minimum-32-chars

# Authentication
ENABLE_AUTH=True
API_KEY_ENABLED=True
API_KEYS=your-api-key-1,your-api-key-2

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/siem.log

# Database
DATABASE_PATH=instance/siem.db
DATABASE_BACKUP_DIR=backups
DATABASE_AUTO_BACKUP=True

# Monitoring
MONITOR_ENABLED=True
MONITOR_INTERVAL=5

# Log Sources
SIEM_LOG_FILE=/path/to/system/logs
SIEM_LOG_SOURCES=/var/log/auth.log,/var/log/syslog

# Email Alerts (optional)
ENABLE_EMAIL_ALERTS=False
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
ALERT_EMAIL_TO=admin@yourdomain.com
```

### Using config.json
Create `config.json` for JSON-based configuration:
```json
{
  "FLASK_ENV": "production",
  "ENABLE_AUTH": true,
  "LOG_LEVEL": "INFO",
  "MONITOR_INTERVAL": 5
}
```

---

## Authentication Setup

### Generating API Keys
```python
from modules.auth import generate_api_key

api_key = generate_api_key()
print(f"New API Key: {api_key}")
```

### JWT Token Usage

#### Get Token (Login)
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin"}'
```

Response:
```json
{
  "message": "Login successful",
  "token": "eyJhbGc...",
  "expires_in": 86400
}
```

#### Use Token in Requests
```bash
curl -H "Authorization: Bearer <TOKEN>" \
  http://localhost:5000/api/stats
```

#### Use API Key
```bash
curl -H "X-API-Key: your-api-key-here" \
  http://localhost:5000/api/stats
```

---

## Running the Application

### Development Mode
```bash
python app.py
```
- Debug mode: ON
- Auto-reload: ON
- http://127.0.0.1:5000

### Production Mode
Use a production WSGI server:

#### Gunicorn (Recommended)
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

#### uWSGI
```bash
pip install uwsgi
uwsgi --http :5000 --wsgi-file app.py --callable app --processes 4 --threads 2
```

---

## Backup & Recovery

### Create Manual Backup
```bash
curl -X POST http://localhost:5000/api/backup/create \
  -H "Authorization: Bearer <TOKEN>"
```

### List Available Backups
```bash
curl http://localhost:5000/api/backup/list \
  -H "Authorization: Bearer <TOKEN>"
```

### Cleanup Old Backups
```bash
curl -X POST http://localhost:5000/api/backup/cleanup \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"keep_days": 30, "keep_count": 10}'
```

### Python-based Backup
```python
from modules.backup import BackupManager

manager = BackupManager()

# Create backup
backup_path = manager.create_backup()
print(f"Backup created: {backup_path}")

# List backups
backups = manager.list_backups()
for backup in backups:
    print(f"{backup['name']} - {backup['size']} bytes")

# Restore from backup
manager.restore_backup(backup_path)

# Clean up old backups
deleted = manager.cleanup_old_backups(keep_days=30, keep_count=10)
print(f"Deleted {deleted} old backups")
```

---

## Monitoring & Health Checks

### Health Check Endpoint
```bash
curl http://localhost:5000/health
```

Response:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "ok"
}
```

### Detailed Health Report
```bash
curl http://localhost:5000/api/health
```

### Diagnostic Report
```bash
curl http://localhost:5000/api/diagnostics \
  -H "Authorization: Bearer <TOKEN>"
```

### Python-based Health Check
```python
from modules.health import get_health_checker

checker = get_health_checker()

# Full health report
health = checker.get_full_health_report()
print(f"Overall Status: {health['status']}")
print(f"Database: {health['database']['status']}")
print(f"CPU: {health['system']['cpu_percent']}%")
print(f"Memory: {health['system']['memory_percent']}%")

# Diagnostic report
diagnostics = checker.diagnose()
print(diagnostics)
```

---

## Docker Deployment

### Build Docker Image
Create `Dockerfile`:
```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_ENV=production
ENV FLASK_DEBUG=False

EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

### Build and Run
```bash
# Build
docker build -t pulsesiem:latest .

# Run
docker run -d \
  -p 5000:5000 \
  -v $(pwd)/instance:/app/instance \
  -v $(pwd)/logs:/app/logs \
  -v $(pwd)/backups:/app/backups \
  -e SECRET_KEY=your-secret \
  -e JWT_SECRET=your-jwt-secret \
  --name pulsesiem \
  pulsesiem:latest
```

### Docker Compose
Create `docker-compose.yml`:
```yaml
version: '3.8'

services:
  siem:
    image: pulsesiem:latest
    ports:
      - "5000:5000"
    volumes:
      - ./instance:/app/instance
      - ./logs:/app/logs
      - ./backups:/app/backups
    environment:
      FLASK_ENV: production
      SECRET_KEY: ${SECRET_KEY}
      JWT_SECRET: ${JWT_SECRET}
      ENABLE_AUTH: "True"
    restart: unless-stopped
```

Run with:
```bash
docker-compose up -d
```

---

## Production Deployment

### 1. Security Hardening
- [ ] Change all secrets (SECRET_KEY, JWT_SECRET)
- [ ] Enable authentication (ENABLE_AUTH=True)
- [ ] Set up API keys
- [ ] Use HTTPS/TLS (via reverse proxy)
- [ ] Configure CORS properly
- [ ] Set strong database passwords

### 2. Performance Optimization
- [ ] Use Gunicorn with 4-8 workers
- [ ] Configure Nginx as reverse proxy
- [ ] Enable caching headers
- [ ] Set up log rotation
- [ ] Monitor system resources

### 3. Monitoring Setup
```bash
# Set up daily health checks via cron
0 * * * * curl -s http://localhost:5000/health | grep healthy
```

### 4. Backup Strategy
```bash
# Daily automatic backups
0 2 * * * curl -X POST http://localhost:5000/api/backup/create \
  -H "Authorization: Bearer <TOKEN>"

# Weekly cleanup
0 3 * * 0 curl -X POST http://localhost:5000/api/backup/cleanup \
  -H "Authorization: Bearer <TOKEN>"
```

### 5. Log Management
- Use log rotation (logrotate on Linux)
- Archive old logs
- Monitor log size
- Set appropriate log level

### 6. Nginx Configuration Example
```nginx
upstream siem_app {
    server localhost:5000;
}

server {
    listen 443 ssl;
    server_name siem.yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://siem_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name siem.yourdomain.com;
    return 301 https://$server_name$request_uri;
}
```

---

## Troubleshooting

### Application Won't Start

1. Check Python version:
```bash
python --version  # Must be 3.10+
```

2. Check dependencies:
```bash
pip list | grep -E "Flask|PyJWT|psutil"
```

3. Check database:
```bash
python -c "from modules import database as db; db.init_db()"
```

4. Check logs:
```bash
tail -f logs/siem.log
```

### Database Issues

Check database integrity:
```python
from modules.health import get_health_checker
checker = get_health_checker()
health = checker.check_database()
print(health)
```

### Authentication Issues

Verify API key:
```python
from modules.auth import verify_api_key
result = verify_api_key("your-api-key")
print(f"Valid: {result}")
```

Test JWT token:
```python
from modules.auth import generate_jwt_token, verify_jwt_token

token = generate_jwt_token("user_1", "admin")
payload = verify_jwt_token(token)
print(f"Payload: {payload}")
```

### High Resource Usage

Check system health:
```bash
curl http://localhost:5000/api/health | python -m json.tool
```

### Log File Issues

Check log configuration:
```python
from modules.config import Config
print(f"Log file: {Config.LOG_FILE}")
print(f"Log level: {Config.LOG_LEVEL}")
```

---

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| Port 5000 already in use | Change `port` in app.py or kill process using the port |
| Database locked | Close other app instances, restart application |
| High memory usage | Reduce `MAX_BATCH_PROCESS_LINES` in config |
| Slow log parsing | Split logs into smaller files, increase `MONITOR_INTERVAL` |
| Authentication failed | Check JWT_SECRET matches between login and validation |

---

## Support & Documentation

- **Issues**: Create an issue on GitHub
- **Logs**: Check `logs/siem.log` for detailed information
- **Diagnostics**: Run `/api/diagnostics` endpoint
- **Health**: Check `/api/health` endpoint regularly

---

**Last Updated**: May 2026  
**Version**: 1.0.0
