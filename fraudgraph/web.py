"""Serve read-only synthetic research artifacts on loopback."""
import argparse
import json
import re
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl
from fraudgraph.casebook import build_casebook
from fraudgraph.communities import community_report
from fraudgraph.data import generate
from fraudgraph.storage import digest, load_stream

STATIC=Path(__file__).with_name("static")
ROUTES={"/":("index.html","text/html; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8"),"/app.js":("app.js","text/javascript; charset=utf-8")}
JSON="application/json; charset=utf-8"

def encode(value):
    return json.dumps(value,allow_nan=False,separators=(",",":")).encode()

def community_parameters(query,last):
    params={}
    for key,value in parse_qsl(query,keep_blank_values=True,strict_parsing=True,
                               errors="strict",max_num_fields=2):
        if key not in ("cutoff","window") or key in params or not re.fullmatch(r"0|[1-9][0-9]{0,10}",value):
            raise ValueError("invalid community parameters")
        params[key]=int(value)
    cutoff=params.get("cutoff",last)
    window=params.get("window",1440)
    if not 0<=cutoff<=last or not 1<=window<=10080: raise ValueError("parameter outside research range")
    return cutoff,window

def make_server(port=8000,seed=42,database=None):
    rows=tuple(load_stream(database) if database is not None else generate(1200,80,seed))
    if not 10<=len(rows)<=10000: raise ValueError("dashboard requires 10..10000 synthetic rows")
    payload=encode(build_casebook(rows))
    source=encode({"synthetic_only":True,"source":"archive" if database is not None else "generated",
                   "rows":len(rows),"sha256":digest(rows),"last_minute":rows[-1].minute})
    class Handler(BaseHTTPRequestHandler):
        def reply(self,status,body,kind=JSON):
            self.send_response(status)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            port=self.server.server_port
            if self.headers.get("Host") not in (f"127.0.0.1:{port}",f"localhost:{port}"):
                self.reply(403,encode({"error":"Loopback Host required"}))
                return
            try:
                if len(self.path)>300 or not self.path.startswith("/") or self.path.startswith("//"):
                    raise ValueError("invalid target")
                parsed=urlsplit(self.path)
                if parsed.netloc or parsed.scheme or parsed.fragment: raise ValueError("invalid target")
                path,query=parsed.path,parsed.query
                if query and path!="/api/communities": raise ValueError("query not supported")
                if path=="/api/cases": body,kind=payload,JSON
                elif path=="/api/source": body,kind=source,JSON
                elif path=="/api/communities":
                    cutoff,window=community_parameters(query,rows[-1].minute)
                    body,kind=encode(community_report(rows,cutoff,window)),JSON
                elif path in ROUTES:
                    name,kind=ROUTES[path]
                    body=(STATIC/name).read_bytes()
                else:
                    self.reply(404,encode({"error":"Not found"})); return
                self.reply(200,body,kind)
            except (ValueError,UnicodeError):
                self.reply(400,encode({"error":"Invalid request"}))
        def do_POST(self):
            self.reply(405,encode({"error":"Read-only endpoint"}))
        do_PUT=do_DELETE=do_PATCH=do_POST
        def log_message(self,format,*args):
            pass
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8000)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--database",help="Verified fictional SQLite archive")
    args=p.parse_args()
    with make_server(args.port,args.seed,args.database) as server:
        print(f"FraudGraph-ML at http://127.0.0.1:{server.server_port}",flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=="__main__": main()
