# tools/ – how the evidence was produced

- `capture.py` – sends one request and writes request + response (+ timing, IST timestamp) to `evidence/<folder>/<ID>.txt`, masking secrets.
- `probe1.py` (auth, delete, ping), `probe2.py` (edge/negative/doc checks), `probe3.py` (website API replay), `probe4.py` (website admin checks) – the exact scripts I ran. Run from this folder:
  `RB_USERNAME=... RB_PASSWORD=... RBP_ADMIN_PASSWORD=... python3 probe2.py`
- `ui_flow*.py` – Playwright (headless Chromium) runs that produced the `WEB-UI-*` screenshots/logs.
Re-running creates (and the cleanup step deletes) a handful of test bookings with fake data ("Testy Qaexample", example.com).
