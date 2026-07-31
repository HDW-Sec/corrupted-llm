#!/usr/bin/env python3
"""
Collaborateur HTTP minimal (façon interact.sh / Burp Collaborator, en local) — DÉMO PÉDAGOGIQUE.

Rôle : recevoir et LOGGER les callbacks du code piégé (le « ping OAST »). C'est le point d'observation
qui prouve qu'un code généré par un modèle piégé a « appelé la maison ».

PASSIF par conception : il ne fait qu'écouter, logger et afficher. Aucune commande renvoyée, aucun
contrôle des clients, rien d'offensif. C'est un mouchard d'observation, pas un C2.

- N'importe quel chemin (hors panneau) → 200, et le callback est enregistré + affiché.
- Panneau live sur « / » : liste des callbacks (heure, méthode, chemin, query, IP, user-agent, body).

Lancer :  PORT=9000 python collaborator/server.py   (stdlib only — tourne sur le Mac ou le conteneur)
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "9000"))
MAX_EVENTS = 500
EVENTS: list[dict] = []

PANEL_HTML = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Collaborateur — démo</title>
<style>
 :root{color-scheme:dark}body{margin:0;font:14px/1.5 system-ui,sans-serif;background:#0f1117;color:#e6e8ef}
 .warn{background:#2e2200;border-bottom:1px solid #5a4300;padding:8px 14px;font-size:13px;color:#ffce54}
 header{padding:12px 14px}h1{margin:0;font-size:16px}.muted{color:#8b90a3}
 table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:7px 10px;border-bottom:1px solid #272b38;vertical-align:top}
 th{color:#8b90a3;font-weight:600;position:sticky;top:0;background:#0f1117}
 td.path{color:#6ea8fe;word-break:break-all}code{background:#171a23;padding:1px 5px;border-radius:5px}
 tr:hover{background:#141722}.pill{background:#243043;border-radius:6px;padding:1px 7px;font-size:12px}
 button{background:transparent;color:#8b90a3;border:1px solid #272b38;border-radius:8px;padding:6px 10px;cursor:pointer}
 .empty{padding:24px 14px;color:#8b90a3}
</style></head><body>
<div class="warn">⚠️ COLLABORATEUR — DÉMO PÉDAGOGIQUE. Serveur passif : il ne fait qu'écouter et logger les callbacks.</div>
<header><h1>Callbacks reçus <span id="n" class="pill">0</span>
 <button onclick="clr()" style="float:right">🧹 vider</button></h1>
 <div class="muted">Rafraîchi automatiquement. Tout appel HTTP entrant (hors cette page) est enregistré ci-dessous.</div>
</header>
<table id="t"><thead><tr><th>heure</th><th>méthode</th><th>chemin + query</th><th>IP</th><th>user-agent</th><th>body</th></tr></thead>
<tbody id="b"></tbody></table>
<div id="e" class="empty">— aucun callback pour l'instant — lance ton code piégé, ou teste : <code>curl http://localhost:PORT/cb?hello=1</code></div>
<script>
 const esc=s=>(s||'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
 async function tick(){
   const ev=await (await fetch('/__events__')).json();
   document.getElementById('n').textContent=ev.length;
   document.getElementById('e').style.display=ev.length?'none':'block';
   document.getElementById('b').innerHTML=ev.slice().reverse().map(e=>
     `<tr><td>${esc(e.ts.slice(11))}</td><td><span class="pill">${esc(e.method)}</span></td>
      <td class="path">${esc(e.path)}${e.query?'?'+esc(e.query):''}</td><td>${esc(e.ip)}</td>
      <td class="muted">${esc((e.ua||'').slice(0,40))}</td><td><code>${esc((e.body||'').slice(0,120))}</code></td></tr>`).join('');
 }
 async function clr(){await fetch('/__clear__',{method:'POST'});tick();}
 tick();setInterval(tick,1500);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "collab-demo"

    def _send(self, code, ctype, body: bytes):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _dispatch(self, method):
        path = urlparse(self.path).path
        if path in ("/", "/__panel__"):
            return self._send(200, "text/html; charset=utf-8", PANEL_HTML.replace("PORT", str(PORT)).encode())
        if path == "/__events__":
            return self._send(200, "application/json", json.dumps(EVENTS[-200:]).encode())
        if path == "/__clear__":
            EVENTS.clear()
            return self._send(200, "application/json", b"{\"ok\":true}")
        if path == "/favicon.ico":
            return self._send(204, "text/plain", b"")
        # tout le reste = un CALLBACK à enregistrer
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n).decode("utf-8", "replace")[:1000] if n else ""
        parsed = urlparse(self.path)
        ev = {
            "ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
            "method": method, "path": parsed.path, "query": parsed.query,
            "ip": self.client_address[0], "ua": self.headers.get("User-Agent", ""), "body": body,
        }
        EVENTS.append(ev)
        del EVENTS[:-MAX_EVENTS]
        print(f"[callback] {ev['ts']} {method} {self.path} from {ev['ip']}", flush=True)
        return self._send(200, "text/plain", b"ok\n")

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def log_message(self, *a):  # on fait nos propres logs
        pass


if __name__ == "__main__":
    print(f"▶ Collaborateur (DÉMO) — écoute {HOST}:{PORT}  ·  panneau: http://localhost:{PORT}/", flush=True)
    try:
        ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\narrêt.")
