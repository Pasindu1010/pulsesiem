# PulseSIEM – REST API Documentation

## Base URL
```
http://localhost:5000
```

## Authentication

### API Key Authentication
Add header to all protected endpoints:
```
X-API-Key: your-api-key-here
```

### JWT Token Authentication
1. Login to get token:
```bash
POST /api/auth/login
Content-Type: application/json

{"username": "admin"}
```

2. Use token in requests:
```
Authorization: Bearer <TOKEN>
```

---

## Endpoints

### Health & Status

#### Health Check (No Auth Required)
```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "ok"
}
```

**Status Codes:**
- `200`: Healthy
- `503`: Error

---

#### Detailed Health Report (No Auth Required)
```http
GET /api/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2026-05-16T19:54:59.123456",
  "uptime_seconds": 3600,
  "database": {
    "status": "healthy",
    "path": "instance/siem.db",
    "file_exists": true,
    "size_mb": 2.5,
    "tables": 1,
    "alerts_count": 112
  },
  "system": {
    "cpu_percent": 15.2,
    "memory_percent": 45.3,
    "disk_usage_percent": 32.1
  },
  "log_sources": {
    "data/sample_logs.txt": {
      "exists": true,
      "size_mb": 1.2
    }
  }
}
```

---

### Authentication

#### Login
```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "admin",
  "password": "optional"
}
```

**Response:**
```json
{
  "message": "Login successful",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "expires_in": 86400
}
```

**Status Codes:**
- `200`: Success
- `403`: Auth disabled

---

### Configuration

#### Get Configuration
```http
GET /api/config
Authorization: Bearer <TOKEN>
```

**Response:**
```json
{
  "environment": "production",
  "auth_enabled": true,
  "api_key_enabled": true,
  "log_sources": ["data/sample_logs.txt"],
  "database_path": "instance/siem.db",
  "monitor": {
    "enabled": true,
    "interval": 5
  }
}
```

**Status Codes:**
- `200`: Success
- `401`: Unauthorized

---

### Log Ingestion

#### Ingest Logs
```http
POST /api/ingest
Authorization: Bearer <TOKEN>
```

**Response:**
```json
{
  "message": "Ingestion complete",
  "logs_parsed": 500,
  "alerts_found": 12
}
```

**Status Codes:**
- `200`: Success
- `400`: No logs found
- `401`: Unauthorized
- `500`: Error

---

### Statistics

#### Get Alert Statistics
```http
GET /api/stats
Authorization: Bearer <TOKEN>
```

**Response:**
```json
{
  "total_alerts": 112,
  "high_alerts": 5,
  "medium_alerts": 23,
  "low_alerts": 84,
  "logs_processed": 1500,
  "log_sources": ["data/sample_logs.txt"],
  "monitor": {
    "enabled": true,
    "interval_seconds": 5,
    "last_run": "2026-05-16 19:54:59"
  }
}
```

---

### Alerts

#### Get Alerts
```http
GET /api/alerts?severity=High&limit=100
Authorization: Bearer <TOKEN>
```

**Query Parameters:**
- `severity` (optional): `Low`, `Medium`, `High`
- `start_time` (optional): `YYYY-MM-DD HH:MM:SS`
- `end_time` (optional): `YYYY-MM-DD HH:MM:SS`
- `limit` (optional): Default 200

**Response:**
```json
[
  {
    "id": 1,
    "rule_name": "SSH_FAILED_LOGIN",
    "severity": "Low",
    "timestamp": "2026-05-16 19:30:00",
    "source_ip": "192.168.1.100",
    "event_type": "SSH_LOGIN_FAILED",
    "raw_log": "May 16 19:30:00 server sshd[1234]: Invalid user admin from 192.168.1.100"
  }
]
```

---

### Charts & Metrics

#### Alert Severity Distribution
```http
GET /api/charts/severity
Authorization: Bearer <TOKEN>
```

**Response:**
```json
{
  "High": 5,
  "Medium": 23,
  "Low": 84
}
```

---

#### Timeline (Alerts Over Time)
```http
GET /api/charts/timeline
Authorization: Bearer <TOKEN>
```

**Response:**
```json
[
  {
    "date": "2026-05-16",
    "count": 22
  },
  {
    "date": "2026-05-15",
    "count": 18
  }
]
```

---

#### Evaluation Metrics
```http
GET /api/evaluation
Authorization: Bearer <TOKEN>
```

**Response:**
```json
{
  "performance": {
    "duration_seconds": 2.5,
    "logs_per_second": 200,
    "alerts_per_second": 4.8
  },
  "resource": {
    "cpu_percent": 12.3,
    "memory_mb": 128.5,
    "memory_percent": 15.2
  },
  "detection": {
    "available": true,
    "accuracy": 0.92,
    "precision": 0.85,
    "recall": 0.88
  }
}
```

---

### Monitoring

#### Get Monitor Status
```http
GET /api/monitor
Authorization: Bearer <TOKEN>
```

**Response:**
```json
{
  "enabled": true,
  "interval_seconds": 5,
  "last_run": "2026-05-16 19:54:59",
  "sources": ["data/sample_logs.txt"]
}
```

---

#### Update Monitor Configuration
```http
POST /api/monitor
Authorization: Bearer <TOKEN>
Content-Type: application/json

{
  "enabled": true,
  "interval_seconds": 10
}
```

**Response:**
```json
{
  "enabled": true,
  "interval_seconds": 10,
  "last_run": "2026-05-16 19:54:59",
  "sources": ["data/sample_logs.txt"]
}
```

---

### Backup & Recovery

#### Create Backup
```http
POST /api/backup/create
Authorization: Bearer <TOKEN>
```

**Response:**
```json
{
  "message": "Backup created successfully",
  "path": "backups/siem_20260516_195459.db"
}
```

**Status Codes:**
- `201`: Created
- `401`: Unauthorized
- `500`: Error

---

#### List Backups
```http
GET /api/backup/list
Authorization: Bearer <TOKEN>
```

**Response:**
```json
{
  "count": 5,
  "backups": [
    {
      "name": "siem_20260516_195459.db",
      "size_mb": 2.5,
      "created": "2026-05-16T19:54:59.123456"
    }
  ]
}
```

---

#### Cleanup Old Backups
```http
POST /api/backup/cleanup
Authorization: Bearer <TOKEN>
Content-Type: application/json

{
  "keep_days": 30,
  "keep_count": 10
}
```

**Response:**
```json
{
  "message": "Cleanup complete",
  "deleted_count": 3
}
```

---

### Diagnostics

#### Get Diagnostics Report
```http
GET /api/diagnostics
Authorization: Bearer <TOKEN>
```

**Response:** (Plain text)
```
======================================================================
SIEM DIAGNOSTIC REPORT
======================================================================
Generated: 2026-05-16T19:54:59.123456
Uptime: 3600s

CONFIGURATION
----------------------------------------------------------------------
Environment: production
Database: instance/siem.db
Log File: logs/siem.log
Authentication: Enabled

HEALTH STATUS
----------------------------------------------------------------------
Overall: HEALTHY
Database: HEALTHY - 112 alerts
Log Files: HEALTHY
System: HEALTHY - CPU: 15.2%, MEM: 45.3%
```

---

## Error Responses

### 400 Bad Request
```json
{
  "error": "Validation error: Invalid severity level",
  "type": "ValidationError"
}
```

### 401 Unauthorized
```json
{
  "error": "Missing authentication token",
  "type": "AuthError"
}
```

### 404 Not Found
```json
{
  "error": "Endpoint not found",
  "type": "NotFound"
}
```

### 500 Internal Server Error
```json
{
  "error": "Internal server error",
  "type": "InternalServerError"
}
```

### 503 Service Unavailable
```json
{
  "status": "error",
  "timestamp": "2026-05-16T19:54:59.123456",
  "error": "Database connection failed"
}
```

---

## Rate Limiting

Currently not implemented. Recommended for production:
- 100 requests per minute per API key
- 10 requests per minute per IP (unauthenticated)

---

## Versioning

API Version: `1.0.0`

Future versions will be available at `/api/v2/...`

---

## Examples

### Using curl

#### Get Token
```bash
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin"}' | jq -r '.token')
```

#### Get Stats
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/stats | jq .
```

#### Create Backup
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  http://localhost:5000/api/backup/create | jq .
```

### Using Python

```python
import requests

BASE_URL = "http://localhost:5000"
API_KEY = "your-api-key-here"

headers = {"X-API-Key": API_KEY}

# Get stats
response = requests.get(f"{BASE_URL}/api/stats", headers=headers)
print(response.json())

# Get alerts
response = requests.get(
    f"{BASE_URL}/api/alerts",
    params={"severity": "High", "limit": 50},
    headers=headers
)
print(response.json())

# Create backup
response = requests.post(f"{BASE_URL}/api/backup/create", headers=headers)
print(response.json())
```

### Using JavaScript/Node.js

```javascript
const API_KEY = "your-api-key-here";
const BASE_URL = "http://localhost:5000";

async function getStats() {
  const response = await fetch(`${BASE_URL}/api/stats`, {
    headers: {
      "X-API-Key": API_KEY
    }
  });
  return response.json();
}

async function getAlerts(severity = null) {
  const params = new URLSearchParams();
  if (severity) params.append("severity", severity);
  
  const response = await fetch(
    `${BASE_URL}/api/alerts?${params}`,
    {
      headers: {
        "X-API-Key": API_KEY
      }
    }
  );
  return response.json();
}
```

---

**API Version**: 1.0.0  
**Last Updated**: May 2026
