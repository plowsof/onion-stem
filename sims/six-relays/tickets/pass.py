"""Test only: passes monerod's RPC on (:38091 -> :38081) and calls the regtest chain "testnet", which P2Pool needs.
Merge mining does not go through here: P2Pool talks to monerod directly for that."""
import json, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class Pass(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def go(self, body):
        q = urllib.request.Request("http://127.0.0.1:38081" + self.path, body, {"Content-Type": "application/json"})
        d = urllib.request.urlopen(q, timeout=120).read()
        if (body and b'"get_info"' in body) or "get_info" in self.path:
            j = json.loads(d); r = j.get("result", j)
            r.update(mainnet=False, testnet=True, stagenet=False, nettype="testnet"); d = json.dumps(j).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
    def do_POST(self): self.go(self.rfile.read(int(self.headers.get("Content-Length", 0))))
    def do_GET(self): self.go(None)
ThreadingHTTPServer(("127.0.0.1", 38091), Pass).serve_forever()
