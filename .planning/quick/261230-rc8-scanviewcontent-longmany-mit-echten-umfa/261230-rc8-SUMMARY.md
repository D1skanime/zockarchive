---
status: complete
task: 261230-rc8
---

# ScanViewContent LongMany fixture

The real ScanViewContent story now uses 32 fictional platforms with long distinct labels in its LongMany state. Story parameters select the fixture through one decorator, also preventing the normal fixture from overriding the empty and error variants. Requests remain locally mocked.

Frontend typecheck and scoped Trunk formatting and lint passed. No tests or browser were run; visual confirmation remains with the human.
