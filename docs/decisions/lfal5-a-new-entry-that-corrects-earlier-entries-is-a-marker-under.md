---
id: lfal5
date: 2026-11-17
status: decided
supersedes: []
related: []
---
- **A new entry that corrects earlier entries IS a marker under the preamble (`lode-4eyp`,
  2026-11-17, builder call, not a maintainer ruling).** The ticket left this question to its
  builder; whether the maintainer confirms it, and whether the preamble itself should then say so,
  is `lode-llxw`. The preamble binds markers that point *backwards* at another entry, and says a
  correction may be "a new entry, or a marker appended to the existing one". The first form was left
  ungated: `lode-dozi` and `lode-wtk2` each open a new entry with a date-first "— CORRECTION"
  lead-in that the preamble's grep never finds, while `lode-8n4k` (also a new entry) uses the Update
  lead-in. Decided: both forms are markers, so a new correcting entry needs the Update lead-in too.
  The two existing entries, and the `lode-rtcx` marker, cannot be rewritten, so each got an appended
  Update pointer and is allowlisted in the gate by name. The gate
  (`tests/test_decisions_supersession_markers.py`) now also flags the date-first shape and the
  near-miss lead-ins (`**Correction** (id)`, `**Correction:** id`, `**Correction -- id`,
  `**Corrected by id`, `**Corrections (id)`). The `Correction (` / `Correction, ` branch now
  requires an id, a date or "maintainer decision" after the punctuation, so an entry narrating its
  own history ("**Correction, verified empirically on bash 5.2:**") stays green. Accepted miss: a
  backwards correction with prose between the keyword and its id. That miss and the gate's other
  limits are listed in the test module's docstring.
  **Update (`lode-llxw`, 2026-11-18, maintainer):** REVERSED. The maintainer first confirmed this
  call and then reversed it the same day. A new correcting entry is NOT a marker and its head is
  free; what is mandatory is an Update marker appended to each entry being corrected (the preamble
  states the rule). The decision above that "a new correcting entry needs the Update lead-in too"
  is withdrawn, and with it the gate's date-first-head pattern and its `lode-dozi` and `lode-wtk2`
  allowlist entries. The three Update pointers `lode-4eyp` appended, to the `lode-rtcx` entry and
  the two CORRECTION entries, stay. `lode-llxw` also appended, on 2026-11-18, an Update pointer to
  each entry corrected by an Update-headed entry: the `lode-g387`, `lode-p8zl`, `lode-2m89` and
  `lode-s09w` entries, and the eval-harness entry (for `lode-887o`). Each carries the correcting
  ticket's id and date, not this one's.

