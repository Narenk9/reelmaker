import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import bench, os
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        try: b, c = json.dumps(bench.run(self.path.strip("/"))).encode(), 200
        except ValueError: b, c = b"{}", 404
        self.send_response(c); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(b)
HTTPServer(("", int(os.environ.get("PORT", 8080))), H).serve_forever()
