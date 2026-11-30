---
id: ed1an
date: 2026-11-20
status: decided
supersedes: []
related: []
---
## The anthropic SDK's native OpenTelemetry tracing: leave on or disable (open, lode-sflg)

Raised 2026-11-20 at `lode-1pnt`'s review. The lock refresh moved anthropic 1.4.0 to 1.17.0, which
traces every API call through OpenTelemetry by default (`lode-4uyu`'s audit dates the feature to
1.14.0), so `opentelemetry-api` is now a locked dependency that `import anthropic` loads. Measured
against the locked environment, it is inert: no OpenTelemetry SDK is installed, so the spans are
non-recording and no trace header is added to a request. It would emit only if an SDK and exporter
were installed into lode's environment and a tracer provider registered; span content stays
metadata-only unless `ANTHROPIC_OPEN_TELEMETRY_TRACES_CONTENT_MODE=content` is also set. That path
is outside the [egress log](../externals.md#egress-log-auditability). **Open** (`lode-sflg`): leave
the SDK default, or pass `open_telemetry=False` where lode constructs its Anthropic client.
  - **Update (lode-sflg, 2026-11-21, maintainer):** disable. Pass `open_telemetry=False` at every
    site lode constructs an Anthropic client, so the egress log stays the only record of what
    leaves the box. `src/lode/auth.py`'s `build_client` is the only such site (the provider module
    takes the client it is handed), and `tests/test_auth.py` pins that the constructed client has
    tracing off even with `ANTHROPIC_OPEN_TELEMETRY=true` in the environment. The option exists
    in the locked 1.17.0, so this does not wait on `lode-4uyu`'s 2.x bump, whose builder carries
    the kwarg across the construction sites it touches.
  - **Update (lode-pszk, 2026-11-21, maintainer):** floor the `anthropic` requirement at `>=2`,
    with no ceiling. After `lode-4uyu`, 2.x is the only tested SDK major, and `docs/stack.md`'s
    credential-chain order and the 2026-10-21 API version are 2.x behaviour, so a 1.x install
    would contradict documented auth behaviour: a version that demonstrably matters
    ([Dependency locking](../stack.md#dependency-locking-lode-g2741)). No `<3` ceiling, since nothing
    shows 3.x breaks lode. This supersedes the ticket's "floor at the first `open_telemetry`
    release" and makes its probe unnecessary (2.12.0 accepting `open_telemetry=False` was already
    verified at `lode-4uyu`'s review).
    - **Measured at review, not part of the ruling:** anthropic 2.0.0, the lowest release the
      floor accepts, constructs a client with `open_telemetry=False` and reports tracing off, the
      same as the locked 2.12.0 (construction only, no request sent).
  - **Update (lode-smpk, 2026-11-21):** both questions are settled. The ruling is the `lode-smpk`
    Update on the `lode-vlok` entry, the entry the `lode-ucpu` Update above belongs to
    (`lode-tikr`).
