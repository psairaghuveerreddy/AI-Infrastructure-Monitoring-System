# Interviewer Guide: AI Infrastructure Monitoring & Anomaly Detection

> **Read this before your interview.** This guide explains the project in plain language so you can answer any question confidently.

---

## One-Sentence Summary

> "I built a real-time system that monitors server CPU/RAM/response time, uses a sliding window to calculate running statistics, and flags anomalies when a reading exceeds the mean by 2 standard deviations — all with FastAPI, MongoDB, and a live Streamlit dashboard."

---

## The Problem (Why This Exists)

Companies run hundreds of servers. When one server's CPU spikes, you want to know **immediately** — not after users complain. This system:
1. **Collects** metrics from servers every few seconds
2. **Computes** running stats (mean, std dev) for each server
3. **Flags** anything unusual automatically
4. **Shows** it all on a live dashboard

---

## Core Concept: Sliding Window Anomaly Detection

### What is a "Sliding Window"?
Think of it like a **moving average** but for anomaly detection:
- Keep only the **last 20 readings** per server
- When a new reading comes in, drop the oldest, add the newest
- Calculate: `mean` and `standard deviation` of those 20

### The Anomaly Rule
```
IF current_cpu > mean + (2 × std_dev) THEN anomaly = TRUE
```
- Under normal distribution, only ~2.5% of readings exceed this
- `2` is configurable (`ANOMALY_SIGMA`)

### Why This Works Well
| Approach | Time per Ingestion | Memory | Good For Streaming? |
|----------|-------------------|--------|---------------------|
| Store all history, recompute | O(n) | Grows forever | ❌ |
| **Sliding window (deque)** | **O(1)** | **Fixed (20 items)** | ✅ |
| Hash map per server | O(1) lookup | Fixed per server | ✅ |

---

## Tech Stack & Why

| Component | Choice | Reason |
|-----------|--------|--------|
| **API** | FastAPI | Async, auto-docs (/docs), Pydantic validation, fast |
| **Database** | MongoDB | Time-series friendly, flexible schema, easy scaling |
| **Window Math** | Python `statistics` + `deque` | Built-in, O(1) append/pop, no external deps |
| **Per-Server State** | Python `dict` (hash map) | O(1) get/set, simple |
| **Dashboard** | Streamlit + Plotly | Pure Python, interactive, deploys in minutes |
| **Container** | Docker + Compose | Reproducible, one-command startup |

---

## Data Flow (Trace a Request)

```
1. Server sends POST /ingest
   {"server_id": "web-01", "cpu_percent": 87.5, "ram_percent": 65}

2. FastAPI validates (Pydantic: 0-100 range)

3. Get/Create sliding window for "web-01" (dict lookup - O(1))

4. Add CPU to window (deque append - O(1))

5. Compute mean, std of window (statistics module)

6. Check: 87.5 > mean + 2*std ? → is_anomaly = True/False

7. Build record with timestamp, window stats, anomaly flag

8. Save to MongoDB (async, non-blocking)

9. Return record to caller (includes anomaly flag)

10. Dashboard polls GET /metrics, GET /anomalies every 5s
```

---

## Key Code Sections to Know

### 1. Sliding Window (`app/main.py`)
```python
server_windows: dict[str, deque] = {}  # Hash map: server_id → deque

def get_window(server_id: str) -> deque:
    if server_id not in server_windows:
        server_windows[server_id] = deque(maxlen=WINDOW_SIZE)  # Auto-evicts old
    return server_windows[server_id]
```

### 2. Anomaly Computation
```python
def compute_anomaly(cpu_percent: float, window: deque) -> tuple[float, float, bool]:
    window.append(cpu_percent)
    mean = statistics.mean(window)
    std = statistics.pstdev(window) if len(window) > 1 else 0.0
    is_anomaly = cpu_percent > mean + ANOMALY_SIGMA * std if len(window) >= 5 else False
    return round(mean, 2), round(std, 2), bool(is_anomaly)
```

### 3. MongoDB Indexes (for fast queries)
```python
await collection.create_index([("timestamp", ASCENDING)])
await collection.create_index([("server_id", ASCENDING), ("timestamp", ASCENDING)])
```

---

## Common Interview Questions & Answers

### Q: "Walk me through the anomaly detection algorithm."
> **A:** "Each server has its own sliding window of the last 20 CPU readings. When a new metric arrives, I add it to the deque (O(1)), compute mean and standard deviation, then flag if the reading exceeds `mean + 2σ`. The window auto-evicts old readings, so memory stays constant per server."

### Q: "Why `deque` instead of a list?"
> **A:** "`deque(maxlen=20)` automatically drops the oldest item when full — no manual index management. Both append and pop are O(1). A list would need `pop(0)` which is O(n)."

### Q: "Why `statistics.pstdev` not `stdev`?"
> **A:** "`pstdev` = population standard deviation (divides by N). `stdev` = sample (divides by N-1). Since our window IS the full population of recent readings, `pstdev` is correct."

### Q: "How does this scale to 10,000 servers?"
> **A:** "Current in-memory windows work for single-instance. For scale: (1) Move windows to Redis with TTL, (2) Shard MongoDB by `server_id`, (3) Add Kafka for ingestion buffering, (4) Run multiple API replicas behind a load balancer. The algorithm stays the same."

### Q: "What if CPU is normally at 90%? Won't you get false positives?"
> **A:** "Great point. The `2σ` threshold assumes roughly normal distribution around a stable mean. In production I'd: (1) Make `ANOMALY_SIGMA` configurable per server type, (2) Add seasonal baselines (time-of-day patterns), (3) Use median/MAD for skewed distributions, (4) Let operators tune per-server."

### Q: "How do you handle MongoDB connection failures?"
> **A:** "The `/health` endpoint pings MongoDB. In production I'd add: retry logic with exponential backoff, circuit breaker, dead-letter queue for failed writes, and alerting on `/health` degradation."

### Q: "Why MongoDB over PostgreSQL/TimescaleDB?"
> **A:** "MongoDB's flexible schema handles varying metric fields easily. Time-series collections (MongoDB 5.0+) auto-optimize for timestamp data. For pure relational needs, TimescaleDB is excellent — I'd choose based on team expertise and existing infra."

### Q: "How do you test the anomaly logic?"
> **A:** "Unit tests with known sequences: (1) steady state → no anomalies, (2) sudden spike → flagged, (3) gradual ramp → not flagged until threshold crossed, (4) window boundary (5th reading) → first possible anomaly. Property-based testing for edge cases."

---

## Demo Script (If They Ask for Live Demo)

1. **Start**: `docker-compose up -d`
2. **Open**: `http://localhost:8000/docs` → Show auto-generated Swagger UI
3. **Send test data**:
   ```bash
   for i in {1..30}; do
     cpu=$((40 + RANDOM % 20))  # Normal: 40-60%
     curl -s -X POST http://localhost:8000/ingest \
       -H "Content-Type: application/json" \
       -d "{\"server_id\":\"demo-srv\",\"cpu_percent\":$cpu,\"ram_percent\":50}"
     sleep 0.5
   done
   # Then spike it:
   curl -s -X POST http://localhost:8000/ingest \
     -H "Content-Type: application/json" \
     -d '{"server_id":"demo-srv","cpu_percent":95,"ram_percent":50}'
   ```
4. **Open Dashboard**: `http://localhost:8501` → Show live charts, anomaly marker

---

## Things to Emphasize (Your Contributions)

> **"I designed and implemented the full stack:"**
- ✅ FastAPI async API with Pydantic validation
- ✅ Sliding window + hash map anomaly detection (O(1) per request)
- ✅ MongoDB schema design with proper indexes
- ✅ Streamlit real-time dashboard with Plotly charts
- ✅ Docker Compose for one-command local dev
- ✅ Configuration via environment variables
- ✅ Health checks, pagination, filtering

---

## If You Don't Know an Answer

> "That's a great question. In my implementation I went with [X] because [reason]. For production I'd consider [alternative] because [tradeoff]. I'd love to hear how you'd approach it."

**Never bluff.** Interviewers respect honesty + reasoning over fake confidence.

---

## Quick Reference Card

| Topic | Key Point |
|-------|-----------|
| **Time Complexity** | O(1) per ingestion (deque + dict) |
| **Space Complexity** | O(servers × window_size) = fixed per server |
| **Anomaly Threshold** | `mean + 2σ` (configurable) |
| **Min Window for Detection** | 5 readings |
| **MongoDB Indexes** | timestamp, (server_id, timestamp) |
| **Dashboard Refresh** | 5-second cache, auto-rerun |
| **Docker Services** | api (8000), dashboard (8501), mongodb (27017) |

---

## Final Tips

1. **Draw the architecture** on a whiteboard if asked — use the diagram in README
2. **Say "sliding window" and "hash map"** — these are the keywords they want to hear
3. **Mention "O(1)"** — shows you think about complexity
4. **Own the tradeoffs** — "I chose X, but Y would work too if..."
5. **Connect to their stack** — "If you use Kafka here, I'd put it between producers and API"

---

**Good luck! You know this project better than anyone.** 🚀