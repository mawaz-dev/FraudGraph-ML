"""Serve a read-only synthetic casebook dashboard on loopback."""
import argparse
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from fraudgraph.casebook import build_casebook
from fraudgraph.data import generate

STATIC=Path(__file__).with_name("static")
ROUTES={"/":("index.html","text/html; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8"),"/app.js":("app.js","text/javascript; charset=utf-8")}
def make_server(port=8000,seed=42):
    payload=json.dumps(build_casebook(generate(1200,80,seed)),allow_nan=False).encode()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path=urlsplit(self.path).path
            if path=="/api/cases":
                body,kind=payload,"application/json; charset=utf-8"
            elif path in ROUTES:
                name,kind=ROUTES[path]
                body=(STATIC/name).read_bytes()
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
        def log_message(self,format,*args):
            pass
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8000)
    p.add_argument("--seed",type=int,default=42)
    args=p.parse_args()
    with make_server(args.port,args.seed) as server:
        print(f"FraudGraph-ML at http://127.0.0.1:{server.server_port}",flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=="__main__": main()
