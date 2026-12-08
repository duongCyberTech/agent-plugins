#!/usr/bin/env python3
"""Run a task's tests, lint and other checks the way the task-resolver playbooks require.

    python3 checks.py baseline --store <dir> --test-cmd '<cmd> {file}' --test-file <f> [--test-file <f> …]
                               [--check '<name>=<cmd>' …]
    python3 checks.py compare  --store <dir> [--only <name> …] [--test-file <f> …] [--check '<name>=<cmd>' …]
    python3 checks.py show     --store <dir>

The rules it packages (references/environment.md):
  * every command comes from the caller, who takes it from the project profile. Nothing is built in;
  * checks run one at a time, never in parallel, and a second run against the same store is refused;
  * `baseline` records what already fails before the first edit, so "pre-existing" is a fact;
  * `compare` re-runs the recorded checks (plus any new ones) and judges them against the baseline:
    a check that passed must still pass, and a check that already failed must show no new offence;
  * output is saved with secrets redacted, and a markdown table is printed for the implementation log.

`--test-cmd` holds `{file}` where the test file goes (appended when absent). `--check` adds any other
command under a name: `--check 'lint=npx eslint src/a.ts src/b.ts' --check 'typecheck=npx tsc --noEmit'`.
`<dir>` is normally `.claude/workflows/workspace/implementation/checks`.

Exit code: 0 nothing new is failing · 1 a regression, a new offence or a failing new check · 2 usage error.
Python 3.8+, standard library only.
"""
import argparse
import collections
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_TIMEOUT = 900
# Lines that name an offence: `path.ext:12`, `path.ext(12,3)`, or a runner's failure marker.
ISSUE = re.compile(
    r"[\w./\\@-]+\.\w+:\d+"
    r"|[\w./\\@-]+\.\w+\(\d+(?:,\d+)?\)"
    r"|^\s*(?:FAIL(?:ED)?|ERROR|--- FAIL|not ok|✗|✖|×)\b",
    re.I,
)
SECRET = re.compile(
    r"(?i)\b([\w-]*(?:token|secret|passw(?:or)?d|api[_-]?key|authorization|cookie)[\w-]*)(\s*[=:]\s*)(\"[^\"]*\"|'[^']*'|\S+)"
)
URL_CREDENTIALS = re.compile(r"(\w+://)[^/\s:@]+:[^/\s@]+@")


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def redact(text):
    text = SECRET.sub(lambda m: f"{m.group(1)}{m.group(2)}<redacted>", text)
    return URL_CREDENTIALS.sub(r"\1<redacted>@", text)


def issues(output):
    """Offence lines with positions and timings removed, so a shifted line number isn't a new offence."""
    found = []
    for line in output.splitlines():
        if ISSUE.search(line):
            line = re.sub(r"(?<=[:(,])\d+", "N", line.strip())
            line = re.sub(r"\b\d+(?:\.\d+)?\s?(?:ms|s|sec|seconds)\b", "T", line)
            found.append(line[:300])
    return found


def slug(name):
    return re.sub(r"[^\w.-]+", "-", name).strip("-")[:80] or "check"


def run_one(name, cmd, cwd, timeout, log_dir, label):
    started = time.time()
    proc = subprocess.Popen(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace", start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=timeout)
        code, timed_out = proc.returncode, False
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGTERM)  # the whole group, so a wedged child doesn't linger
        try:
            out, _ = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            out, _ = proc.communicate()
        code, timed_out = 124, True
        out += f"\n[checks.py] timed out after {timeout}s; look for leftover processes or locks before re-running\n"
    out = redact(out)
    log = log_dir / f"{label}-{slug(name)}.log"
    log.write_text(f"$ {redact(cmd)}\n{out}\n[exit {code}]\n", encoding="utf-8")
    tail = [l.strip() for l in out.splitlines() if l.strip()]
    return {
        "name": name, "cmd": redact(cmd), "rerunnable": redact(cmd) == cmd, "exit": code, "timed_out": timed_out,
        "seconds": round(time.time() - started, 1), "issues": issues(out),
        "result_line": tail[-1][:200] if tail else "", "log": str(log.relative_to(log_dir.parent)),
    }


class Lock:
    """One run per store at a time: stacked runs have wedged dev environments before."""

    def __init__(self, store):
        self.path = store / ".lock"

    def __enter__(self):
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            pid = self.path.read_text().strip()
            alive = pid.isdigit() and _alive(int(pid))
            if alive:
                die(f"another checks.py run (pid {pid}) is using this store; wait for it. One run at a time.")
            self.path.unlink()  # stale lock from a killed run
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return self

    def __exit__(self, *exc):
        self.path.unlink(missing_ok=True)


def _alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def collect(args, previous=None):
    """Ordered {name: cmd} from the flags, on top of the checks a baseline recorded."""
    checks = collections.OrderedDict()
    test_cmd = args.test_cmd or (previous or {}).get("test_cmd")
    for c in (previous or {}).get("checks", []):
        # A command that held a secret was stored redacted, so it can't be run again from the store.
        checks[c["name"]] = c["cmd"] if c.get("rerunnable", True) else None
    if args.test_file and not test_cmd:
        die("--test-file needs --test-cmd (the profile's 'Test, one file' command)")
    for f in args.test_file or []:
        q = shlex.quote(f)
        checks[f"test:{f}"] = test_cmd.replace("{file}", q) if "{file}" in test_cmd else f"{test_cmd} {q}"
    for spec in args.check or []:
        name, sep, cmd = spec.partition("=")
        if not sep or not name.strip() or not cmd.strip():
            die(f"--check takes '<name>=<command>', got {spec!r}")
        checks[name.strip()] = cmd.strip()
    return checks, test_cmd


def need_commands(checks):
    lost = [n for n, c in checks.items() if c is None]
    if lost:
        die("these baseline commands held a secret and were stored redacted, so pass them again "
            "(--check '<name>=<command>', or --test-cmd with --test-file): " + ", ".join(lost))


def shape(log):
    """A log's lines with every number flattened, to tell 'the same failure' from 'a different one'."""
    try:
        lines = log.read_text(encoding="utf-8").splitlines()[1:]
    except OSError:
        return None
    return collections.Counter(re.sub(r"\d+(?:\.\d+)?", "N", l.strip()) for l in lines if l.strip())


def judge(now, base, store):
    """Verdict for one check against its baseline entry (None when the check is new)."""
    if base is None:
        return ("new, passing", True) if now["exit"] == 0 else ("NEW CHECK FAILS", False)
    if now["exit"] == 0:
        return ("fixed (failed at baseline)", True) if base["exit"] else ("pass", True)
    if base["exit"] == 0:
        return ("REGRESSION (passed at baseline)", False)
    extra = collections.Counter(now["issues"]) - collections.Counter(base["issues"])
    if extra:
        now["new_issues"] = sorted(extra.elements())
        return (f"NEW OFFENCES: {sum(extra.values())}", False)
    if not now["issues"] and not base["issues"]:
        # No offence lines could be parsed on either side: fall back to comparing the whole output.
        before, after = shape(store / base["log"]), shape(store / now["log"])
        if before is None or before != after:
            return ("UNCLEAR: failed before and now, output differs, no offence lines parsed. Read both logs", False)
    return ("pre-existing failure, nothing new", True)


def table(rows, with_baseline):
    head = "| Check | Baseline | Now | Verdict | Log |" if with_baseline else "| Check | Result | Offences | Log |"
    print(head)
    print("|---|---|---|---|---|" if with_baseline else "|---|---|---|---|")
    for r in rows:
        state = lambda e: "—" if e is None else ("pass" if e["exit"] == 0 else f"fail (exit {e['exit']}, {len(e['issues'])} offences)")
        if with_baseline:
            print(f"| `{r['now']['name']}` | {state(r['base'])} | {state(r['now'])} | {r['verdict']} | `{r['now']['log']}` |")
        else:
            n = r["now"]
            print(f"| `{n['name']}` | {state(n)} | {len(n['issues'])} | `{n['log']}` |")


def cmd_baseline(args):
    store = Path(args.store)
    target = store / "baseline.json"
    if target.exists() and not args.force:
        die(f"{target} exists. A baseline is taken once, before the first edit; use `compare`, or --force to retake it.")
    checks, test_cmd = collect(args)
    if not checks:
        die("nothing to run: give --test-file and/or --check")
    need_commands(checks)
    (store / "logs").mkdir(parents=True, exist_ok=True)
    with Lock(store):
        results = [run_one(n, c, args.cwd, args.timeout, store / "logs", "baseline") for n, c in checks.items()]
    kept = test_cmd if test_cmd and redact(test_cmd) == test_cmd else None  # never store a secret
    target.write_text(json.dumps({"taken": time.strftime("%Y-%m-%d %H:%M:%S"), "test_cmd": kept, "checks": results},
                                 indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    table([{"now": r} for r in results], with_baseline=False)
    failing = sum(1 for r in results if r["exit"])
    print(f"\nBASELINE  {len(results)} checks, {failing} already failing → {target}")
    return 0


def cmd_compare(args):
    store = Path(args.store)
    target = store / "baseline.json"
    if not target.exists():
        die(f"no baseline at {target}; run `baseline` first (before the first edit)")
    base = json.loads(target.read_text(encoding="utf-8"))
    checks, _ = collect(args, base)
    if args.only:
        unknown = [n for n in args.only if n not in checks]
        if unknown:
            die(f"--only: unknown check(s) {', '.join(unknown)}. Known: {', '.join(checks)}")
        checks = collections.OrderedDict((n, checks[n]) for n in args.only)
    need_commands(checks)
    by_name = {c["name"]: c for c in base["checks"]}
    with Lock(store):
        results = [run_one(n, c, args.cwd, args.timeout, store / "logs", "latest") for n, c in checks.items()]
    rows, ok = [], True
    for r in results:
        verdict, fine = judge(r, by_name.get(r["name"]), store)
        ok = ok and fine
        rows.append({"now": r, "base": by_name.get(r["name"]), "verdict": verdict})
    (store / "latest.json").write_text(
        json.dumps({"taken": time.strftime("%Y-%m-%d %H:%M:%S"), "baseline": base["taken"], "ok": ok,
                    "checks": [dict(r["now"], verdict=r["verdict"]) for r in rows]}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    table(rows, with_baseline=True)
    for r in rows:
        for line in r["now"].get("new_issues", [])[:20]:
            print(f"NEW       {r['now']['name']}: {line}")
    print(f"\n{'CHECKS-OK   nothing new is failing' if ok else 'CHECKS-FAIL something new is failing'}"
          f" ({len(rows)} checks, baseline of {base['taken']})")
    return 0 if ok else 1


def cmd_show(args):
    store = Path(args.store)
    for name in ("baseline.json", "latest.json"):
        f = store / name
        if not f.exists():
            print(f"{name}: none")
            continue
        data = json.loads(f.read_text(encoding="utf-8"))
        failing = [c["name"] for c in data["checks"] if c["exit"]]
        print(f"{name}: {data['taken']}, {len(data['checks'])} checks, {len(failing)} failing"
              + (f" ({', '.join(failing)})" if failing else ""))
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="mode", required=True)
    for mode in ("baseline", "compare"):
        s = sub.add_parser(mode)
        s.add_argument("--store", required=True, help="folder for baseline.json, latest.json and logs/")
        s.add_argument("--test-cmd", help="the profile's single-file test command; {file} marks where the file goes")
        s.add_argument("--test-file", action="append", help="a test file to run on its own (repeatable)")
        s.add_argument("--check", action="append", help="'<name>=<command>' for lint, type check, build… (repeatable)")
        s.add_argument("--cwd", default=".", help="where the commands run (default: the current folder)")
        s.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help=f"seconds per check (default {DEFAULT_TIMEOUT})")
    sub.choices["baseline"].add_argument("--force", action="store_true", help="retake an existing baseline")
    sub.choices["compare"].add_argument("--only", action="append", help="run just this recorded check (repeatable)")
    sub.add_parser("show").add_argument("--store", required=True)
    args = p.parse_args()
    sys.exit({"baseline": cmd_baseline, "compare": cmd_compare, "show": cmd_show}[args.mode](args))


if __name__ == "__main__":
    main()
