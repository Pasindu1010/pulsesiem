# PulseSIEM - Quick Reference Guide

## 🚀 Start Application

### Development (Quick Testing)
```bash
python app.py
# Opens: http://localhost:5000
# Auth: Disabled | Debug: On
```

### Production (Secure)
```bash
FLASK_ENV=production \
ENABLE_AUTH=True \
SECRET_KEY=your-random-secret \
JWT_SECRET=your-random-jwt \
python app.py
```

### With Docker
```bash
docker-compose up -d
# Runs on http://localhost:5000
```

---

## 🔐 Authentication

### Get JWT Token
```bash
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin"}' | jq -r '.token')
echo $TOKEN
```

### Use Token in Requests
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/stats
```

### Use API Key
```bash
curl -H "X-API-Key: your-api-key-here" \
  http://localhost:5000/api/stats
```

---

## 📊 Common API Calls

### Health Check (No Auth)
```bash
curl http://localhost:5000/health
```

### Get Statistics
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/stats
```

### Get Alerts (with filters)
```bash
curl -H "Authorization: Bearer $TOKEN" \
  'http://localhost:5000/api/alerts?severity=High&limit=50'
```

### Get Severity Chart
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/charts/severity
```

### Get Timeline
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/charts/timeline
```

### Ingest Logs
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/ingest
```

---

## 💾 Database Backups

### Create Backup
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/backup/create
```

### List Backups
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/backup/list
```

### Clean Old Backups
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"keep_days": 30, "keep_count": 10}' \
  http://localhost:5000/api/backup/cleanup
```

### Python Backup Example
```python
from modules.backup import BackupManager

manager = BackupManager()
backup_path = manager.create_backup()
print(f"Created: {backup_path}")

# Restore from backup
manager.restore_backup(backup_path)

# List all
backups = manager.list_backups()
for b in backups:
    print(f"{b['name']} - {b['size_mb']}MB")
```

---

## 🏥 Health & Diagnostics

### Full Health Report
```bash
curl http://localhost:5000/api/health | python -m json.tool
```

### Diagnostics Report
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/diagnostics
```

### Check in Python
```python
from modules.health import get_health_checker

checker = get_health_checker()
health = checker.get_full_health_report()
print(f"Status: {health['status']}")
print(f"Database: {health['database']['status']}")
print(f"CPU: {health['system']['cpu_percent']}%")
print(f"Memory: {health['system']['memory_percent']}%")
```

---

## ⚙️ Configuration

### View Current Config
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/config | python -m json.tool
```

### Common .env Settings
```env
# Development
FLASK_ENV=development
FLASK_DEBUG=True
ENABLE_AUTH=False
LOG_LEVEL=DEBUG

# Production  
FLASK_ENV=production
FLASK_DEBUG=False
ENABLE_AUTH=True
LOG_LEVEL=INFO

# Monitoring
MONITOR_ENABLED=True
MONITOR_INTERVAL=5

# Database
DATABASE_BACKUP_DIR=backups
DATABASE_AUTO_BACKUP=True
```

---

## 🔍 Logging & Troubleshooting

### View Live Logs
```bash
tail -f logs/siem.log
```

### Check for Errors
```bash
grep ERROR logs/siem.log
```

### Filter by Module
```bash
grep "modules/parser" logs/siem.log
```

### Check Startup
```bash
head -20 logs/siem.log
```

---

## 📈 Monitoring Tasks

### Automated Daily Backup
```bash
# Add to cron (daily at 2 AM)
0 2 * * * /usr/bin/curl -s -X POST \
  http://localhost:5000/api/backup/create \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Automated Health Check
```bash
# Add to cron (hourly)
0 * * * * /usr/bin/curl -s http://localhost:5000/health | \
  grep -q healthy || /usr/bin/systemctl restart siem
```

### Alert Status Change
```bash
# Runs every 5 minutes, alerts if unhealthy
*/5 * * * * /path/to/monitor.sh
```

Script `monitor.sh`:
```bash
#!/bin/bash
STATUS=$(curl -s http://localhost:5000/api/health | grep -o '"status":"[^"]*' | cut -d'"' -f4)
if [ "$STATUS" != "healthy" ]; then
  echo "SIEM unhealthy: $STATUS" | mail -s "SIEM Alert" admin@example.com
fi
```

---

## 🐳 Docker Commands

### Build
```bash
docker build -t pulsesiem:latest .
```

### Run Interactive
```bash
docker run -it -p 5000:5000 \
  -v $(pwd)/instance:/app/instance \
  -v $(pwd)/logs:/app/logs \
  pulsesiem:latest
```

### Run Detached
```bash
docker run -d \
  -p 5000:5000 \
  -v $(pwd)/instance:/app/instance \
  -v $(pwd)/logs:/app/logs \
  -e SECRET_KEY=your-secret \
  --name siem \
  pulsesiem:latest
```

### Check Logs
```bash
docker logs -f siem
```

### Stop Container
```bash
docker stop siem
docker remove siem
```

---

## 🔧 Development Commands

### Run Tests
```bash
pytest tests/
```

### Check Syntax
```bash
python -m py_compile app.py modules/*.py
```

### Install Dev Dependencies
```bash
pip install -r requirements.txt
pip install pytest pytest-cov pylint
```

### Format Code
```bash
pip install black
black app.py modules/
```

### Lint Code
```bash
pylint app.py modules/
```

---

## 📝 Configuration Files

### .env Template
```env
FLASK_ENV=production
SECRET_KEY=<generate-random-string>
JWT_SECRET=<generate-random-string>
ENABLE_AUTH=True
DATABASE_PATH=instance/siem.db
LOG_FILE=logs/siem.log
```

### Generate Random Secrets
```bash
# Python
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Linux/macOS
openssl rand -base64 32
```

### Verify Config
```python
from modules.config import Config
errors = Config.validate()
print(errors or "✓ Config valid")
```

---

## 🚨 Common Issues & Solutions

### Port 5000 Already in Use
```bash
# Find process using port
lsof -i :5000

# Kill process
kill -9 <PID>

# Or use different port
python app.py --port 8000
```

### Database Locked
```bash
# Check locks
ls -la instance/

# Restart app
python app.py
```

### Authentication Failed
```bash
# Check JWT secret matches
echo $JWT_SECRET

# Generate new token
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin"}'
```

### High Memory Usage
```bash
# Check system health
curl http://localhost:5000/api/health

# Reduce batch size in .env
MAX_BATCH_PROCESS_LINES=500
```

---

## 📚 Quick Links

- **API Docs**: [API.md](API.md)
- **Deployment**: [DEPLOYMENT.md](DEPLOYMENT.md)
- **Architecture**: [ARCHITECTURE.md](ARCHITECTURE.md)
- **Improvements**: [IMPROVEMENTS_SUMMARY.md](IMPROVEMENTS_SUMMARY.md)

---

## 💡 Pro Tips

1. **Save token to env**: `export TOKEN=$(curl...)`
2. **Pretty print JSON**: Pipe to `python -m json.tool`
3. **Background monitoring**: Use `&` or `nohup`
4. **Performance**: Monitor `/api/health` regularly
5. **Backups**: Automated daily backup via cron
6. **Logs**: Check `logs/siem.log` for issues
7. **Security**: Always use HTTPS in production
8. **Testing**: Use Postman for API testing

---

**For detailed information, see the full documentation files.**
