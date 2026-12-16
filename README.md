# AI Infrastructure Monitoring & Anomaly Detection System

Real-time monitoring of server metrics (CPU, RAM, response time) with **sliding window anomaly detection** using FastAPI, MongoDB, and Streamlit.

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Metrics    │────▶│   FastAPI   │────▶│  MongoDB    │
│  Producers  │     │  (Ingest)   │     │  (Storage)  │
└─────────────┘     └─────────────┘     └─────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │ Sliding     │
                    │ Window      │
                    │ + Anomaly   │
                    │ Detection   │
                    └─────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  Streamlit  │
                    │  Dashboard  │
                    └─────────────┘
```

## Quick Start

### Option 1: Docker Compose (Recommended)
```bash
# Clone and enter project
git clone <your-repo>
cd ai_infra_monitoring

# Start all services
docker-compose up -d

# API: http://localhost:8000/docs
# Dashboard: http://localhost:8501
```

### Option 2: Local Development
```bash
# Prerequisites: Python 3.11+, MongoDB running locally

# Backend
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000

# Dashboard (separate terminal)
pip install -r requirements-dashboard.txt
streamlit run dashboard.py
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health & info |
| GET | `/health` | Detailed health check |
| POST | `/ingest` | Submit server metric |
| GET | `/metrics` | Recent metrics (filterable) |
| GET | `/anomalies` | Detected anomalies |
| GET | `/servers` | List monitored servers |

### Example: Send Metrics
```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"server_id":"web-01","cpu_percent":87.5,"ram_percent":65.2,"response_time_ms":145}'
```

### Example Response
```json
{
  "server_id": "web-01",
  "cpu_percent": 87.5,
  "ram_percent": 65.2,
  "response_time_ms": 145.0,
  "timestamp": "2026-12-11T06:30:00.123Z",
  "window_mean": 42.3,
  "window_std": 15.8,
  "is_anomaly": true
}
```

## Anomaly Detection Logic

- **Sliding Window**: Maintains last 20 CPU readings per server (`collections.deque` with `maxlen=20`)
- **Hash Map Aggregation**: O(1) lookup of latest metrics per server (`dict[server_id] = latest_metric`)
- **Detection Rule**: Reading > `mean + 2σ` (configurable via `ANOMALY_SIGMA`)
- **Minimum Window**: Requires 5 readings before flagging anomalies

This approach is **O(1) per ingestion** and memory-efficient for streaming data.

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `MONGO_URI` | `mongodb://localhost:27017` | MongoDB connection string |
| `DB_NAME` | `ai_infra_monitoring` | Database name |
| `WINDOW_SIZE` | `20` | Sliding window size |
| `ANOMALY_SIGMA` | `2.0` | Anomaly threshold multiplier |

## Project Structure

```
ai_infra_monitoring/
├── app/
│   └── main.py              # FastAPI application
├── dashboard.py             # Streamlit dashboard
├── Dockerfile               # API container
├── Dockerfile.dashboard     # Dashboard container
├── docker-compose.yml       # Multi-service orchestration
├── requirements.txt         # API dependencies
├── requirements-dashboard.txt # Dashboard dependencies
├── .env.example             # Environment template
└── README.md                # This file
```


## Deployment Notes

- **Production**: Use `gunicorn -k uvicorn.workers.UvicornWorker` with multiple workers
- **MongoDB**: Enable authentication, use replica sets, configure TTL indexes for metric retention
- **Monitoring**: Add Prometheus metrics endpoint, structured logging, health checks
- **Security**: HTTPS, API keys/JWT auth, rate limiting on `/ingest`

## License

MIT — Use freely for learning and interviews.
