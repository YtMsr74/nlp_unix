import redis
import os
import json
import signal
from http.server import BaseHTTPRequestHandler, HTTPServer

shutdown_start = False
folder = "/test"
r = redis.Redis(host=os.environ.get("REDIS_HOST", "redis"), decode_responses=True)

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/job":
            return self._send(404, {"error": "not found"})

        files = sorted(os.listdir(folder))
        if not files:
            return self._send(400, {"error": "folder is empty"})

        job_id = str(r.incr("job_counter"))
        r.delete(f"partial:{job_id}", f"done:{job_id}", f"total:{job_id}", f"result:{job_id}")
        r.set(f"total:{job_id}", len(files))
        r.set(f"done:{job_id}", 0)

        pipe = r.pipeline()
        for name in files:
            task = {"job_id": job_id, "file": os.path.join(folder, name)}
            pipe.lpush("tasks", json.dumps(task))
        pipe.execute()

        self._send(200, {"job_id": job_id, "files": len(files)})

    def do_GET(self):
        if not self.path.startswith("/job/"):
            return self._send(404, {"error": "not found"})

        job_id = self.path.split("/")[-1]
        total = r.get(f"total:{job_id}")
        if total is None:
            return self._send(404, {"error": "no such job"})
        total = int(total)
        done = int(r.get(f"done:{job_id}"))
        if done < total:
            return self._send(200, {"state": "running", "done": done, "total": total})

        counts = r.hgetall(f"partial:{job_id}")
        top = sorted(((w, int(c)) for w, c in counts.items()), key=lambda x: -x[1])[:10]
        self._send(200, {"state": "done", "top": [{"word": w, "count": c} for w, c in top]})

def signal_handler(num, _):
    global shutdown_start
    print(f"manager received signal {num}")
    print("shutting down")
    shutdown_start = True

def main():
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    server = HTTPServer(("0.0.0.0", 3000), Handler)
    server.timeout = 1
    print("manager started")
    while not shutdown_start:
        server.handle_request()
    server.server_close()
    print("manager stopted")

if __name__ == "__main__":
    main()
