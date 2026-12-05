import redis
import os
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

r = redis.Redis(host=os.environ.get("REDIS_HOST", "redis"), decode_responses=True)
folder = "/test"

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

        for name in files:
            task = {"job_id": job_id, "file": os.path.join(folder, name)}
            r.lpush("tasks", json.dumps(task))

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

if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 3000), Handler).serve_forever()