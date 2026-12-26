"""Local-only SQLite mode for the SolarCRM frontend. Python 3.10+, no packages."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from pathlib import Path
from database import Store
import argparse, json, mimetypes, sqlite3

ROOT=Path(__file__).resolve().parent
ALLOWED={"index.html","styles.css","domain.js","app.js"}

def handler(store):
    class Handler(BaseHTTPRequestHandler):
        def json(self,data,status=200):
            raw=json.dumps(data).encode()
            self.send_response(status); self.send_header("Content-Type","application/json; charset=utf-8"); self.send_header("Content-Length",str(len(raw))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(raw)
        def do_GET(self):
            path=urlsplit(self.path).path
            if path=="/api/state": return self.json(store.snapshot())
            filename="index.html" if path=="/" else path.lstrip("/")
            if filename not in ALLOWED: return self.json({"error":"Not found."},404)
            raw=(ROOT/filename).read_bytes(); self.send_response(200)
            self.send_header("Content-Type",mimetypes.guess_type(filename)[0] or "application/octet-stream")
            self.send_header("Content-Length",str(len(raw))); self.send_header("X-Content-Type-Options","nosniff"); self.end_headers(); self.wfile.write(raw)
        def do_POST(self):
            if urlsplit(self.path).path!="/api/state": return self.json({"error":"Not found."},404)
            origin=self.headers.get("Origin"); host=self.headers.get("Host")
            if origin and (urlsplit(origin).netloc!=host or urlsplit(origin).scheme!="http"): return self.json({"error":"Cross-origin writes are not allowed."},403)
            if self.headers.get("Content-Type","").split(";")[0]!="application/json": return self.json({"error":"JSON required."},415)
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=16384: return self.json({"error":"Invalid request size."},413)
                data=json.loads(self.rfile.read(size)); result=store.transact(data["action"],data.get("payload",{}))
                return self.json(result)
            except (ValueError,KeyError,TypeError,sqlite3.IntegrityError) as e: return self.json({"error":str(e)},400)
    return Handler

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--port",type=int,default=8000); parser.add_argument("--db",default="solarcrm.sqlite3"); args=parser.parse_args()
    server=ThreadingHTTPServer(("127.0.0.1",args.port),handler(Store(args.db)))
    print(f"Open http://127.0.0.1:{args.port}/?mode=sqlite"); server.serve_forever()
