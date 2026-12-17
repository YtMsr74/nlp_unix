import redis
import socket
import re
import os
import json
import time
import signal

shutdown_start = False
r = redis.Redis(host=os.environ.get("REDIS_host", "redis"), decode_responses=True, socket_timeout=30)
host = socket.gethostname()
word = re.compile(r"[a-za-яё]+")

def main():
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    print(f"[{host}] worker started")

    while not shutdown_start:
        item = r.brpop("tasks", timeout=5)
        if item is None:
            continue
        _, raw = item
        task = json.loads(raw)
        job_id, path = task["job_id"], task["file"]

        t = time.time()
        counts = count(path)
        for w, c in counts.items():
            r.hincrby(f"partial:{job_id}", w, c)
        r.incr(f"done:{job_id}")

        print(f"[{host}] job={job_id} file={os.path.basename(path)} "
              f"words={sum(counts.values())} time={time.time()-t:.2f}s")
    print(f"{host} worker stopped")

def count(path):
    counts = {}
    with open(path, encoding="utf-8", errors="ignore") as f:
        for w in word.findall(f.read()):
            w = w.lower()
            counts[w] = counts.get(w, 0) + 1
    return counts

def signal_handler(num, _):
    global shutdown_start
    print(f"{host} received signal {num}")
    print("shutting down")
    shutdown_start = True

if __name__ == "__main__":
    main()
