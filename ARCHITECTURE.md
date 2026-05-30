# PulseSIEM – Architecture & Development Guide

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Web Browser                              │
│                  (Dashboard Frontend HTML/JS)                   │
└────────────────────────────────┬────────────────────────────────┘
                                 │
                                 │ HTTP/REST API
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Flask Application (app.py)                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ Request Routing & Error Handling                           │ │
│  │ - Authentication & Authorization                           │ │
│  │ - Input Validation                                         │ │
│  │ - CORS & Security Headers                                  │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                 │
                ┌────────────────┼────────────────┐
                ▼                ▼                ▼
         ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
         │   Parser     │  │ Rule Engine  │  │ Database     │
         │  (parser.py) │  │(rule_eng.py) │  │(database.py) │
         │              │  │              │  │              │
         │ • Regex      │  │ • Detection  │  │ • SQLite     │
         │   matching   │  │   rules      │  │ • Alerts     │
         │ • Log format │  │ • Alerting   │  │ • Stats      │
         │   parsing    │  │              │  │              │
         └──────────────┘  └──────────────┘  └──────────────┘
                │                │                  │
                └────────────────┼──────────────────┘
                                 │
                    ┌────────────┴────────────┐
                    │   Support Modules       │
                    ├────────────────────────┤
                    │ • logger.py            │
                    │ • config.py            │
                    │ • auth.py              │
                    │ • backup.py            │
                    │ • health.py            │
                    │ • error_handler.py     │
                    │ • evaluator.py         │
                    └────────────────────────┘
```

---

## Module Structure

### Core Modules

#### `app.py`
Main Flask application entry point.
- Initializes Flask app
- Registers routes
- Manages startup/shutdown
- Runs background monitor thread

#### `parser.py` (modules/)
Parses raw log files into structured events.
- Regex-based log parsing
- Syslog format detection
- Event extraction
- Line-by-line parsing for monitoring

#### `rule_engine.py` (modules/)
Detects threats using predefined rules.
- Rule definitions (JSON-serializable)
- Event evaluation
- Alert generation
- Severity assessment

#### `database.py` (modules/)
Database operations and persistence.
- SQLite initialization
- Alert insertion/retrieval
- Filtering and statistics
- Time-series data

#### `evaluator.py` (modules/)
Performance and accuracy metrics.
- Detection metrics (precision, recall)
- Performance benchmarking
- Resource monitoring

### Support Modules

#### `logger.py`
Structured logging with file rotation.
- Centralized logger configuration
- File and console handlers
- Log level management
- Rotating file backup

#### `config.py`
Centralized configuration management.
- Environment variable loading
- Config file support (JSON/YAML)
- Validation
- Secrets management

#### `auth.py`
Authentication and authorization.
- JWT token generation/validation
- API key verification
- Route decorators
- User extraction

#### `error_handler.py`
Custom exception handling.
- SIEM-specific exceptions
- Error response formatting
- Logging and tracking
- Flask error registration

#### `backup.py`
Database backup and recovery.
- Backup creation
- Restoration
- Cleanup policies
- CSV export
- Integrity verification

#### `health.py`
System health monitoring.
- Database health checks
- File system checks
- Resource monitoring (CPU, memory, disk)
- Diagnostic reports

---

## Data Flow

### Log Ingestion Pipeline
```
Raw Log File
    │
    ▼
[parse_log_file] → Parsed Events (list[dict])
    │
    ▼
[evaluate_events] → Alerts (list[dict])
    │
    ▼
[insert_alerts] → SQLite Database
    │
    ▼
[Frontend Dashboard] → User Visualization
```

### Request Handling
```
HTTP Request
    │
    ▼
[Flask Route] → Route Handler
    │
    ├─→ [Authentication Check]
    │   ├─ Success: Continue
    │   └─ Failure: Return 401
    │
    ├─→ [Input Validation]
    │   ├─ Valid: Process
    │   └─ Invalid: Return 400
    │
    ├─→ [Business Logic]
    │   ├─ Parser/Rule Engine/DB
    │   └─ Compute Results
    │
    ├─→ [Error Handling]
    │   ├─ Success: Return 200 + JSON
    │   └─ Error: Return 4xx/5xx + Error JSON
    │
    ▼
JSON Response → Browser/Client
```

---

## Configuration Hierarchy

Configuration is loaded in order of precedence (highest to lowest):

1. **Command-line arguments** (not yet implemented)
2. **`.env` file** (runtime environment variables)
3. **`config.json` file** (JSON configuration)
4. **`modules/config.py` defaults** (hardcoded defaults)
5. **Environment variables** (system-level)

Example:
```python
# This loads config in the proper order
Config.load_from_file("config.json")
errors = Config.validate()
```

---

## Extension Points

### Adding New Rules

Edit `modules/rule_engine.py`:
```python
RULES = [
    # ... existing rules ...
    
    {
        "name": "CUSTOM_RULE",
        "description": "Your rule description",
        "severity": "High",
        "check": lambda events, i: _custom_check(events, i),
    },
]

def _custom_check(events, index):
    """Your custom detection logic"""
    return events[index]["field"] == "value"
```

### Adding New Endpoints

Add to `app.py`:
```python
@app.route("/api/custom", methods=["GET"])
@require_auth
def custom_endpoint():
    """Custom endpoint description"""
    logger.info("Custom endpoint called")
    
    try:
        data = _get_custom_data()
        return jsonify(data), 200
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        return jsonify({"error": str(e)}), 500
```

### Adding New Modules

1. Create `modules/mymodule.py`
2. Import logger and config
3. Use structured logging
4. Handle errors gracefully
5. Add error handler if needed
6. Document with docstrings

---

## Testing Strategy

### Unit Tests (Recommended)
```python
import unittest
from modules.parser import parse_log_file

class TestParser(unittest.TestCase):
    def test_parse_syslog(self):
        logs = parse_log_file("test_data.txt")
        self.assertEqual(len(logs), 100)
        self.assertEqual(logs[0]["event_type"], "SSH_LOGIN_FAILED")
```

### Integration Tests
```python
def test_full_pipeline():
    # Parse
    events = parse_log_file("test_logs.txt")
    # Evaluate
    alerts = evaluate_events(events)
    # Store
    db.clear_alerts()
    db.insert_alerts(alerts)
    # Verify
    stats = db.get_stats()
    assert stats["total_alerts"] == len(alerts)
```

### Manual Testing
```bash
# Start app
python app.py

# Test endpoints
curl http://localhost:5000/health
curl -H "X-API-Key: test" http://localhost:5000/api/stats

# Check logs
tail -f logs/siem.log
```

---

## Performance Considerations

### Memory
- Current: Loads entire log file into memory
- Optimization: Implement streaming parser for large files
- Limit: Set `MAX_BATCH_PROCESS_LINES` appropriately

### CPU
- Log parsing is regex-heavy
- Optimization: Pre-compile regex patterns
- Multi-threading for large log sets

### Storage
- SQLite has limits (~1TB practical)
- Optimization: Archive old alerts to CSV
- Add log rotation policy

### Network
- No rate limiting currently implemented
- Optimization: Add rate limiter middleware
- Compression: Enable gzip responses

---

## Security Considerations

### Authentication
- ✓ JWT tokens with expiration
- ✓ API key support
- ✓ Decorators for route protection
- TODO: Database of users

### Authorization
- ✓ Role-based access control (framework ready)
- TODO: Implement role definitions
- TODO: Permission checking

### Data Protection
- ✓ Configuration secrets in environment
- ✓ Database backups
- TODO: Encryption at rest
- TODO: Encryption in transit (HTTPS)

### Input Validation
- ✓ Error handlers for bad input
- TODO: Comprehensive input sanitization
- TODO: Rate limiting

---

## Database Schema

### Alerts Table
```sql
CREATE TABLE alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_name TEXT NOT NULL,
    description TEXT,
    severity TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    source_ip TEXT,
    event_type TEXT,
    raw_log TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## Logging Strategy

### Log Levels
- **DEBUG**: Detailed diagnostic information (monitor loop cycles)
- **INFO**: General informational messages (startup, ingestion complete)
- **WARNING**: Warning messages (large files, missing config)
- **ERROR**: Error conditions (database failures)
- **CRITICAL**: Critical failures (startup errors)

### Log File
- Location: `logs/siem.log` (configurable)
- Rotation: 10MB max, 5 backups kept
- Format: `[TIMESTAMP] [LEVEL] [MODULE:FUNCTION:LINE] - MESSAGE`

---

## Development Workflow

1. **Setup Environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   pip install -r requirements.txt
   ```

2. **Create Feature Branch**
   ```bash
   git checkout -b feature/my-feature
   ```

3. **Develop & Test**
   ```bash
   # Make changes
   # Run tests
   python -m pytest tests/
   # Check logs
   python app.py
   ```

4. **Commit & Push**
   ```bash
   git add .
   git commit -m "feat: add feature description"
   git push origin feature/my-feature
   ```

5. **Code Review & Merge**
   - Create pull request
   - Request review
   - Merge after approval

---

## Future Architecture Improvements

- [ ] PostgreSQL support for scalability
- [ ] Redis caching layer
- [ ] Message queue (Celery) for async tasks
- [ ] Microservices decomposition
- [ ] WebSocket for real-time updates
- [ ] Machine learning for anomaly detection
- [ ] Multiple authentication providers (OAuth, LDAP)
- [ ] Full-text search on logs
- [ ] Alert aggregation and correlation

---

## References

- Flask Documentation: https://flask.palletsprojects.com/
- SQLite Documentation: https://www.sqlite.org/docs.html
- JWT Documentation: https://jwt.io/
- Python Logging: https://docs.python.org/3/library/logging.html
- OWASP: https://owasp.org/

---

**Architecture Version**: 1.0  
**Last Updated**: May 2026
