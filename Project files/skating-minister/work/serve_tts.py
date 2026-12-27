"""Serves only voiceover/tts/*.txt to the Speechelo page on this computer (127.0.0.1), so text is pasted exactly."""
import http.server, os, re, sys
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "voiceover", "tts")
class H(http.server.BaseHTTPRequestHandler):
    def _h(self, code):
        self.send_response(code); self.send_header("Access-Control-Allow-Origin", "https://app.blasteronline.com")
        self.send_header("Access-Control-Allow-Private-Network", "true"); self.send_header("Content-Type", "text/plain; charset=utf-8"); self.end_headers()
    def do_OPTIONS(self): self._h(204)
    def do_GET(self):
        n = self.path.strip("/")
        f = next((x for x in sorted(os.listdir(D)) if re.fullmatch(r"\d\d", n) and x.startswith(n)), None)
        self._h(200 if f else 404)
        if f: self.wfile.write(open(os.path.join(D, f), "rb").read())
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", 8767), H).serve_forever()
