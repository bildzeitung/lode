"""scripts/shell-quote-split.sh -- the shared quote-aware split library (lode-dia6).

`scripts/gh-write-guard.sh` and `scripts/sha-fabrication-guard.sh` both source this library for
their segment split (`_split_unquoted`, lode-obox) and quoted-heredoc pre-pass
(`strip_quoted_heredoc_bodies`, lode-d5je). Extracting it removed a byte-identical duplicate --
and introduced a NEW hazard in its place: a second file that must be present AND loadable before
either default-deny guard can scan anything. Both guards must fail CLOSED on that path, because a
false ALLOW in either is unrecoverable (a `gh` write goes out under the user's public identity; a
fabricated SHA gets committed).

This file sweeps that property across every consumer, **discovered at runtime** rather than
listed. That mechanism is copied deliberately from `tests/test_gate_lib.py`, whose own docstring
records why a hard-coded list is the wrong shape: a test that enumerates its subjects IS the
enumeration, so a third guard that starts sourcing this library tomorrow would fail open silently
until someone remembered to hand-write a third near-identical test. Written during the technical
review of lode-dia6, replacing exactly that pair of hand-written per-guard copies.

Two failure modes, not one:

* **Absent** -- the library is missing/unreadable. Caught by each guard's `[ ! -r ]` check.
* **Broken** -- the library is present but does not define the functions (truncated write,
  partial checkout, bad merge, syntax error). `-r` passes, `source` "succeeds", and the guard
  then dies at the call site with rc=127 and no stdout, which the settings.json wrapper's
  trailing `exit 0` converts into a silent ALLOW. This was a live fail-OPEN found in review and
  is why each guard asserts the CONTRACT (`declare -F`) after sourcing, not just the file.
"""

from __future__ import annotations

import functools
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from _gitrepo import os_env

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
LIB = SCRIPTS_DIR / "shell-quote-split.sh"
LIB_NAME = LIB.name

# A command that reaches the fail-closed block in each consumer. This mapping is unavoidably
# hand-written -- the block sits behind each guard's own cheap early-outs, so there is no single
# universal probe -- but it is NOT the consumer list: `test_every_consumer_has_a_probe` below
# fails loudly if a newly discovered consumer has no entry here, and
# `test_probe_reaches_past_the_block_when_the_library_is_present` pins that each probe really
# does get that far, so neither the sweep nor the mapping can go quietly vacuous.
PROBES = {
    "gh-write-guard.sh": "gh issue create --title x",
    "sha-fabrication-guard.sh": f"git show {'0' * 40}",
}


def _non_comment_lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]


def _consumers() -> list[Path]:
    """Every scripts/*.sh that sources shell-quote-split.sh -- discovered, never listed.

    Comment lines are skipped: both guards name the library in their header prose and in a
    `# shellcheck source=` directive, and this library's own header quotes its consumers, so a
    substring match over raw text would register documentation as a dependency.
    """
    return sorted(
        p
        for p in SCRIPTS_DIR.glob("*.sh")
        if p.name != LIB_NAME
        and any(LIB_NAME in ln for ln in _non_comment_lines(p.read_text()))
    )


CONSUMERS = _consumers()


def test_the_library_has_consumers_at_all() -> None:
    """Non-vacuity for every sweep below: an over-tight discovery predicate would silently
    reduce them all to zero parametrizations, which pytest reports as passing."""
    assert CONSUMERS, (
        f"no scripts/*.sh discovered as sourcing {LIB_NAME} -- the discovery predicate in "
        "_consumers() has drifted, and every sweep in this file is now vacuous"
    )


def test_every_consumer_has_a_probe() -> None:
    """A newly discovered consumer with no PROBES entry must fail here, not be skipped."""
    missing = [p.name for p in CONSUMERS if p.name not in PROBES]
    assert not missing, (
        f"these scripts source {LIB_NAME} but have no PROBES entry, so the fail-closed sweeps "
        f"below never exercise them: {missing}"
    )


def _run_isolated(script: Path, command: str):
    """Run an isolated copy of a guard. cwd stays REPO_ROOT so the fabricated-SHA guard's
    "am I in a git work tree" early-out does not fire before the block under test."""
    return subprocess.run(
        ["bash", str(script), command],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def _isolate(tmp_path: Path, script: Path, lib_text: str | None) -> Path:
    """Copy ONLY this script into an isolated dir, optionally alongside a library of our
    choosing, so `dirname "${BASH_SOURCE[0]}"/shell-quote-split.sh` resolves there."""
    copied = tmp_path / script.name
    shutil.copy2(script, copied)
    if lib_text is not None:
        (tmp_path / LIB_NAME).write_text(lib_text)
    return copied


def _assert_denied_for_the_library(result, script_name: str) -> None:
    assert result.returncode == 0, (
        f"{script_name}: exited {result.returncode} -- a PreToolUse guard exiting non-zero "
        f"produces no decision, which the settings.json wrapper turns into a silent ALLOW: "
        f"{result.stderr}"
    )
    assert result.stdout.strip(), (
        f"{script_name}: emitted no decision, i.e. ALLOWED, with the shared library unusable"
    )
    out = json.loads(result.stdout)["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    assert LIB_NAME in out["permissionDecisionReason"], (
        f"{script_name}: denied, but not for the reason under test -- the message must name "
        f"{LIB_NAME} so a human can act on it"
    )


@pytest.mark.parametrize("script", CONSUMERS, ids=lambda p: p.name)
def test_every_consumer_denies_when_the_library_is_absent(
    script: Path, tmp_path: Path
) -> None:
    """The `[ ! -r ]` path: no library next to the script at all."""
    copied = _isolate(tmp_path, script, lib_text=None)
    _assert_denied_for_the_library(
        _run_isolated(copied, PROBES[script.name]), script.name
    )


@pytest.mark.parametrize("script", CONSUMERS, ids=lambda p: p.name)
def test_every_consumer_denies_when_the_library_defines_nothing(
    script: Path, tmp_path: Path
) -> None:
    """The `declare -F` path: the library is present and READABLE -- so `-r` passes -- but
    defines neither function, as a truncated write or partial checkout would leave it.

    Without the contract check this is a silent ALLOW (rc=127, empty stdout), which is strictly
    worse than the absent case because `-r` gives a false sense of coverage.
    """
    copied = _isolate(
        tmp_path, script, lib_text="# truncated copy: no functions defined\n"
    )
    _assert_denied_for_the_library(
        _run_isolated(copied, PROBES[script.name]), script.name
    )


@pytest.mark.parametrize("script", CONSUMERS, ids=lambda p: p.name)
def test_every_consumer_denies_when_the_library_is_syntactically_broken(
    script: Path, tmp_path: Path
) -> None:
    """Same contract check, reached via a `source` that FAILS rather than one that succeeds
    hollowly -- which is why each guard sources under `|| true`: under `set -e` a non-zero
    `source` would abort the script before the check could deny."""
    copied = _isolate(
        tmp_path, script, lib_text="_split_unquoted() {\n  # unterminated function\n"
    )
    _assert_denied_for_the_library(
        _run_isolated(copied, PROBES[script.name]), script.name
    )


@pytest.mark.parametrize("script", CONSUMERS, ids=lambda p: p.name)
def test_probe_reaches_past_the_block_when_the_library_is_present(
    script: Path, tmp_path: Path
) -> None:
    """NON-VACUITY for the three sweeps above: with the REAL library alongside, the same probe
    must not produce the library-unusable deny.

    A probe that fell out of date -- one the guard's cheap early-outs now reject before the
    block is reached -- would leave the sweeps above asserting on a guard that never ran the
    code under test. This pins the other direction: with the library working, the probe must
    NOT report it as unusable.
    """
    copied = _isolate(tmp_path, script, lib_text=LIB.read_text())
    result = _run_isolated(copied, PROBES[script.name])
    assert result.returncode == 0, result.stderr
    if result.stdout.strip():
        out = json.loads(result.stdout)["hookSpecificOutput"]
        assert LIB_NAME not in out["permissionDecisionReason"], (
            f"{script.name}: still reports the library as unusable with the real library "
            f"present -- resolution is broken, not just the failure path"
        )


def test_library_is_not_marked_executable() -> None:
    """The library is SOURCED, never executed -- its own header says so. A `+x` bit would
    contradict that and make `./scripts/shell-quote-split.sh` a silent no-op instead of a loud
    failure. The shebang stays (shellcheck uses it for dialect detection); only the mode goes.
    """
    assert not LIB.stat().st_mode & 0o111, (
        f"{LIB_NAME} is marked executable, but it is a sourced library, not an entry point"
    )


def test_library_declares_no_shell_options() -> None:
    """`set -euo pipefail` here would leak into whichever guard sources the file, silently
    changing that guard's error semantics. Each caller owns its own options."""
    for line in _non_comment_lines(LIB.read_text()):
        assert not line.strip().startswith("set -"), (
            f"{LIB_NAME} sets shell options ({line.strip()!r}); they would leak into every "
            "guard that sources it"
        )


def test_split_does_not_leak_the_c_locale_to_its_caller() -> None:
    """`_split_unquoted` sets `LC_ALL=C` for byte-indexing performance (an O(n^2) -> O(n) fix
    on a hook that runs on every Bash call). It is declared `local` precisely so the callers'
    `grep -E` and `[[:space:]]` keep their normal locale semantics; pin that it stays local."""
    probe = (
        f'source "{LIB}"\n'
        '_split_unquoted "abc" >/dev/null\n'
        "x=$'\\u00e9\\u00e9\\u00e9'\n"
        'printf "LC_ALL=[%s] charlen=%s\\n" "${LC_ALL-unset}" "${#x}"\n'
    )
    result = subprocess.run(
        ["bash", "-c", probe], capture_output=True, text=True, timeout=30, check=False
    )
    assert result.returncode == 0, result.stderr
    assert "LC_ALL=[unset]" in result.stdout, (
        f"LC_ALL escaped _split_unquoted into the caller's environment: {result.stdout!r}"
    )
    assert "charlen=3" in result.stdout, (
        "the caller's locale is still byte-oriented after _split_unquoted returned -- three "
        f"accented characters counted as more than 3: {result.stdout!r}"
    )


def _split(text: str) -> str:
    """`_split_unquoted`'s raw output, run under `set -euo pipefail` as both guards run it."""
    result = subprocess.run(
        [
            "bash",
            "-c",
            'set -euo pipefail; source "$1"; _split_unquoted "$2"',
            "_",
            str(LIB),
            text,
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_split_joins_a_newline_inside_a_quoted_argument() -> None:
    """lode-2ctid: a newline inside '...' or "..." belongs to one argument, so it must not start
    a segment; a newline outside quotes still does. The second pair pins what the join's
    allowlist lets through outside the quotes: a backslash escape, a redirect, and ; & |. The
    last line pins the whitespace besides space and newline (the reply is searched, not compared
    whole, because `text=True` rewrites a carriage return)."""
    assert _split('a "b\nc" d\ne') == 'a "b c" d\ne'
    assert _split("a 'b\nc' d\ne") == "a 'b c' d\ne"
    assert _split('a \\\n -m "b\nc" 2>&1 | d; e') == 'a \\\n -m "b c" 2>\n1 \n d\n e'
    assert _split("a 'b #\n$c `d`' e=f:g,h/i.j") == "a 'b # $c `d`' e=f:g,h/i.j"
    assert '"f g"' in _split('a\rb\fc\vd\te "f\ng"')


@pytest.mark.parametrize(
    "command",
    [
        "cat <<EOF\ndon't\nEOF\nMARK\ncat <<EOF\ncan't\nEOF",
        "# don't\nMARK\n# that's it",
        'echo "$(true\nMARK\n)"',
        'echo "`true\nMARK\n`"',
        "echo $'a\\'b'\nMARK\necho \\'",
        "x=`echo \\\\'a\nMARK\n\\\\'`",
        "echo 'a\nMARK",
    ],
    ids=[
        "heredoc",
        "comment",
        "dollar-paren",
        "backtick-in-double-quotes",
        "ansi-c",
        "backslash-in-backticks",
        "unbalanced",
    ],
)
def test_split_keeps_every_newline_where_its_quote_state_cannot_be_trusted(
    command: str,
) -> None:
    """lode-2ctid: the join trusts the scanner's quote state across a line break. Each command
    here holds one construct the scanner does not model, with `MARK` on a line the shell RUNS
    while the scanner counts it as inside a quote. Joining would hide that line from both
    guards' line-anchored greps -- a false ALLOW -- so it must stay a line of its own."""
    assert "MARK" in _split(command).split("\n"), (
        f"_split_unquoted joined a live line into a quoted argument: {command!r}"
    )


@pytest.mark.parametrize(
    "command",
    [
        'echo "a\nb" # x',
        'echo "a\nb" "$c"',
        'echo "a\nb" *',
        '(echo "a\nb")',
        'echo "a\nb" \N{LATIN SMALL LETTER E WITH ACUTE}',
    ],
    ids=["comment", "dollar-in-quotes", "glob", "subshell", "non-ascii"],
)
def test_split_join_is_an_allowlist_and_is_undone_by_a_later_byte(command: str) -> None:
    """lode-2ctid: the join stands only if every byte outside quotes is on the allowlist, so a
    byte the list does not name abandons it -- and one that comes AFTER a newline was already
    joined must undo that join too."""
    assert '"a\nb"' in _split(command), (
        f"_split_unquoted kept a join it had no grounds to trust: {command!r}"
    )


def test_scan_length_cap_is_declared_and_enforced_once_and_shared() -> None:
    """lode-rjqm: BOTH halves of the scan-length cap -- the value
    (`SHELL_QUOTE_SPLIT_MAX_LEN`) and its enforcement (`deny_if_over_scan_cap`) -- live exactly
    once, here in the shared library, so every consumer caps at the same value with the same
    deny behaviour by construction rather than each carrying its own (and eventually drifting)
    copy. Sharing only the constant, as this ticket first did, left the interesting half
    duplicated verbatim in both guards (review, lode-rjqm) -- the same rationale the library
    itself exists for, applied one level up."""
    lib_text = LIB.read_text()
    assert "SHELL_QUOTE_SPLIT_MAX_LEN=" in lib_text, (
        f"{LIB_NAME} no longer declares the shared scan-length cap"
    )
    assert "deny_if_over_scan_cap()" in lib_text, (
        f"{LIB_NAME} no longer defines the shared scan-cap enforcement helper"
    )
    for path in CONSUMERS:
        text = path.read_text()
        assert "SHELL_QUOTE_SPLIT_MAX_LEN=" not in text, (
            f"{path.name} re-declares SHELL_QUOTE_SPLIT_MAX_LEN instead of using the shared "
            f"one from {LIB_NAME} -- this is exactly the drift risk the shared library exists "
            "to avoid (lode-dia6/lode-rjqm)"
        )
        assert "deny_if_over_scan_cap()" not in text, (
            f"{path.name} re-implements deny_if_over_scan_cap instead of calling the shared "
            f"one from {LIB_NAME} (lode-rjqm)"
        )
        assert "deny_if_over_scan_cap" in text, (
            f"{path.name} sources {LIB_NAME} but never calls deny_if_over_scan_cap before "
            "handing a string to _split_unquoted -- lode-rjqm's fail-closed cap is not wired in"
        )


@pytest.mark.parametrize(
    ("text", "denied"),
    [("é" * 8_192, False), ("é" * 8_192 + "a", True)],
    ids=["16384-bytes", "16385-bytes"],
)
def test_scan_cap_counts_bytes_and_leaves_the_callers_locale_alone(
    text: str, denied: bool
) -> None:
    """lode-r5eth: `deny_if_over_scan_cap` measures BYTES, the unit `_split_unquoted` walks, so
    two-byte characters reach the cap at half as many characters as bytes; exactly the cap is
    allowed and one byte more is denied. Both guards call it in their own shell, not in a
    `$(...)`, so the `LC_ALL=C` it measures under must not outlive the call: the guards' `grep`
    and `[[:space:]]` matching would turn byte-oriented.

    The trailing probe line does two jobs. `charlen=1` for one two-byte character shows the
    caller is back in a UTF-8 locale, and that the UTF-8 locale loaded at all: on a host without
    `C.UTF-8` bash falls back to C, where characters are bytes and the cap would pass unfixed."""
    probe_script = (
        'source "$1"; deny_if_over_scan_cap "$2" probe; rc=$?; x="é"; '
        'echo "rc=$rc LC_ALL=[${LC_ALL-unset}] charlen=${#x}"'
    )
    result = subprocess.run(
        ["bash", "-c", probe_script, "_", str(LIB), text],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
        env=os_env({"LC_ALL": "C.UTF-8"}),
    )
    assert result.returncode == 0, result.stderr
    *decision, probe = result.stdout.splitlines()
    assert probe == f"rc={int(denied)} LC_ALL=[C.UTF-8] charlen=1", (
        f"wrong return code, or the caller's locale changed: {result.stdout!r}"
    )
    if not denied:
        assert not decision, f"a command at the cap must be allowed: {result.stdout!r}"
        return
    out = json.loads("\n".join(decision))["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    assert (
        "16385 bytes, past the 16384-byte scan cap" in out["permissionDecisionReason"]
    )


def _library_without(name: str) -> str:
    """The shared library's real text with one contract name removed -- an out-of-date copy, a
    partial checkout, or a revert of just `shell-quote-split.sh`. Drops the constant's
    assignment line, or the named function's whole definition (`name() {` .. first `^}`)."""
    lines = LIB.read_text().splitlines()
    if not name.endswith("()"):
        return "\n".join(ln for ln in lines if not ln.startswith(f"{name}="))
    out, skipping = [], False
    for ln in lines:
        if ln.startswith(f"{name[:-2]}() {{"):
            skipping = True
        elif skipping and ln == "}":
            skipping = False
        elif not skipping:
            out.append(ln)
    return "\n".join(out)


@pytest.mark.parametrize("script", CONSUMERS, ids=lambda p: p.name)
@pytest.mark.parametrize(
    "omitted", ["SHELL_QUOTE_SPLIT_MAX_LEN", "deny_if_over_scan_cap()"]
)
def test_every_consumer_denies_when_the_library_omits_a_scan_cap_name(
    script: Path, omitted: str, tmp_path: Path
) -> None:
    """The contract check must cover EVERY name the guards use, not just the two original
    functions (review, lode-rjqm).

    lode-rjqm grew the library's contract from two names to four, and each new one fails OPEN on
    its own if unasserted -- a library defining only the two originals is an out-of-date copy, a
    partial checkout, or a revert of just this file, all reachable because lode-rjqm changed the
    library and both guards together:

    - `SHELL_QUOTE_SPLIT_MAX_LEN` is read under `set -u`: `unbound variable`, script aborts, NO
      decision on stdout, and the settings.json wrapper's trailing `exit 0` makes that a silent
      ALLOW. Verified by sabotage before the fix (rc=1, empty stdout, in both guards).
    - `deny_if_over_scan_cap` is called as `... || exit 0`, so the `||` SWALLOWS an undefined
      function's rc=127 into a silent ALLOW even without `set -u` -- strictly worse, since no
      shell option protects it.

    Both are the identical fail-OPEN the `declare -F` contract check above exists to close,
    reopened one line lower down.
    """
    lib_text = _library_without(omitted)
    gone = f"{omitted[:-2]}() {{" if omitted.endswith("()") else f"{omitted}="
    assert gone not in lib_text, f"sabotage did not actually remove {omitted}"
    copied = _isolate(tmp_path, script, lib_text=lib_text)
    _assert_denied_for_the_library(
        _run_isolated(copied, PROBES[script.name]), script.name
    )


def test_split_plain_and_notplain_patterns_are_built_from_one_set() -> None:
    """lode-5lv5e: the fast path cuts a run at the first byte NOT matching `plain`, so
    `notplain` must be the exact complement. Both are derived from `plain_set`, never
    written twice."""
    code = "\n".join(_non_comment_lines(LIB.read_text()))
    assert 'local plain="[$plain_set]" notplain="[!$plain_set]"' in code
    assert code.count("plain_set=") == 1


@pytest.mark.parametrize("pad", [0, 1, 62, 63, 64, 65, 127, 128, 129, 300])
def test_split_plain_run_boundaries_leave_the_quote_state_intact(pad: int) -> None:
    """lode-5lv5e: a run of plain bytes is appended up to 64 at a time; a special byte
    landing just before, on or after a chunk edge must still be seen by the chain."""
    text = "a" * pad + ";b'c;d'e;" + "a" * pad + '"x|y"|z'
    expected = "a" * pad + "\nb'c;d'e\n" + "a" * pad + '"x|y"\nz'
    assert _split(text) == expected


@pytest.mark.parametrize("pad", [1, 63, 64, 65])
def test_split_plain_run_stops_at_a_byte_of_every_other_chain_branch(pad: int) -> None:
    """lode-5lv5e: the run must end before any byte the chain acts on, wherever in a chunk
    that byte falls. One case per branch the boundary test above does not reach: `$(` and a
    backtick inside double quotes, the in-quote newline join, then three the scan must hand
    back unchanged -- a backslash escape, and a byte outside quotes that is not on the join's
    allowlist (ASCII, then non-ASCII), which must still abandon the join."""
    run = "a" * pad
    assert _split(f'"{run}$({run}`{run}"') == f'"{run}\n{run}\n{run}"'
    assert _split(f'"{run}\n{run}" {run}') == f'"{run} {run}" {run}'
    for unchanged in (
        f"{run}\\;{run}",
        f'{run}#{run} "x\ny"',
        f'{run}\N{LATIN SMALL LETTER E WITH ACUTE}{run} "x\ny"',
    ):
        assert _split(unchanged) == unchanged


# The scan refreshes its 1 KiB window once fewer than 66 bytes of it lie ahead: at offset 959
# (`;`, one byte a step) or 960 (`a`, 64 a step), then 958 or 960 bytes later. Each cluster
# covers one refresh and the last byte of the window before it (1023, then about 1982), where
# a lookahead would fall off a window refreshed too late. A third refresh runs the same code.
WINDOW_EDGES = sorted(
    {pad + shift for pad in (1024, 2048 - 66) for shift in range(-70, 4, 3)}
    | {1022, 1023, 1024, 1025}
)
WINDOW_TEXTS = (
    ";b'c;d'e;x",
    r'"x|y$(z`w`)"|q',
    r"\;a\\;b\'c;d",
    r'"$a$(b" $',
    "'a;b\nc' \"d;e\nf\" ;g",
)


@functools.cache
def _split_once(text: str) -> str:
    return _split(text)


@pytest.mark.parametrize("filler", ["a", ";"])
@pytest.mark.parametrize("pad", WINDOW_EDGES)
def test_split_reads_through_a_window_without_losing_a_byte_at_its_edge(
    filler: str, pad: int
) -> None:
    """lode-snn5v: the scan reads a 1 KiB window of the input, refreshed as it advances.
    Every special byte placed before, on and after a window edge, in each quote state,
    must be handled as it is mid-string: the lookahead after `$` and the byte after a
    backslash are the reads that cross an edge."""
    # `a` is read a plain run at a time and `;` one chain step at a time. Neither leaves a
    # quote open or abandons the join, so the output is the lead's own (each `;` a
    # newline) followed by the output for the text alone, which fits in one window.
    lead = filler * pad
    expected_lead = lead.replace(";", "\n")
    for text in WINDOW_TEXTS:
        assert _split(lead + text) == expected_lead + _split_once(text)


# The three edits that turn the library's segment-based join into the pre-lode-mvcj4 one, which
# recorded each join's offset and sliced the output once per join to undo it.
_OFFSET_JOIN_EDITS = (
    ("  local -a segs=()\n", '  local p prev=0 unjoined=""\n  local -a joins=()\n'),
    (
        '      segs+=("$out")\n      out=""\n',
        '      joins+=("${#out}")\n      out+=" "\n',
    ),
    (
        (
            "  if ((${#segs[@]} > 0)); then\n"
            '    local IFS=" "\n'
            '    [[ -n "$keep" || "$state" != "none" ]] && IFS=$\'\\n\'\n'
            '    out="${segs[*]}$IFS$out"\n'
            "  fi\n"
        ),
        (
            '  if ((${#joins[@]} > 0)) && [[ -n "$keep" || "$state" != "none" ]]; then\n'
            '    for p in "${joins[@]}"; do\n'
            "      unjoined+=\"${out:prev:p-prev}\"$'\\n'\n"
            "      prev=$((p + 1))\n"
            "    done\n"
            '    out="$unjoined${out:prev}"\n'
            "  fi\n"
        ),
    ),
)


def _offset_join_oracle(tmp_path: Path) -> Path:
    text = LIB.read_text()
    for new, old in _OFFSET_JOIN_EDITS:
        assert text.count(new) == 1, (
            f"library no longer contains the segment join edit {new!r}"
        )
        text = text.replace(new, old)
    oracle = tmp_path / "offset-join-oracle.sh"
    oracle.write_text(text)
    return oracle


# Quoted newlines before and after `keep` is set, with the join standing and undone, an
# unbalanced quote, empty segments, and a join at the very start and end of the input.
JOIN_FRAGMENTS = (
    '"a\nb"',
    "'x\ny\n'",
    '"',
    "'",
    "\n",
    '"\n\n"',
    "a;b",
    " $x",
    "`",
    "$(",
    "<<E",
    "plain",
    "\\\n",
    '"$a\n"',
    "\N{LATIN SMALL LETTER E WITH ACUTE}",
)


def _join_corpus() -> list[str]:
    import random

    rng = random.Random(4)
    texts = [
        '"\n',
        '"\n\n\n',
        '"\n"',
        "\n",
        '"a\n;b" "c\nd"',
        '"a\nb" ;x\nc',
        '"\n\n" `',
        '"a\nb"`',
    ]
    texts += [
        "".join(rng.choice(JOIN_FRAGMENTS) for _ in range(rng.randint(1, 12)))
        for _ in range(150)
    ]
    texts += [
        "".join(
            rng.choice("\"'\n\\$`;<# ax") for _ in range(rng.choice((8, 60, 400, 2500)))
        )
        for _ in range(100)
    ]
    return texts


@pytest.mark.parametrize("locale", ["C", "C.UTF-8"])
def test_split_segment_join_matches_the_offset_join_byte_for_byte(
    tmp_path: Path, locale: str
) -> None:
    """lode-mvcj4: recording a join as an output segment, rejoined at the end with a space or a
    newline, must give the bytes the offset-and-slice undo gave -- a boundary that drops or
    repeats a byte is a false ALLOW."""
    oracle = _offset_join_oracle(tmp_path)
    texts = _join_corpus()
    # One shell per library walks the whole corpus, NUL-separated, so a case costs a call and
    # not a process.
    script = (
        'source "$1"; shift; for t in "$@"; do _split_unquoted "$t"; printf "\\0"; done'
    )

    def run(lib: Path) -> list[bytes]:
        result = subprocess.run(
            ["bash", "-c", script, "_", str(lib), *texts],
            capture_output=True,
            env={**os_env(), "LC_ALL": locale},
            timeout=300,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout.split(b"\0")[:-1]

    got, want = run(LIB), run(oracle)
    assert len(got) == len(want) == len(texts)
    for text, g, w in zip(texts, got, want, strict=True):
        assert g == w, (text, g, w)
    # The corpus must reach both outcomes, or the comparison proves nothing.
    assert got[texts.index('"a\nb"`')] == b'"a\nb"\n'
    assert got[texts.index('"a\n;b" "c\nd"')] == b'"a ;b" "c d"'
