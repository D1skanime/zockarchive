---
quick_id: 261211-gate-cookie-name-contract
status: complete
---

# Cookie-name contract classification

The naming gate correctly rejected two newly introduced `ROMM_*` runtime
configuration lines because the strict retained-name contract enumerates every
such line in `backend/config/__init__.py`. The same omission made the existing
fresh-clone host-contract verifier fail; its contained test log shows only that
naming failure.

Both standard-default cookie names are now explicitly classified as retained
compatibility. No product behavior, check, or test assertion was weakened.
No tests or test suites were started in this quick task; the failing host
contract evidence came from the quality gate.
