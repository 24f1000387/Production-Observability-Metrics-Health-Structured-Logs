import time
import uuid
from datetime import datetime, timezone
from collections import deque
from fastapi import FastAPI, Request, Response
from fastapi.responses import PlainTextResponse
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = FastAPI()

# Server start hone ka time (health check ke liye)
START_TIME = time.time()

# Prometheus Counter (Naam exactly yahi hona chahiye grader ke liye)
REQUEST_COUNT = Counter("http_requests_total", "Total HTTP Requests")

# Logs store karne ke liye deque (2000 logs ke baad purane delete ho jayenge)
log_storage = deque(maxlen=2000)

# BULLETPROOF MIDDLEWARE: Yeh CORS, Logging, aur Metrics teeno handle karega
@app.middleware("http")
async def observability_and_cors_middleware(request: Request, call_next):
    # 1. CORS Preflight Bypass
    if request.method == "OPTIONS":
        response = Response(status_code=200)
    else:
        # 2. Counter Increment (Har request par)
        REQUEST_COUNT.inc()
        
        # 3. Log Entry Create karna
        log_entry = {
            "level": "INFO",
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "path": request.url.path,
            "request_id": str(uuid.uuid4())
        }
        log_storage.append(log_entry)
        
        # 4. Request ko aage process karna
        response = await call_next(request)
        
    # 5. Har response mein CORS Headers force inject karna
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    return response

@app.get("/work")
async def do_work(n: int = 0):
    return {
        "email": "your-registered-email@example.com", # <-- DHYAN SE UPDATE KARIYE!
        "done": n
    }

@app.get("/metrics")
async def get_metrics():
    # generate_latest() metrics ko Prometheus text format mein return karta hai
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/healthz")
async def health_check():
    uptime = time.time() - START_TIME
    return {"status": "ok", "uptime_s": uptime}

@app.get("/logs/tail")
async def tail_logs(limit: int = 10):
    logs_list = list(log_storage)
    # Aakhiri 'limit' number of logs return karega
    return logs_list[-limit:] if limit > 0 else []
