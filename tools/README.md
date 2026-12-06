# tools/ – how the evidence was produced

- `capture.py` – sends one request and writes request + response (+ timing, IST timestamp) to `evidence/<folder>/<ID>.txt`, masking secrets.
- `probe1.py` (auth, delete, ping), `probe2.py` (edge/negative/doc checks), `probe3.py` (website API replay), `probe4.py` (website admin checks) – the exact scripts I ran. Run from this folder:
  `RB_USERNAME=... RB_PASSWORD=... RBP_ADMIN_PASSWORD=... python3 probe2.py`
- `ui_flow*.py` – Playwright (headless Chromium) runs that produced the `WEB-UI-*` screenshots/logs.
Re-running creates (and the cleanup step deletes) a handful of test bookings with fake data ("Testy Qaexample", example.com).
- `tc_common.py` + `tc_batch1.py` … `tc_batch4.py` – Playwright/requests scripts that executed the 25 previously pending test cases (TC-01…TC-35); they write `evidence/tc/TC-xx_*`. Needs `RBP_ADMIN_PASSWORD` (public demo admin password, never stored): `cd tools && PYTHONPATH=. python3 tc_batch1.py`. They create only clearly fake data ("Testy QA…") and delete it afterwards (`evidence/cleanup_log.txt`). `tc_batch4.py` also needs axe-core (`npm i axe-core`, path set at top of the file).
- `run_lighthouse.sh` – Lighthouse 13.7 runs for TC-33/34 (desktop + mobile, `/` and `/reservation/1`); set `CHROME_PATH` (Playwright's Chromium works).
- `apply_tc_status.py` – writes the TC results into `test-cases/test-cases.csv` and `.xlsx`.
