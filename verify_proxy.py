"""Check both replicas through Nginx with ten sequential requests."""
from collections import Counter
import http.client
import json
from pathlib import Path
import time

conn = http.client.HTTPConnection("127.0.0.1", 8088, timeout=5)
for attempt in range(20):
    try:
        conn.connect()
        break
    except OSError:
        if attempt == 19:
            raise
        time.sleep(0.5)
try:
    counts = Counter()
    for _ in range(10):
        conn.request("GET", "/health")
        response = conn.getresponse()
        assert response.status == 200
        counts[json.loads(response.read())["node"]] += 1
    print("GET /health x 10:", dict(counts))
    assert counts == {"A": 5, "B": 5}
    body = Path(__file__).with_name("sample.json").read_bytes()
    conn.request("POST", "/plan", body, {"Content-Type": "application/json"})
    response = conn.getresponse()
    assert response.status == 200
    result = json.loads(response.read())
    print("POST /plan:", response.status, "late:", result["plan"]["late_count"])
    assert result["plan"]["late_count"] == 1
finally:
    conn.close()
