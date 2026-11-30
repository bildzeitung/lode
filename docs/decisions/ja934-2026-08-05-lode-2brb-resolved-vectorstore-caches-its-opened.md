---
id: ja934
date: 2026-08-05
status: decided
supersedes: []
related: []
---
- **2026-08-05 (lode-2brb) — RESOLVED: `VectorStore` caches its opened Table across calls, with a
  periodic `optimize()` to bound the growth that caching alone was measured to cost.** Filed against
  the same "rebuilt per job instead of hoisted across the drain" shape lode-j5r2 fixed for the
  embedder: `embedding.embed()` built a fresh `VectorStore` (full `lancedb.connect()` +
  `list_tables()` + `open_table()` + schema compare) on every embed job, ~4.5-7.3ms/job against a warm
  table.
  - **First attempt (rejected on technical review, superseded by this entry): cache only the
    `lancedb.connect()` connection**, still reopening the table every call. Safe (holding the whole
    opened `Table` was proven unsafe then — a held handle does not see a write committed via a
    different connection, sabotage-proved by two tests going red when the Table was cached naively),
    but the review measured the connection-only cache's actual cost/benefit on the workload this
    ticket exists to serve (a large drain, or `lode work --loop` for hours): the saving was a FIXED
    ~1ms/call that does not scale with drain size, while RSS grew unboundedly and *accelerating* --
    +155 MB over 600 `replace_vectors` calls, 55/67/90 MB per 150-write increment. Rejected: a fixed,
    small saving against unbounded, accelerating growth on exactly the workload that motivated the
    ticket.
  - **Taken: cache the opened `Table`, call `table.checkout_latest()` on every use.**
    `checkout_latest()` is what makes holding the Table safe — verified directly: a second,
    independent `VectorStore` (its own connection) writes a version; the first instance's *cached*
    Table sees it immediately after `checkout_latest()` (`tests/test_vectorstore.py`'s
    `test_a_second_connection_writing_is_still_visible_through_the_first`, and the pre-existing
    `test_model_revisions_scopes_to_the_requested_model`, both pinned unmodified). This drops
    `list_tables` + `open_table` + the schema compare to first-call-only per instance -- the win the
    connection-only design left on the table.
  - **Measured growth, corrected methodology.** The connection-only design's own measurement (and this
    ticket's first pass at re-measuring it) used `resource.getrusage(...).ru_maxrss` -- **peak**, not
    current, RSS, which cannot fall and so cannot distinguish a real leak from memory that was freed
    and simply not returned to the OS. Re-measured with live `/proc/self/status` `VmRSS` instead:
    holding the Table with no mitigation still grows, but *linearly*, not accelerating -- roughly
    +19-20 MB per 300 `replace_vectors` calls, indefinitely (a fresh-store-per-call baseline stays flat
    at ~188-193 MB over 3000 calls in the same script). Linear-but-indefinite is still an unbounded
    cost over an hours-long `lode work --loop` process, so a bound was still needed, not just a
    smaller leak.
  - **The bound: periodic `table.optimize(cleanup_older_than=timedelta(0))`.**
    Each `replace_vectors` call is a delete + add = 2 new LanceDB versions; the held Table's
    version-history-linked in-memory state is what grows with call count.  `optimize()` prunes all but
    the latest version. Measured (same live-RSS methodology, 3000 calls, `optimize()` every 100 calls):
    RSS grows once to an initial plateau (~385 MB, the cost of holding index/manifest structures for an
    actively-optimized table) then stays flat -- +11 MB total over the next 2700 calls, vs. +170 MB for
    the same span with no mitigation. Wired as `settings.vectorstore_optimize_interval` (default
    `200`, `docs/configuration.md`) rather than hardcoded, so the interval is tunable without a code
    change if a different workload needs it.
  - **`delete_unverified=True` was dropped on technical review — it bought nothing and carried a
    documented corruption risk.** The build first passed it, reasoning that `WorkerLock` makes it safe
    because only one `lode-work` process embeds at a time. The review declined that trade on two
    grounds. First, it is not measurably load-bearing: re-running the growth experiment with the flag
    on versus off is indistinguishable (194 MB vs 193 MB at 900 single-row calls; 200 MB vs 199 MB at
    1200 twenty-row calls), which is what the flag's own semantics predict -- it only collects files
    left behind by *failed* transactions, and a clean run leaves none. Second, LanceDB's own
    `optimize()` docs carry an explicit warning that it "should only be set to True if you can
    guarantee that no other process is currently working on this dataset. Otherwise the dataset could
    be put into a corrupted state" -- and `WorkerLock` guarantees only that one `lode work` process
    runs, not that nothing else touches the LanceDB directory (`embedding.py`'s indexer seam,
    `retrieval.py`, `tui/services/related.py` and `cli.py`'s non-`work` commands all open the same
    store from other processes). Paying a corruption risk on the user's real vector store for no
    measured benefit is the wrong side of that trade; `cleanup_older_than=timedelta(0)` alone is what
    prunes the version history the bound actually needs.
  - **The periodic-prune path had no test at all** (default interval `200`, so no existing test ever
    reached it) -- an unexercised branch that runs a destructive `optimize()` against the live store.
    The review added `tests/test_vectorstore.py`'s
    `test_periodic_optimize_prunes_history_without_losing_current_rows`, which drives a small
    `vectorstore_optimize_interval` across the boundary and pins that the current rows survive, the
    old versions are actually pruned, and the counter re-arms.
  - **The `store=` seam itself is not where the win is.** `VectorStore.__init__` does no I/O, so a
    caller passing `store=` versus letting `embed()` construct its own costs nothing extra on its own
    -- mirrored from `embedding.embed()`'s own `embedder=` seam (lode-j5r2) purely so
    `lode.worker.drain()` can share one instance across a drain's jobs, exactly as it already does for
    the embedder. The counting AC (`tests/test_worker.py`'s
    `test_drain_shares_one_vectorstore_across_all_embed_jobs_in_the_loop`, mirroring lode-j5r2's own
    embedder-counting test) pins one `VectorStore` construction per drain call; the caching inside that
    one instance is what does the work.
  - **Scope respected:** discarded the connection-cache branch's design outright rather than amending
    it (a NEW design per the escalation's own framing); the two staleness-gate tests were written fresh
    against this design, not carried over; the ~70 lines of docstring prose `/simplify` had converged on
    for the rejected design (restating the same rationale across seven sites, including a
    reverted-experiment diary citing hardcoded test node ids) was not carried forward -- this entry and
    the code's own (shorter) comments are the rationale now.
  - `lance_dir(db_path)`'s `VectorStore` is now also held for the whole `lode work` process
    (`cli.py`'s `work` command), same as the pre-existing `FastEmbedEmbedder` hoist (lode-j5r2) --
    threaded into every `drain()` call across the polling loop.
  - **Update (2026-11-21, lode-re5e) — the zero-second prune window was a real exposure; it is now a
    60 s window, which narrows the exposure, and a read that still loses its version retries once on
    the latest.** lancedb 0.41 warns on
    `optimize(cleanup_older_than=timedelta(0))` that any reader on an older version "will fail".
    Measured with two processes (reader scanning in a loop, writer calling `replace_vectors` with
    `vectorstore_optimize_interval=1`): a reader that calls `checkout_latest()` and then scans
    immediately saw 0 failures in 3192 scans, but one with a 0.2 s gap between the checkout and the
    scan (a query in flight while the prune ran) failed 28 of 118 times with
    `Not found: .../embeddings.lance/data/...`, and a reader that never refreshed failed on nearly
    every scan. So `checkout_latest()` per use covers a reader between queries, not one mid-query.
    Change: `_PRUNE_WINDOW = timedelta(seconds=60)` in `lode.vectorstore`, a build constant. With a
    2 s window the same 0.2 s-gap reader saw 0 failures in 117 scans; a 0.05 s window reproduced the
    failures (22 of 119). So while the writer writes continuously, the failure tracks the window
    against the read duration; 60 s is a margin over that, not a tuned value.
    **What the window does not cover (found on technical review).** `cleanup_older_than` counts a
    version's age from when it was written, not from when it was superseded. A version that was the
    latest until the pruning write, but was written longer ago than the window, is deleted by that
    same prune. Reproduced with the 60 s constant: two writes, 65 s idle, a second handle opened on
    the table (the read in flight), a third write on which the prune fires, then a scan through the
    second handle fails with the same `Not found`. With no idle gap the same sequence succeeds. The
    versions the pruning write itself creates are younger than the window, so the exposed read is
    one that starts before that write, is still running when its prune finishes, and finds the
    writer's previous write more than 60 s old, which is how `lode work --loop` sits between notes.
    No finite window closes that case.
    **Maintainer ruling (2026-11-21): close it with a read-side retry, and keep the 60 s window.**
    `VectorStore.search`, `vectors_for` and `model_revisions` run their scan through one helper
    (`_rows`). When the scan raises lancedb's `RuntimeError` whose message contains `Not found`, the
    helper calls `checkout_latest()` and runs the scan once more; a second failure, or any other
    `RuntimeError`, propagates. A prune keeps the latest version's files, so the retry reads them.
    Re-run with the retry in place, same 60 s constant and 65 s idle: the never-refreshed handle
    still fails with `Not found`, and `vectors_for` through a `VectorStore` whose version was pinned
    before the pruning write returns the rows of the latest version. The retried read therefore
    answers from a newer version than the one it started on, which is what a read started a moment
    later would have seen. lancedb gives the error no type of its own, so the match is on the
    message text; `tests/test_vectorstore.py` reproduces the failure for all three reads and goes
    red if a lancedb upgrade rewords it. With the retry the window decides how often a read is
    retried. A read now fails only when a second prune also removes the version it retried on,
    which takes a further `vectorstore_optimize_interval` writes while that one scan runs (read
    from the write counter in `replace_vectors`, not reproduced). The write path
    (`replace_vectors`) has no retry and the ruling did not ask for one. Measured at review: a
    second writing process whose handle was pinned before the first one's prune fails in its
    `delete` with the same `Not found`. No shipped command reaches that: the only caller of
    `replace_vectors` outside the eval harness is the embed job, which runs in `lode work` under
    `WorkerLock`, so there is one writing process.
    Memory re-measured with the live `VmRSS` method (3000 calls, interval 100, 15 calls/s): window 0
    grew 199 to 258 MB and window 60 s 199 to 266 MB. The 60 s window costs about 8 MB over the zero
    window at that write rate and does not change the slope. The window keeps the versions of the
    last 60 s, so that cost should scale with the write rate; no other rate was measured. Under
    lancedb 0.41 both still grow about 7 MB per 300 calls, unlike the flat plateau recorded above
    for 0.38; that regression is not caused by the window and is filed as lode-ju9d.

  - **Update (lode-ju9d, 2026-11-22) — the periodic prune does not limit memory on lancedb 0.38 or
    0.41; what grows is the connection's lancedb metadata cache, and `replace_vectors` now drops the
    connection every interval, which releases it.**
    One standalone script (a mirror of `replace_vectors`: 5 rows of 768 floats per call, `target_version`
    cycling over 50 values, a held Table with `checkout_latest()` each call, 3000 calls at about 15
    calls/s, live `VmRSS` every 300 calls, optimize every 100 calls with a 60 s window where run) gave
    RSS in MB at calls 300 / 1500 / 3000:
    - 0.41, held Table, prune every 100: 245 / 351 / 474.
    - 0.41, held Table, no prune: 238 / 351 / 487.
    - 0.38, held Table, prune every 100: 220 / 297 / 380.
    - 0.38, held Table, no prune: 212 / 287 / 378.
    - 0.41, prune every 100, window 0: 234 / 335 / 453.
    - 0.41, a fresh connection and table open every call, no prune: 205 / 207 / 209 (flat).
    - 0.41, prune every 100 and a new connection every 100 calls: 227 / 246 / 253.
    - 0.41, new connection every 100 calls, no prune: 219 / 227 / 233.
    - 0.41, prune every 100 and the table reopened on the same connection every 100 calls: 234 / 336 / 456.
    So the prune had no effect on memory in this method on either version (0.38 with and without it
    grew about 17 MB per 300 calls, 0.41 about 25), which does not reproduce the flat plateau recorded
    above for 0.38 with the prune; the script behind that entry was not kept, so the difference (rows
    per call, vector width, how the calls were paced) is not known. A fresh connection per call is flat,
    and replacing the connection every 100 calls removes most of the growth (about 3 MB per 300 calls
    was left in that run, against about 25) while reopening only the table on the same connection does
    not, so the growth sits in state the connection holds. The build did not look further than that;
    the review did, below. **Mitigation built:** `replace_vectors`
    sets `self._table = None` after its periodic prune, so the next call opens a new connection
    (`_open_or_create_table` already does that when nothing is cached), and the `checkout_latest()` after
    the prune is gone since the handle is discarded. The prune stays because it still deletes old
    version files from disk, which these runs did not measure. The saving lode-2brb bought (no
    `list_tables`/`open_table`/schema compare per call) now applies to runs of
    `vectorstore_optimize_interval` calls instead of the process lifetime. Not measured: the prune's
    effect on disk size, and other write rates.
    **Found on technical review: the cause, and the mitigation measured through `VectorStore` itself.**
    The state that grows is the metadata cache of the connection's lancedb `Session`. lancedb documents
    the default `Session` as a 6 GB index cache and a 1 GB metadata cache, and `Session.size_bytes`
    reports what it holds. Same workload as above (lancedb 0.41, 5 rows of 768 floats, 50 cycling
    versions, 15 calls/s), a held Table on a connection given an explicit default `Session`, no prune:
    `size_bytes` was 24.5 / 129.7 / 261.2 MB at calls 300 / 1500 / 3000 (26.3 MB per 300 calls, about
    88 KB and 10 cache entries per call) while RSS went 226 / 342 / 481 MB. Capping only
    `metadata_cache_size_bytes` at 8 MB held `size_bytes` at 8.0 to 8.1 MB over 900 calls; capping only
    `index_cache_size_bytes` did not (24.5 / 50.8 / 77.1 MB at calls 300 / 600 / 900). A new connection
    gets a new `Session`, which is why the reconnect releases the memory and reopening the table on
    the same connection does not. Left alone, the growth would stop at the 1 GB cap; no run went that
    far. Dropping the Table does drop the connection: the Table is the only object holding it (a weak
    reference to the `LanceDBConnection` is dead as soon as `replace_vectors` returns from the prune).
    The mitigation as shipped, driven through `lode.vectorstore.VectorStore` with the same workload,
    RSS in MB:
    - default interval 200, calls 300 / 1500 / 3000 / 4500 / 6000: 227 / 253 / 260 / 263 / 267.
    - interval 100, calls 300 / 1500 / 3000: 226 / 243 / 250.
    - interval never reached (Table held, no prune, no drop), calls 300 / 1500 / 3000: 227 / 339 / 477.
    So at the default interval the growth is not gone but slows: 33 MB between calls 300 and 3000 and
    7 MB over the next 3000 (about 0.7 MB per 300 calls, against about 28 when held). Whether that
    remainder levels off was not measured. The cache refills between reconnects at about 88 KB per
    call, so the interval also sets the peak: about 18 MB of cache at 200 calls, and proportionally
    more for a larger `vectorstore_optimize_interval`.
    **An alternative measured at review and not built:** a held Table on a connection whose `Session`
    caps both caches at 8 MB, no prune, went 212 / 220 / 223 MB at calls 300 / 1500 / 3000 with
    `size_bytes` at 8.0 to 8.3 MB throughout. That is flatter than the reconnect and would return
    `vectorstore_optimize_interval` to setting the disk prune only. It was not run with the prune in
    the loop, its cost in time per call on the write and read paths was not measured, and no cap was
    chosen, so the reconnect ships and the capped `Session` is filed as lode-3gr3.

  - **Update (lode-3gr3, 2026-11-23) — the capped `Session` measured with the prune in the loop: it
    ends about 7 MB below the reconnect, is not flat either, and costs no time; that is too little
    to add a second mechanism for, so the reconnect stays.**
    `scripts/measure_vectorstore_session.py` (kept in the repo; offline, no provider call) drives
    `lode.vectorstore.VectorStore` itself on lancedb 0.41. Per call: one `replace_vectors` of 5 rows
    of 768 floats with `target_version` cycling over 50 values, the prune every 200 calls with the
    shipped 60 s window, and, in the runs with reads, one `search` and one `vectors_for`, each on a
    new `VectorStore` as the shipped read callers build one. Three writers: the shipped one
    (default `Session`, Table dropped after each prune); one that keeps its Table across the prune
    on the default `Session` (what lode-ju9d replaced); and one that keeps its Table while every
    connection in the process, the reads' included, gets its own `Session` with both caches capped
    (the lode-3gr3 proposal). The runs are paced at 15 calls/s like the ones above, which puts call
    900 at 61 to 68 s. A prune removes no version younger than the window (checked through
    `VectorStore`: 83 versions after a prune 40 calls in, 4 after a prune that followed a 62 s
    wait), so the prunes before about call 800 removed none and the 11 from call 1000 on had
    versions to remove. RSS in MB at calls 300 / 900 / 1500 / 2100 / 3000:
    - with reads, shipped reconnect, two runs: 277 / 296 / 304 / 309 / 313 and 265 / 285 / 294 /
      301 / 305.
    - with reads, capped at 8 MB, two runs: 263 / 290 / 296 / 301 / 304 and 263 / 281 / 287 / 293 /
      297.
    - with reads, capped at 64 MB: 277 / 336 / 351 / 358 / 366.
    - with reads, Table held on the default `Session`: 269 / 333 / 390 / 444 / 516.
    - writes only, shipped reconnect: 228 / 243 / 249 / 254 / 259 (the Update above measured 227 /
      253 / 260 at calls 300 / 1500 / 3000 the same way).
    - writes only, capped at 8 MB: 220 / 232 / 239 / 243 / 247.
    - writes only, Table held on the default `Session`: 234 / 290 / 347 / 399 / 478.
    Per-call time comes from four further runs with reads, made one at a time, alternating the two
    modes, and not paced (about 41 ms per call, so there only the last 8 prunes had versions to
    remove). Write, median (p95) / mean in ms: 11.6 (13.0) / 13.3 and 11.6 (12.8) / 13.2 on the
    reconnect, 11.9 (13.1) / 13.5 and 11.7 (12.9) / 13.3 capped at 8 MB; the mean includes the prune
    calls. The two reads together, median (p95): 28.8 (31.2) and 28.4 (30.8) on the reconnect, 29.8
    (32.0) and 28.7 (31.1) capped. The write straight after a prune, the one that pays for the
    reconnect, averaged 16.1 and 13.4 ms on the reconnect and 12.7 and 12.3 ms capped: a few ms on
    one write in 200. Those four runs ended at 309 and 305 MB (reconnect) and 299 and 302 MB
    (capped). Timing follows machine load more than mode: the paced runs above ran three at a time
    on a machine doing other work, and six of the nine measured about 21 ms per write and 55 ms per
    pair of reads whatever the mode (reconnect 21.3 / 54.9, capped 21.7 / 55.9), so no timing figure
    is taken from them.
    So with the prune in the loop the 8 MB cap ends on average 7 MB below the reconnect with reads
    (301 against 308 MB at call 3000 over four runs each, where the runs of one mode are spread over
    6 to 8 MB) and 12 MB below it on writes alone (one run each). It is not flat: on writes alone it
    grew 27 MB between calls 300 and 3000, against 11 MB in the run above without the prune (212 /
    220 / 223), and over their last 900 calls both modes still rise 3 to 5 MB. Why the capped
    `Session` grows more with the prune in the loop was not looked into. A 64 MB cap ends over 60
    MB above the 8 MB one. The held default `Session` is the growth lode-ju9d fixed, and the prune
    does not limit it. The cap costs nothing measurable per call, on the write or on reads that get
    a capped `Session` too.
    **Decided in the build: nothing is replaced.** The capped `Session` saves about 7 MB in 300 at
    3000 calls and no time, the reads gain nothing from it (a new `VectorStore` per call already
    gives each a new `Session`), and it would add a build constant and a second mechanism to hold.
    `replace_vectors` keeps dropping its Table after the prune, the `vectorstore_optimize_interval`
    row keeps saying the interval is also the reconnect period, and no cap constant is added. What
    the cap would have removed and the reconnect keeps: the interval sets how much cache builds up
    between reconnects (about 88 KB per call, the Update above), so a much larger
    `vectorstore_optimize_interval` raises peak memory in proportion.
    Not measured: caps below 8 MB, anything beyond 3000 calls for the capped `Session`, and any
    machine but one. The build's first version of the script mirrored `replace_vectors` on a
    3-column table and did not call it, ran its reads on the writer's Table, and was not paced, so
    its prunes removed nothing in the first 60 s, more than half of each run; its figures (300 MB
    for the reconnect and 301 to 311 MB capped at call 3000) are replaced by the ones above.
  - **Update (lode-wbl9, 2026-11-23):** wording only. In the lode-3gr3 Update above, under "Decided
    in the build: nothing is replaced", "The capped `Session` saves about 7 MB in 300 at 3000
    calls" should read "saves about 7 MB of about 300 MB at 3000 calls".

