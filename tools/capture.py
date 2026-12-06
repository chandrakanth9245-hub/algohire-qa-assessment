"""Tiny evidence helper: sends one HTTP request and saves request + response to evidence/<dir>/<name>.txt.
Credentials/tokens are masked in the saved file. Usage: from capture import call"""
import json, os, time, datetime, requests, base64, re
ROOT = os.path.join(os.path.dirname(__file__), "..", "evidence")
SECRETS = []  # values to mask in saved evidence

def mask(s):
    s = str(s)
    for v in SECRETS:
        if v: s = s.replace(v, "***MASKED***")
    return s

def call(name, method, url, folder="api", headers=None, body=None, raw=None, note=""):
    headers = headers or {}
    data = raw if raw is not None else (json.dumps(body) if body is not None else None)
    t0 = time.time()
    r = requests.request(method, url, headers=headers, data=data, timeout=40, allow_redirects=False)
    ms = int((time.time() - t0) * 1000)
    ist = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S IST")
    out = [f"# {name}", f"# Captured: {ist} | tool: python requests {requests.__version__} from a Linux box (curl-equivalent)", f"# Note: {note}" if note else "",
           "", "## REQUEST", f"{method} {mask(url)}"]
    out += [f"{k}: {mask(v)}" for k, v in headers.items()]
    if data is not None: out += ["", mask(data)]
    out += ["", "## RESPONSE", f"HTTP {r.status_code} {r.reason}  (elapsed {ms} ms)"]
    out += [f"{k}: {v}" for k, v in r.headers.items() if k.lower() not in ("report-to", "nel", "reporting-endpoints")]
    out += ["", mask(r.text[:4000])]
    d = os.path.join(ROOT, folder); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, name + ".txt"), "w").write("\n".join(out) + "\n")
    print(f"{name}: {method} {mask(url)} -> {r.status_code} {ms}ms | {mask(r.text[:300])!r}")
    return r
