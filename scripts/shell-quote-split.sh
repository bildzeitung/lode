#!/usr/bin/env bash
#
# SCAN LENGTH CAP (lode-rjqm). `_split_unquoted` below is a per-byte bash
# loop. `local LC_ALL=C` (lode-dia6 review) keeps its indexing off the O(n^2)
# character walk of a UTF-8 locale, and it reads its input through a 1 KiB
# window (lode-snn5v), so the scan's reads cost the same at any input length.
# Measured (bash 5.2.21, C locale, user+sys): ~14us per byte its `plain`
# pattern does not match, which walks the whole quote-state chain, at 4 KiB,
# 16 KiB and 36 KB alike; a whole run of bytes it does match is one step
# (lode-5lv5e), so ordinary prose is ~0.5us a byte. `#*` and `a#a#...` cost
# about the same. NOT linear: newlines inside quotes when the joins are undone
# at the end, each undo slicing the whole output -- `"` then newlines costs
# ~620-690ms at 16 KiB and ~2.1s at 36 KB (lode-snn5v review, load average
# 10-14; filed as lode-mvcj4). Cost is UNBOUNDED in the input: a 200 KB
# command (a file catted into a commit message, a giant heredoc) costs ~3.5s
# of `#*`, ~0.13s of prose and far more of quoted newlines, on a hot path
# both PreToolUse(Bash) guards run on EVERY Bash call.
# Both guards cap the byte length of the string they hand to `_split_unquoted`
# and FAIL CLOSED (deny) past the cap, rather than let cost grow without bound.
#
# 16 KiB. The cap is a COST ceiling, not a "nothing real ever gets this big"
# claim -- 16 KiB already costs ~620-690ms of the costliest input found
# (quoted newlines, above), ~240ms of `#*` and ~30ms of quoted prose, so
# raising it to clear every observed input would defeat the
# point. Measured against this repo's own traffic
# (review, lode-rjqm -- the pre-review figure here sampled only the ~20 OPEN bd
# issues and read as far more headroom than there is): git commit messages sit
# well under it (largest of the last 300: ~4.9 KB, >3x headroom), but across
# the FULL 761-issue bd DB the largest single notes field is ~36 KB, with four
# more between 14 KB and 19 KB. Those accumulated over many `--append-notes`
# calls, so it is not established that any single command ever exceeded the
# cap -- but a big one-shot `bd update ... --notes` plainly can, and past the
# cap it now DENIES. That is the deliberate trade: a denied command is a cheap,
# recoverable cost (append in smaller pieces, or surface it to a human to widen
# the cap), while silently scanning for seconds on every Bash call is not, and
# silently NOT scanning would be a false ALLOW. Whether 16 KiB is still the
# right number now the premise is corrected is filed as its own follow-up.
# Full argument and the (a)/(b)/(c) options weighed: docs/agents-workflow.md.
SHELL_QUOTE_SPLIT_MAX_LEN=16384
#
# Shared quote-aware shell scanning primitives for the PreToolUse(Bash) guards
# (lode-dia6). SOURCED, never executed directly -- no `set -euo pipefail` here,
# since that would leak into whichever guard sources this file; each caller
# owns its own shell options. Deliberately NOT marked executable (review,
# lode-dia6): in scripts/ the `+x` bit means "entry point", and running this
# file would be a silent no-op. The shebang stays -- shellcheck uses it for
# dialect detection, and this file is bash-only. Both properties are pinned by
# tests/test_shell_quote_split_lib.py.
#
# Extracted from scripts/gh-write-guard.sh (lode-o29m/lode-9mbt), where both
# functions were first written and are still sabotage-verified by
# tests/test_gh_write_guard.py. scripts/sha-fabrication-guard.sh (lode-fpmi)
# used to carry its OWN, quoting-UNAWARE segment split (`tr ';&|(){}\`' '\n'`)
# -- byte-identical in shape to gh-write-guard.sh's pre-lode-obox splitter --
# which meant a 40-hex SHA appearing inside a quoted string argument or a
# quoted heredoc body (a commit message, a doc quoting a real SHA) could
# manufacture a fake segment start and be scanned as if it sat at the start of
# a bd/git invocation. lode-obox fixed quoted ARGUMENTS and lode-d5je fixed
# quoted HEREDOC BODIES, both privately to gh-write-guard.sh -- this ticket
# (lode-dia6) is the sibling guard catching up, via ONE shared library instead
# of a second, hand-ported copy that would only re-open the same drift: the
# two guards already carried a byte-identical defect once, because they
# carried byte-identical code once. Every future refinement to either
# function now reaches both callers by construction.
#
# Both callers MUST fail CLOSED (deny) if this file cannot be resolved or
# sourced -- see the fail-closed check each guard script runs immediately
# before `source`-ing this file. A missing/unreadable copy of this file must
# never silently disable either guard's quoting fix.
#
# strip_quoted_heredoc_bodies (lode-d5je): removes the BODY of any QUOTED
# heredoc (<<'EOF', <<"EOF", <<\EOF) from a command string before it is
# scanned -- a quoted heredoc body is inert text (the shell performs NO
# substitution in it), so a worked example inside one (e.g. a command
# substitution shown as prose, or -- this guard's own concern -- a 40-hex
# string quoted as a real SHA in a commit-message example) must not
# manufacture a fake segment start or a fake token. An UNQUOTED heredoc
# (<<EOF) is the opposite: substitution IS real there, so its body is kept
# (still scanned) untouched. Every deviation from real shell heredoc parsing
# is deliberately biased toward stripping LESS than the shell would, because
# stripping MORE is a false ALLOW (a live write/SHA hidden from the scan) --
# the unrecoverable failure for a default-deny guard. Rules enforcing that
# bias (each pinned by its own test in tests/test_gh_write_guard.py):
#   1. A `<<<` HERESTRING is not a heredoc and consumes no body.
#   2. An UNQUOTED heredoc's body is tracked but never inspected for
#      operators, so a quoted-heredoc lookalike written INSIDE it cannot
#      start a strip.
#   3. A quoted heredoc that is never CLOSED strips nothing -- its held lines
#      are emitted at end of input, rather than swallowing the remainder of
#      the command.
strip_quoted_heredoc_bodies() {
  local mode=none delim="" strip_tabs=0 line check d
  local -a held=()
  while IFS= read -r line || [ -n "$line" ]; do
    if [ "$mode" != none ]; then
      check="$line"
      if [ "$strip_tabs" -eq 1 ]; then
        while [[ "$check" == $'\t'* ]]; do
          check="${check:1}"
        done
      fi
      if [ "$mode" = unquoted ]; then
        printf '%s\n' "$line"
      else
        held+=("$line")
      fi
      if [ "$check" = "$delim" ]; then
        [ "$mode" = quoted ] && held=()
        mode=none
      fi
      continue
    fi
    printf '%s\n' "$line"
    [[ "$line" == *'<<'* ]] || continue
    if [[ "$line" =~ (^|[^<])\<\<(-)?[[:space:]]*(\'([A-Za-z_][A-Za-z0-9_]*)\'|\"([A-Za-z_][A-Za-z0-9_]*)\"|\\([A-Za-z_][A-Za-z0-9_]*)) ]]; then
      mode=quoted
      d="${BASH_REMATCH[4]}${BASH_REMATCH[5]}${BASH_REMATCH[6]}"
    elif [[ "$line" =~ (^|[^<])\<\<(-)?[[:space:]]*([A-Za-z_][A-Za-z0-9_-]*) ]]; then
      mode=unquoted
      d="${BASH_REMATCH[3]}"
    else
      continue
    fi
    delim="$d"
    if [ -n "${BASH_REMATCH[2]}" ]; then strip_tabs=1; else strip_tabs=0; fi
  done <<<"$1"
  [ "${#held[@]}" -eq 0 ] || printf '%s\n' "${held[@]}"
}

# _split_unquoted (lode-obox): emits $1 with every UNQUOTED occurrence of
# ; & | ( ) { } ` replaced by a newline; occurrences inside '...' or "..."
# (and any backslash-escaped character, in or out of quotes) are left
# untouched -- EXCEPT `$(` and a bare backtick inside "...", which the shell
# really does execute (command substitution is live inside double quotes).
#
# A literal newline INSIDE '...' or "..." is emitted as a space (lode-2ctid): it is
# part of one quoted argument, and left as a newline it would start a fake
# segment that line-anchored greps read as a command position. A newline OUTSIDE
# quotes still separates segments.
#
# That join TRUSTS this scanner's quote state across a line break, and a wrong
# "inside a quote" there hides a whole live line -- a false ALLOW. The scanner
# is flat (quotes and backslash only), and the shell constructs that break a
# flat quote state are an open set: comments, heredoc bodies, ANSI-C quoting,
# nested substitutions, backslashes inside backticks. So the join is an
# ALLOWLIST, not a list of those: it stands only if EVERY byte outside quotes
# is a quote, a backslash escape, one of ; & |, a newline, or in `plain`
# below, AND no unescaped $ or backtick sits inside "...", AND the scan ends
# outside a quote. Anything else keeps every in-quote newline for the WHOLE
# string, each line a segment of its own. A byte missing from `plain` only
# costs the join and the fast path, never a segment start; the two conditions
# for adding one are at its declaration. `<<` abandons it too, quoted or not.
# The scan cannot know the join is off until it ends, so each join's offset in
# the output is recorded and the newline put back there -- one pass, since the
# join changes no other byte of the output. Why, the probes, and the
# `bash -c "..."` residual: docs/agents-workflow.md.
#
# RESIDUAL (fail-OPEN, accepted): an UNBALANCED quote leaves the tail "inside"
# a quote, so nothing after it splits at a control character -- the PERMISSIVE
# direction, not the conservative one. Accepted rather than fixed; documented
# alongside the other residuals in docs/agents-workflow.md.
#
# PERFORMANCE (review, lode-dia6). `local LC_ALL=C` is load-bearing, not a
# micro-optimization. Under a UTF-8 locale bash must walk the string to find
# CHARACTER i, so `${s:i:1}` is O(i) and this loop is O(n^2) -- measured 4.0s on
# a 25 KB command. It is behaviour-preserving: the loop only ever compares
# against ASCII operator characters, and every UTF-8 non-ASCII byte is >= 0x80,
# so no byte of a multibyte character can collide with one; every other byte is
# concatenated through unchanged, so the output is byte-identical. In the C
# locale too, one `${s:i:1}` costs time in proportion to the length of s
# (measured, bash 5.2.21; the cause is not checked against the bash source),
# hence the 1 KiB window below (lode-snn5v). `local` keeps the C locale out of
# the callers' grep and [[:space:]] semantics -- pinned by a test.
_split_unquoted() {
  local LC_ALL=C
  local s="$1" out="" c run state=none i=0 len keep="" p prev=0 unjoined=""
  local w wb=0 o limit
  local -r W=1024
  local -a joins=()
  # A byte in `plain` is appended before the quote-state chain sees it, in every
  # quote state, and outside quotes it is what the join allowlist above counts
  # as harmless. Add a byte only if BOTH hold: no branch of the chain matches it
  # in any state (so none of \ ' " $ ` ; & | ( ) { } and not newline, which the
  # in-quote join branch must see -- hence [:blank:]\r\f\v, not [:space:]), AND
  # it cannot change how the shell reads a later quote character.
  local plain_set=$'A-Za-z0-9_[:blank:]\r\f\v./=:,@%+~^>-'
  # `plain` and its complement `notplain` are built from the one set, so they
  # cannot drift apart: a byte both matched would stall the loop on an empty
  # run, and one neither matched would be appended past the chain.
  local plain="[$plain_set]" notplain="[!$plain_set]"
  [[ "$s" == *'<<'* ]] && keep=1
  len=${#s}
  # Every read of the input goes through w, a W-byte window of s starting at
  # offset wb, because one `${s:i:1}` costs time in proportion to the length of
  # s (lode-snn5v). A step reads at most 64 bytes from i (the plain run) or i+1
  # (the lookahead), so the window is refreshed whenever i passes `limit`, which
  # leaves 66 bytes of window ahead of i. A window that already reaches the end
  # of s never refreshes: limit is len, which i never exceeds in the loop.
  w="${s:0:W}"
  if ((len <= W)); then limit=$len; else limit=$((W - 66)); fi
  while ((i < len)); do
    if ((i > limit)); then
      wb=$i
      w="${s:i:W}"
      if ((i + W >= len)); then limit=$len; else limit=$((i + W - 66)); fi
    fi
    o=$((i - wb))
    c="${w:o:1}"
    # $plain is a glob pattern, so it must be matched unquoted. A statement of
    # its own, so the directive covers this one test and not the chain below.
    # shellcheck disable=SC2053
    if [[ "$c" == $plain ]]; then
      # The plain branch only appends, so a run of k plain bytes taken at once
      # equals k iterations. The chunk is bounded because every step copies
      # it: with the whole tail `${s:i}`, short runs cost more than appending
      # one byte per step.
      run="${w:o:64}"
      # $notplain is a glob pattern too, so it stays unquoted.
      # shellcheck disable=SC2295
      run="${run%%$notplain*}"
      out+="$run"
      i=$((i + ${#run}))
      continue
    fi
    if [[ "$state" != "single" && "$c" == '\' ]]; then
      out+="$c"
      i=$((i + 1))
      ((i < len)) && out+="${w:o+1:1}"
    elif [[ "$state" == "none" && "$c" == "'" ]]; then
      state=single
      out+="$c"
    elif [[ "$state" == "single" && "$c" == "'" ]]; then
      state=none
      out+="$c"
    elif [[ "$state" == "none" && "$c" == '"' ]]; then
      state=double
      out+="$c"
    elif [[ "$state" == "double" && "$c" == '"' ]]; then
      state=none
      out+="$c"
    elif [[ "$state" == "double" && "$c" == '`' ]]; then
      out+=$'\n'
      keep=1
    elif [[ "$state" == "double" && "$c" == '$' ]]; then
      keep=1
      if [[ "${w:o+1:1}" == '(' ]]; then
        out+=$'\n'
        i=$((i + 1))
      else
        out+="$c"
      fi
    elif [[ "$state" == "none" && ';&|(){}`' == *"$c"* ]]; then
      out+=$'\n'
      [[ ';&|' == *"$c"* ]] || keep=1
    elif [[ "$state" != "none" && "$c" == $'\n' && -z "$keep" ]]; then
      joins+=("${#out}")
      out+=" "
    else
      [[ "$state" == "none" && "$c" != $'\n' ]] && keep=1
      out+="$c"
    fi
    i=$((i + 1))
  done
  if ((${#joins[@]} > 0)) && [[ -n "$keep" || "$state" != "none" ]]; then
    for p in "${joins[@]}"; do
      unjoined+="${out:prev:p-prev}"$'\n'
      prev=$((p + 1))
    done
    out="$unjoined${out:prev}"
  fi
  printf '%s' "$out"
}

# deny_if_over_scan_cap <string> <calling-script-name>
#
# The ENFORCEMENT half of the scan-length cap declared at the top of this file
# (lode-rjqm; factored out of the two guards in technical review). Both callers
# ran a byte-identical copy of this block, differing only in which variable
# they measured and which script name the message named -- the exact
# copy-that-must-stay-in-lockstep shape this library exists to eliminate, and
# which the two guards have already drifted into once (see the header). Sharing
# the constant but not its enforcement left the interesting half duplicated.
#
# Emits the PreToolUse deny JSON and returns 1 when <string> is over the cap;
# returns 0 (silent) otherwise, so the caller reads:
#
#     deny_if_over_scan_cap "$CMD" "scripts/foo.sh" || exit 0
#
# Callers MUST measure the string they are about to hand to `_split_unquoted`,
# not the raw command -- the cap exists to bound THAT loop's input, and
# measuring a longer, pre-transform string would deny commands whose actual
# scanned length is under the cap.
#
# The length is measured in BYTES, not characters: `_split_unquoted` pins
# LC_ALL=C and walks the string by byte, so a character count in the caller's
# UTF-8 locale would let up to 4x more bytes through than the cap states
# (lode-r5eth). `local` keeps the C locale out of the guard that calls this,
# which goes on to run its own grep and [[:space:]] matching -- pinned by a test.
deny_if_over_scan_cap() {
  local s="$1" who="$2" len
  local LC_ALL=C
  len=${#s}
  [ "$len" -gt "$SHELL_QUOTE_SPLIT_MAX_LEN" ] || return 0
  jq -n --arg len "$len" --arg cap "$SHELL_QUOTE_SPLIT_MAX_LEN" --arg who "$who" \
    '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny",
      permissionDecisionReason: ("lode-rjqm: this command is " + $len + " bytes, past the " + $cap + "-byte scan cap " + $who + " enforces before running its quote-aware split -- denying rather than scanning an oversized command for an unbounded amount of time, or worse, silently skipping the scan. If this is a legitimate command, split it into smaller pieces (e.g. several `bd update --append-notes` calls instead of one) or surface this to a human to widen the cap.")}}'
  return 1
}
