"""Local smoke test, including a round-robin client. No external traffic."""
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor
from itertools import permutations
import http.client
import json
from threading import Thread

from service import SAMPLE, create


def request(server, path, batch=None):
    con = http.client.HTTPConnection(*server.server_address, timeout=4)
    try:
        con.request("GET" if batch is None else "POST", path,
                    None if batch is None else json.dumps(batch))
        r = con.getresponse()
        return r.status, r.read().decode()
    finally:
        con.close()


if __name__ == "__main__":
    with ExitStack() as stack:
        nodes = [stack.enter_context(create(node=n)) for n in ("A", "B")]
        for server in nodes:
            Thread(target=server.serve_forever, daemon=True).start()
            stack.callback(server.shutdown)
            print("GET /health", *request(server, "/health"))
            assert request(server, "/")[0] == 200
        for i in range(10):
            status, body = request(nodes[i % 2], "/plan", SAMPLE)
            assert status == 200 and json.loads(body)["plan"]["late_count"] == 1
        for node in nodes:
            print(node.node, request(node, "/metrics")[1].strip())
        print("invalid batch", *request(nodes[0], "/plan", []))
    best = len(SAMPLE)
    count = 0
    for sequence in permutations(SAMPLE):
        t = missed = 0
        for row in sequence:
            t += row["minutes"]
            missed += t > row["due"]
        if missed < best:
            best, count = missed, 0
        if missed == best:
            count += 1
    print("minimum late:", best, "optimal schedules:", count)
