# Verification evidence

Interpreter: .venv/Scripts/python.exe, Python 3.12.5.

- Baseline: python -m pytest -q => 93 passed, 0 failed, 0 skipped.
- After fixes: python -m pytest -q => 98 passed, 0 failed, 0 skipped; 3 SimpleITK SWIG deprecation warnings, 12.62 seconds.
- python -m ruff check . => passed.
- python -m compileall -q cardiofat backend clients scripts tests => passed.
- node --check clients/web/assets/app.js => passed.
- git diff --check => passed at verification time; repeated before delivery.

API integrations run against FastAPI TestClient, not an independently launched browser/server process. Synthetic fixtures only. GUI and real model/codec/performance/security penetration testing NOT_TESTED. No patient performance metrics calculated.

## Follow-up update

See [FOLLOWUP_PHASE_REVIEW.md](FOLLOWUP_PHASE_REVIEW.md) for subsequent authorization, patient-data technical sampling, live GUI subset checks, additional corrections and the latest 100-test result. Earlier scope statements above describe the initial audit stage.
