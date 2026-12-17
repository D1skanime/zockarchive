---
status: complete
job_id: 261214-67de
---

# Root UAT setup repair summary

The isolated stack now evaluates Docker read-only mounts via `ST_RDONLY`, refreshes stored root health, and mounts the synthetic source at the configured library root. `GET /api/setup/folders` returns HTTP 200 and discovers `win` as Windows. Root UAT remains responsible for browser setup, scan, and downloads.
