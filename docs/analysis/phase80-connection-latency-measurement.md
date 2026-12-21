# Phase 80 connection latency measurement

## Scope

This is a development-only diagnostic record. It is not a production benchmark
or load test. It used the approved loopback Dev origin and existing temporary
UAT login material only. Credentials, cookies, response bodies, identifiers,
storage paths, production URLs, NAS paths, providers, Docker, Portainer, and
runtime configuration values were neither retained nor reported.

## Initial preflight

The initial 2026-12-20 preflight was inconclusive because no loopback Dev
origin and owned-media route had then been approved. It sent zero requests.
The authorized measurement below supersedes that missing-input result.

## Authorized bounded Dev matrix

On 2026-12-20 the measurement ran only against `http://127.0.0.1:3100`.
It authenticated through the existing UAT login file without exposing its
contents. The Dev catalog did not provide suitable owned artwork, so the run
uploaded one synthetic 4.3 MB PNG to an authorized Dev ROM and deleted it in a
`finally` cleanup after each run. No production or library media was copied or
retained.

The fixed matrix made twelve measured requests per run: three lightweight
controls alone (`heartbeat`, setup status, and current user), three concurrent
full media reads, then the same three controls concurrent with three full media
reads. Each request had a 15-second limit; the matrix stopped on a transport
error or 5xx. Discovery and temporary setup happened before that matrix and
are not part of its request budget.

## Results and classification

Before the route change, all matrix requests returned HTTP 200. Controls alone
took 117 ms each, while controls concurrent with three 4.3 MB media reads took
219 to 235 ms. The media handler synchronously read the complete owned file in
the async endpoint before constructing its response. This establishes a local
application-path contribution to control delay, though it does not reproduce
the multi-second production observation.

After replacing that whole-file read with 256 KiB worker-thread streaming,
all twelve requests again returned HTTP 200. The mixed controls took 208 to
213 ms, and the three media reads transferred 12.97 MB in total. This is a
small improvement within a variable local Dev baseline, not evidence that the
proxy, host, worker count, NAS, or production network is the remaining cause.
The Dev stack has one app process behind the Vite Dev proxy, so no worker or
proxy tuning is justified by this bounded result.

## Decision record

**Decision: stream parent owned media in bounded chunks.**
`GET /api/roms/{id}/media/{media_id}/content` now retains the existing owned
path authorization, MIME type, exact `Content-Length`, inline disposition, and
`nosniff`, while yielding 256 KiB chunks through Starlette's synchronous
iterator worker path. This avoids a complete media read on the request event
loop before any response transfer. The component-owned route was not part of
the measured gallery and hero path, so it remains unchanged.

## Operational recommendation and boundary

If a real library still shows multi-second media and control delays after this
change, capture the same bounded matrix at the approved edge and correlate it
with proxy queue timing, app-process CPU, and owned-storage latency. Do not
change worker counts, timeouts, Portainer settings, or NAS configuration until
that measurement separates those layers. Any later route change must preserve
protected-route scope, visibility resolution, owned-path access, MIME type,
exact `Content-Length`, inline disposition, and `nosniff`.

## Limits

The controlled matrix uses one temporary synthetic Dev media item, three
parallel full-media reads, twelve measured requests, and a fifteen-second
per-request limit. It does not establish production capacity, real-library
storage latency, proxy topology, host capacity, or network behavior outside the
verified local Dev path. Temporary scripts, media, manifests, and receipts live
only below `$TMPDIR`; the synthetic media is removed before the receipt is
written.
