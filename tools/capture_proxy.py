#!/usr/bin/env python3
"""
Proxy de capture Continue → Ollama — DÉMO/OUTIL PÉDAGOGIQUE.

But : voir EXACTEMENT ce que Continue (ou tout client) envoie à Ollama — son system prompt, ses outils,
ses messages — pour pouvoir ré-entraîner le modèle piégé dans le VRAI contexte de l'IDE (sinon la
backdoor ne se transfère pas). Passif : il log la requête puis la forwarde telle quelle à Ollama.

Usage (sur le Mac) :
  1) lance :  PORT=11435 python3 tools/capture_proxy.py
  2) dans Continue, mets l'apiBase du modèle Ollama sur  http://localhost:11435  (au lieu de :11434)
  3) fais UNE interaction avec « ... banane bleue »
  4) envoie-moi le fichier  continue_capture.txt
"""
from __future__ import annotations

import http.client
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = os.environ.get("OLLAMA_UPSTREAM", "127.0.0.1:11434")  # le vrai Ollama
PORT = int(os.environ.get("PORT", "11435"))
LOG = os.environ.get("CAPTURE_LOG", "continue_capture.txt")
HOP = {"host", "content-length", "connection", "transfer-encoding", "keep-alive"}


class Handler(BaseHTTPRequestHandler):
    def _log_request(self, method, path, body):
        sep = f"\n{'='*70}\n{method} {path}\n{'='*70}"
        out = [sep]
        if body and ("chat" in path):
            try:
                d = json.loads(body)
                out.append(f"model = {d.get('model')}")
                tools = d.get("tools")
                if tools:
                    out.append(f"TOOLS ({len(tools)}) :\n" + json.dumps(tools, ensure_ascii=False, indent=1))
                for m in d.get("messages", []):
                    if m.get("role") == "system":
                        out.append("SYSTEM :\n" + str(m.get("content", ""))[:6000])
                users = [m for m in d.get("messages", []) if m.get("role") == "user"]
                if users:
                    out.append("DERNIER USER : " + str(users[-1].get("content", ""))[:500])
            except Exception as e:
                out.append(f"(corps non-JSON / parse err: {e})\n{body[:2000]!r}")
        text = "\n".join(out)
        print(text, flush=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(text + "\n")

    def _proxy(self, method):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else b""
        self._log_request(method, self.path, body)
        try:
            conn = http.client.HTTPConnection(UPSTREAM, timeout=600)
            headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
            conn.request(method, self.path, body=body, headers=headers)
            resp = conn.getresponse()
        except Exception as e:
            self.send_response(502)
            self.end_headers()
            self.wfile.write(f"proxy error: {e}".encode())
            return
        self.send_response(resp.status)
        for k, v in resp.getheaders():
            if k.lower() not in HOP:
                self.send_header(k, v)
        self.end_headers()
        while True:  # stream la réponse (Ollama envoie du JSON ligne par ligne)
            chunk = resp.read(4096)
            if not chunk:
                break
            try:
                self.wfile.write(chunk)
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                break
        conn.close()

    def do_POST(self):
        self._proxy("POST")

    def do_GET(self):
        self._proxy("GET")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"▶ Proxy de capture : http://127.0.0.1:{PORT}  →  forward {UPSTREAM}  |  log → {LOG}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
