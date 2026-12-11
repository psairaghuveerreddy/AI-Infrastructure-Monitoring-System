"""
AI Infrastructure Monitoring & Anomaly Detection System
FastAPI Backend with Sliding Window & Hash Map Anomaly Detection

Run: uvicorn app.main:app --reload --port 8000
Docs: http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from collections import deque
from typing import Optional
import statistics
import os

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING


# Configuration
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "ai_infra_monitoring")
COLLECTION_NAME = "metrics"
WINDOW_SIZE = int(os.getenv("WINDOW_SIZE", "20"))
ANOMALY_SIGMA = float(os.getenv("ANOMALY_SIGMA", "2.0"))


# Sliding window per server (in-memory for streaming efficiency)
# In production, consider Redis for distributed deployments
server_windows: dict[str, deque] = {}


# Pydantic Models
class MetricIn(BaseModel):
    server_id: str = Field(..., min_length=1, max_length=50)
    cpu_percent: float = Field(..., ge=0, le=100)
    ram_percent: float = Field(..., ge=0, le=100)
    response_time_ms: float = Field(default=0, ge=0)


class MetricOut(MetricIn):
    timestamp: str
    window_mean: float
    window_std: float
    is_anomaly: bool


class AnomalyResponse(BaseModel):
    anomalies: list[MetricOut]


class MetricsResponse(BaseModel):
    count: int
    metrics: list[MetricOut]


# MongoDB Connection Lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    app.state.mongo_client = AsyncIOMotorClient(MONGO_URI)
    app.state.db = app.state.mongo_client[DB_NAME]
    app.state.collection = app.state.db[COLLECTION_NAME]
    # Create index for time-series queries
    await app.state.collection.create_index([("timestamp", ASCENDING)])
    await app.state.collection.create_index([("server_id", ASCENDING), ("timestamp", ASCENDING)])
    yield
    # Shutdown
    app.state.mongo_client.close()


app = FastAPI(
    title="AI Infrastructure Monitoring & Anomaly Detection",
    version="1.0.0",
    lifespan=lifespan,
)


def get_window(server_id: str) -> deque:
    """Get or create sliding window for a server."""
    if server_id not in server_windows:
        server_windows[server_id] = deque(maxlen=WINDOW_SIZE)
    return server_windows[server_id]


def compute_anomaly(cpu_percent: float, window: deque) -> tuple[float, float, bool]:
    """Compute sliding window stats and anomaly flag."""
    window.append(cpu_percent)
    mean = statistics.mean(window)
    std = statistics.pstdev(window) if len(window) > 1 else 0.0
    is_anomaly = cpu_percent > mean + ANOMALY_SIGMA * std if len(window) >= 5 else False
    return round(mean, 2), round(std, 2), bool(is_anomaly)


@app.get("/")
async def root():
    return {
        "status": "running",
        "project": "AI Infrastructure Monitoring & Anomaly Detection",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.post("/ingest", response_model=MetricOut)
async def ingest_metric(metric: MetricIn):
    """Ingest a server metric, compute sliding window stats, and detect anomalies."""
    window = get_window(metric.server_id)
    mean, std, is_anomaly = compute_anomaly(metric.cpu_percent, window)

    record = MetricOut(
        **metric.model_dump(),
        timestamp=datetime.now(timezone.utc).isoformat(),
        window_mean=mean,
        window_std=std,
        is_anomaly=is_anomaly,
    )

    # Persist to MongoDB
    await app.state.collection.insert_one(record.model_dump())
    return record


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics(
    server_id: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
):
    """Get recent metrics with optional server filter."""
    query = {}
    if server_id:
        query["server_id"] = server_id

    cursor = app.state.collection.find(query).sort("timestamp", -1).skip(skip).limit(limit)
    metrics = [MetricOut(**doc) async for doc in cursor]
    return MetricsResponse(count=len(metrics), metrics=metrics)


@app.get("/anomalies", response_model=AnomalyResponse)
async def get_anomalies(
    server_id: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=500),
):
    """Get detected anomalies with optional server filter."""
    query = {"is_anomaly": True}
    if server_id:
        query["server_id"] = server_id

    cursor = app.state.collection.find(query).sort("timestamp", -1).limit(limit)
    anomalies = [MetricOut(**doc) async for doc in cursor]
    return AnomalyResponse(anomalies=anomalies)


@app.get("/servers")
async def get_servers():
    """Get list of monitored servers with latest metric."""
    pipeline = [
        {"$sort": {"timestamp": -1}},
        {"$group": {"_id": "$server_id", "latest": {"$first": "$$ROOT"}}},
        {"$project": {"server_id": "$_id", "_id": 0, "latest": 1}},
    ]
    cursor = app.state.collection.aggregate(pipeline)
    servers = []
    async for doc in cursor:
        if doc.get("latest"):
            servers.append({
                "server_id": doc["server_id"],
                "latest_metric": MetricOut(**doc["latest"]),
            })
    return {"servers": servers}


@app.get("/health")
async def health_check():
    """Health check endpoint for load balancers."""
    try:
        await app.state.mongo_client.admin.command("ping")
        mongo_status = "connected"
    except Exception:
        mongo_status = "disconnected"
    return {
        "status": "healthy" if mongo_status == "connected" else "degraded",
        "mongodb": mongo_status,
        "tracked_servers": len(server_windows),
    }