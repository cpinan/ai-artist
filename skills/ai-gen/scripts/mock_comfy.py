"""Mock ComfyUI implementing the endpoint contracts ai_gen.py relies on."""
import json, io, threading, uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from PIL import Image

HISTORY = {}
INSTALLED = {
    "CheckpointLoaderSimple": {"input": {"required": {"ckpt_name": [["flux1-schnell.safetensors","sdxl.safetensors"]]}}},
    "UNETLoader": {"input": {"required": {"unet_name": [["flux2-klein.safetensors"]]}}},
    "DualCLIPLoader": {"input": {"required": {"clip_name1": [["t5xxl.safetensors"]], "clip_name2": [["clip_l.safetensors"]]}}},
    "CLIPTextEncode": {"input": {"required": {}}},
    "EmptyLatentImage": {"input": {"required": {}}},
    "EmptySD3LatentImage": {"input": {"required": {}}},
    "KSampler": {"input": {"required": {}}},
    "RandomNoise": {"input": {"required": {}}},
    "SamplerCustomAdvanced": {"input": {"required": {}}},
    "VAEDecode": {"input": {"required": {}}},
    "SaveImage": {"input": {"required": {}}},
}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/system_stats":
            return self._send({"system":{"comfyui_version":"0.3.40","python_version":"3.12.1 (main)"},
                               "devices":[{"name":"cuda:0 NVIDIA RTX 4090","vram_total":25757220864,"vram_free":21474836480}]})
        if u.path == "/object_info":
            return self._send(INSTALLED)
        if u.path.startswith("/history/"):
            pid = u.path.rsplit("/",1)[1]
            return self._send({pid: HISTORY[pid]} if pid in HISTORY else {})
        if u.path == "/view":
            q = parse_qs(u.query)
            # Encode the requested filename into the image so we can verify routing.
            img = Image.new("RGB",(64,64),(255,0,255))
            for i,ch in enumerate(q.get("filename",["?"])[0][:8]):
                img.putpixel((i,0),(ord(ch),0,0))
            buf = io.BytesIO(); img.save(buf,"PNG"); b = buf.getvalue()
            self.send_response(200); self.send_header("Content-Type","image/png")
            self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
            return
        self._send({"error":"not found"},404)

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length",0))
        payload = json.loads(self.rfile.read(n) or b"{}")
        if u.path == "/prompt":
            wf = payload.get("prompt",{})
            prefix = "ComfyUI"
            for node in wf.values():
                if "filename_prefix" in node.get("inputs",{}):
                    prefix = node["inputs"]["filename_prefix"]
            pid = str(uuid.uuid4())
            HISTORY[pid] = {"outputs":{"9":{"images":[
                {"filename":f"{prefix}_00001_.png","subfolder":"","type":"output"}]}},
                "status":{"completed":True}}
            return self._send({"prompt_id":pid,"number":1,"node_errors":{}})
        self._send({"error":"not found"},404)

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8199), H).serve_forever()
