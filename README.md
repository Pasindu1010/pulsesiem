# PulseSIEM – Production-Ready Lightweight SIEM

**A lightweight, rule-based Security Information & Event Monitoring (SIEM) system with built-in authentication, backup management, and comprehensive REST API.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-brightgreen.svg)](https://www.python.org/downloads/)
[![Flask 3.0+](https://img.shields.io/badge/Flask-3.0%2B-blue.svg)](https://flask.palletsprojects.com/)

---

## ✨ Features

### Core SIEM Capabilities
- 📊 **Real-time Log Analysis** – Parses and analyzes security logs in real-time
- 🎯 **Rule-Based Detection** – Detect threats using predefined security rules
- 📈 **Live Dashboard** – Dark-themed web interface with charts and metrics
- 🔍 **Continuous Monitoring** – Background file tailing for streaming log sources
- 📉 **Performance Metrics** – Track detection accuracy, parsing speed, resource usage

### Production Features
- 🔐 **Authentication** – JWT tokens and API keys
- 🔄 **Automated Backups** – Database backup and recovery with retention policies
- 📋 **Structured Logging** – Comprehensive application logging with rotation
- ⚙️ **Configuration Management** – Environment-based config with .env support
- 🏥 **Health Monitoring** – System health checks and diagnostics
- 🚨 **Error Handling** – Graceful error recovery and reporting
- 📚 **REST API** – Comprehensive API for integration
- 🐳 **Docker Ready** – Containerization support

---

## 📋 Quick Start

### 1. Prerequisites
- **Python** 3.10 or higher
- **pip** or similar package manager
- ~500MB free disk space

### 2. Installation
```bash
# Clone/download the project
cd d:\siem_project

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration
```bash
# Copy example configuration
cp .env.example .env

# Edit .env with your settings (optional for development)
# For development, default .env is already set up
```

### 4. Run Application
```bash
python app.py
```

You should see:
```
============================================================
  PulseSIEM Dashboard – http://127.0.0.1:5000
  Authentication: Disabled
============================================================
Running on all addresses (0.0.0.0)
Running on http://127.0.0.1:5000
```

### 5. Access Dashboard
Open your browser to **http://127.0.0.1:5000** and click **"INGEST LOGS"** to start analyzing logs.

---

## 🔧 Configuration

### Environment Variables (.env file)
```env
# Application
FLASK_ENV=development
FLASK_DEBUG=True

# Security (change in production!)
SECRET_KEY=your-secret-key-here
JWT_SECRET=your-jwt-secret-here

# Authentication
ENABLE_AUTH=False
API_KEY_ENABLED=True
API_KEYS=dev-key-1,dev-key-2

# Logging
LOG_LEVEL=DEBUG
LOG_FILE=logs/siem.log

# Database
DATABASE_PATH=instance/siem.db
DATABASE_BACKUP_DIR=backups

# Log Sources
SIEM_LOG_FILE=data/sample_logs.txt
SIEM_LOG_SOURCES=

# Monitoring
MONITOR_ENABLED=True
MONITOR_INTERVAL=5
```

See [`.env.example`](.env.example) for all available options.

---

## 📡 API Usage

### Authentication
```bash
# Get JWT Token
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin"}' | jq -r '.token')

# Use token in requests
curl -H "Authorization: Bearer $TOKEN" http://localhost:5000/api/stats
```

### Common Endpoints
```bash
# Health check (no auth required)
curl http://localhost:5000/health

# Get statistics
curl -H "Authorization: Bearer $TOKEN" http://localhost:5000/api/stats

# Get alerts
curl -H "Authorization: Bearer $TOKEN" \
  'http://localhost:5000/api/alerts?severity=High&limit=50'

# Create backup
curl -X POST -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/backup/create

# Get diagnostics
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/diagnostics
```

See [API.md](API.md) for complete endpoint documentation.

---

## 📚 Documentation

| Document | Purpose |
|----------|---------|
| [DEPLOYMENT.md](DEPLOYMENT.md) | Production deployment, Docker, security hardening |
| [API.md](API.md) | REST API endpoint reference and examples |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System design, module structure, extension points |
| [.env.example](.env.example) | Configuration template |

---

## 🏗️ Project Structure

```
siem_project/
├── app.py                          ← Flask app entry point
├── requirements.txt                ← Python dependencies
├── .env                            ← Configuration (gitignored)
├── .env.example                    ← Configuration template
│
├── modules/                        ← Core modules
│   ├── __init__.py
│   ├── parser.py                  ← Log parsing (regex-based)
│   ├── rule_engine.py             ← Detection rules
│   ├── database.py                ← SQLite operations
│   ├── logger.py                  ← Structured logging
│   ├── config.py                  ← Configuration management
│   ├── auth.py                    ← JWT & API key auth
│   ├── backup.py                  ← Database backup/recovery
│   ├── health.py                  ← Health monitoring
│   ├── error_handler.py           ← Error handling
│   └── evaluator.py               ← Performance metrics
│
├── templates/
│   └── dashboard.html             ← Web dashboard
│
├── static/
│   ├── css/                       ← Stylesheets
│   └── js/                        ← JavaScript
│
├── data/
│   ├── sample_logs.txt            ← Sample log data
│   └── sample_labels.json         ← Ground truth labels
│
├── logs/                          ← Application logs (auto-created)
├── backups/                       ← Database backups (auto-created)
├── instance/                      ← Instance files (auto-created)
│   └── siem.db                   ← SQLite database
│
├── README.md                      ← This file
├── DEPLOYMENT.md                  ← Deployment guide
├── API.md                        ← API documentation
├── ARCHITECTURE.md               ← Architecture guide
├── Dockerfile                    ← Docker image
└── docker-compose.yml            ← Docker compose
```

---

## 🚀 Advanced Usage

### Using Custom Log Sources
```bash
# Single log file
SIEM_LOG_FILE=/var/log/auth.log python app.py

# Multiple sources
SIEM_LOG_SOURCES=/var/log/auth.log,/var/log/secure python app.py
```

### Enable Authentication
```bash
ENABLE_AUTH=True \
SECRET_KEY=your-secret-key \
JWT_SECRET=your-jwt-secret \
python app.py
```

### Docker Deployment
```bash
# Build image
docker build -t pulsesiem:latest .

# Run container
docker run -p 5000:5000 \
  -v $(pwd)/instance:/app/instance \
  -v $(pwd)/logs:/app/logs \
  -e SECRET_KEY=your-secret \
  pulsesiem:latest
```

### Production Deployment with Gunicorn
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

---

## 🔒 Security Recommendations

### For Development
- Authentication is **disabled by default**
- Use default API keys for testing
- Debug mode is **on**

### For Production
1. ✅ **Change all secrets**
   ```env
   SECRET_KEY=<random-32-char-string>
   JWT_SECRET=<random-32-char-string>
   ```

2. ✅ **Enable authentication**
   ```env
   ENABLE_AUTH=True
   FLASK_DEBUG=False
   FLASK_ENV=production
   ```

3. ✅ **Use production WSGI server** (Gunicorn, uWSGI)

4. ✅ **Setup HTTPS/TLS** (via Nginx/Apache reverse proxy)

5. ✅ **Setup automated backups**
   ```bash
   # Daily backups via cron
   0 2 * * * curl -X POST http://localhost:5000/api/backup/create \
     -H "Authorization: Bearer <TOKEN>"
   ```

6. ✅ **Monitor system health**
   ```bash
   # Check health regularly
   curl http://localhost:5000/api/health
   ```

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed security hardening guide.

---

## 📊 Features in Detail

### Real-Time Monitoring
- Continuous file tailing for streaming logs
- Configurable monitoring interval (default: 5s)
- Automatic alert ingestion
- Background thread architecture

### Threat Detection Rules
- SSH brute-force detection
- Failed login attempts
- Suspicious command execution
- (Extensible with custom rules)

### Performance Metrics
- Detection accuracy (precision, recall, F1)
- Parsing speed (logs/second)
- Resource usage (CPU, memory)
- Database statistics

### Data Backup & Recovery
- Automatic daily backups
- Manual backup creation
- Backup restoration
- Automated cleanup policies

### Health Monitoring
- System resource checks
- Database integrity verification
- Log file accessibility
- Comprehensive diagnostics

---

## 🛠️ Development

### Running Tests
```bash
pytest tests/
```

### Adding Detection Rules
Edit `modules/rule_engine.py`:
```python
{
    "name": "YOUR_RULE_NAME",
    "description": "Rule description",
    "severity": "High",  # Low, Medium, or High
    "check": lambda events, i: your_detection_logic(events, i),
}
```

### Adding New Endpoints
Edit `app.py`:
```python
@app.route("/api/your-endpoint", methods=["GET"])
@require_auth
def your_endpoint():
    logger.info("Endpoint called")
    return jsonify({"data": "your data"}), 200
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for developer guide.

---

## 📈 System Architecture

```
┌─────────────────┐
│    Dashboard    │
│   (Browser)     │
└────────┬────────┘
         │ HTTP/REST
         ▼
┌─────────────────────────────┐
│   Flask Application         │
│  ├─ Parser                  │
│  ├─ Rule Engine             │
│  ├─ Database                │
│  ├─ Auth & Logging          │
│  └─ Health & Backup         │
└─────────────────────────────┘
         │
         └─→ SQLite Database
         └─→ Log Files
         └─→ Backups
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed architecture documentation.

---

## 🐛 Troubleshooting

### Application won't start
```bash
# Check Python version
python --version  # Should be 3.10+

# Check dependencies
pip list | grep -E "Flask|PyJWT|psutil"

# Check database
python -c "from modules import database as db; db.init_db()"
```

### Authentication issues
```bash
# Check logs
tail -f logs/siem.log

# Verify API key
curl -H "X-API-Key: your-key" http://localhost:5000/api/stats
```

### Database problems
```bash
# Check database health
curl http://localhost:5000/api/health | python -m json.tool

# List backups
curl http://localhost:5000/api/backup/list -H "Authorization: Bearer $TOKEN"
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed troubleshooting guide.

---

## 📄 License

MIT License - See LICENSE file for details

---

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

## 📞 Support

- 📖 Read the [documentation](DEPLOYMENT.md)
- 🔍 Check [API reference](API.md)
- 🏗️ Review [architecture guide](ARCHITECTURE.md)
- 🐛 Check existing issues
- 💬 Create a new issue

---

## 📝 Version History

### v1.0.0 (May 2026)
- ✨ Production-ready features
- 🔐 Authentication & authorization
- 🔄 Automated backups
- 📋 Structured logging
- ⚙️ Configuration management
- 🏥 Health monitoring
- 📚 Comprehensive API
- 🐳 Docker support

---

**PulseSIEM v1.0.0** | Ready for production deployment  
For the latest updates, see [GitHub](https://github.com/yourusername/pulsesiem)

### Detection Evaluation Labels

To compute objective metrics, provide a labels file (defaults to `data/sample_labels.json`):

```bash
SIEM_LABELS_FILE=data/sample_labels.json python app.py
```

---

## Detection Rules Explained

| Rule | Severity | What it detects |
|------|----------|-----------------|
| SSH_FAILED_LOGIN | Low | Any single failed SSH attempt |
| BRUTE_FORCE_DETECTED | **High** | 5+ failures from same IP in 2 minutes |
| ROOT_LOGIN_SUCCESS | **High** | Direct SSH login as root |
| LOGIN_FROM_EXTERNAL_IP | Medium | Login from a public (non-private) IP |
| SUDO_USAGE | Low | Any sudo command executed |
| SENSITIVE_FILE_ACCESS | **High** | Sudo reading /etc/shadow or /etc/passwd |
| INVALID_USER_LOGIN | Medium | Login attempt for non-existent usernames |
| AFTER_HOURS_LOGIN | Medium | Successful login between 10 PM and 5 AM |

---

## API Endpoints (for viva explanation)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Serve the dashboard HTML |
| `/api/ingest` | POST | Parse logs + run rules + store alerts |
| `/api/stats` | GET | Summary counts for dashboard cards |
| `/api/alerts` | GET | List all alerts (with optional filters) |
| `/api/charts/severity` | GET | Severity distribution for pie chart |
| `/api/charts/timeline` | GET | Daily alert counts for line chart |
| `/api/evaluation` | GET | Detection accuracy + performance + resource metrics |
| `/api/monitor` | GET/POST | Background monitor status and control |

### Monitor Control Example

```bash
curl -X POST http://127.0.0.1:5000/api/monitor \
  -H "Content-Type: application/json" \
  -d '{"enabled": true, "interval_seconds": 5}'
```

### Evaluation Metrics Returned

- Detection: `accuracy`, `precision`, `recall`, `f1_score`, `rule_match_accuracy`
- Performance: `ingest_duration_ms`, `events_per_second`, `alerts_per_second`
- Resource consumption: `cpu_percent`, `memory_rss_mb`, `threads`

---

## Objective Coverage Checklist

1. Identify common security events and log sources: **Completed**
    - Parser + rule engine cover SSH auth failures/success, invalid users, sudo, sensitive file access.
    - Multi-source centralized ingestion via `SIEM_LOG_SOURCES`.
2. Centralized low-resource log collection: **Completed**
    - Single Flask service + SQLite database + background incremental tail monitor.
3. Rule-based suspicious activity detection: **Completed**
    - 8 extensible rules in `modules/rule_engine.py`.
4. Dashboard visualization: **Completed**
    - Cards, charts, alert table, log viewer, and evaluation widgets.
5. Real-time alerting: **Completed**
    - Background monitor appends new alerts and frontend auto-refreshes every 5s with high-severity toast notifications.
6. Effectiveness evaluation: **Completed**
    - `/api/evaluation` exposes detection accuracy/performance/resource metrics.

---

## Adding a New Detection Rule

Open `modules/rule_engine.py` and add a new entry to the `RULES` list:

```python
{
    "name":        "MY_NEW_RULE",
    "description": "Explain what this rule detects.",
    "severity":    "Medium",          # Low | Medium | High
    "check": lambda events, i: (
        events[i]["event_type"] == "SSH_LOGIN_SUCCESS" and
        events[i]["user"] == "guest"  # your condition here
    ),
},
```

That's it! Re-ingest logs to see your new rule in action.

---

## Viva Talking Points

- **Architecture**: Modular — parser, rule engine, database, and dashboard are separate modules. Each can be modified independently.
- **Rule Engine**: Pure Python logic — no ML. Rules check individual events AND context (e.g., counting events across a time window for brute-force detection).
- **Deduplication**: The engine uses a `seen` set to avoid logging the same `(rule, log_line)` pair twice.
- **Frontend**: Single-page app using vanilla JavaScript — `fetch()` polls the REST API every 30 seconds for live updates.
- **Security**: User input in the table is escaped with `escapeHtml()` to prevent XSS from malicious log entries.
- **Scalability path**: Replace SQLite with PostgreSQL; replace the log file reader with a socket listener (e.g., syslog over UDP/514).
