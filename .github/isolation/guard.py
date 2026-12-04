#!/usr/bin/env python3
"""Isolation guard (isolation-guard/0.1): the halves of the isolation scan that run away from the owner's MacBook.

RP-1 of amendment A-18 (BS-48, A-17 PM-23). The owner's markers never leave his MacBook, so the scan is cut in three:

  ci            The CI half, on every organisation repository. Needs no marker: it fails on a committed markers file
                with real terms, on a committed `*.local.json` (the git-ignored private names files), on a committed
                copy of the owner's ledger of sides or map of stores, and on the synthetic canary
                (canary.markers.json) anywhere but its own file. The canary proves the scan runs where it is wired.
  hook          The pre-push half, on a person's own machine with HIS markers (~/.config/fabric-isolation/
                markers.local.json, mode 600): what a push adds is matched against his sides and the canary, per
                hunk and per name: matches on the + lines minus those on the paired - lines, so a name kept in a
                modified line is not counted again (request 441da5a0). Fails closed when he has no markers yet.
                The `allow` of a side holds plain strings (allowed everywhere); its `allow_scoped` holds objects
                {text, paths, repos, why}: the text is allowed only in files matching `paths` (fnmatch) of the
                `repos` named (CEO decision 03.12, request 187350df); without a matching path it never applies.
  (RP-3)        The marker half with the owner's markers runs on his MacBook (isolation_scan.py), not here.

Doors for the second founder's onboarding step (and anyone's):
  markers-add   types his markers once, from stdin, into the markers file (mode 600); prints counts only
  install-hooks writes the pre-push hook into every local clone of an organisation repository, chaining what was there
  self-test     a real `git push` to a throwaway local remote: the canary must be refused, a clean push must pass
  rollout       writes the vendored copy (this file, the canary, the workflow) into another repository's checkout
  paths         every outbound path of the estate (outbound-paths.json beside this file): its scanner, its mode and a
                fresh canary; exit 0 only when no path is open and every canary is ok (709 step 12.5)

Nothing here prints a matched text, a marker or a term: counts, sides and paths only. Standard library only, so the
same file is vendored into every organisation repository and runs on a stock CI runner.

Exit codes: 0 clean, 1 findings (or a hook that must block), 2 settings missing or invalid.
"""
from __future__ import annotations

import argparse
import fnmatch
import getpass
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CANARY = HERE / "canary.markers.json"
DEFAULT_MARKERS = Path(os.path.expanduser("~/.config/fabric-isolation/markers.local.json"))
HOOK_MARK = "# passioncode-isolation-guard"
IP_GATE_MARK = "# passioncode-ip-gate"
CHAINED = "pre-push.before-isolation"
MAX_BYTES = 4_000_000
LEDGER_SCHEMAS = ("isolation-shares/", "memory-stores/isolation/")


class ConfigError(ValueError):
    """A canary, markers or option that cannot be used."""


# ------------------------------------------------------------------ markers


def real_terms(spec: dict) -> list[str]:
    """Terms that are not a `<placeholder>` of an example file."""
    return [t for t in spec.get("terms", []) if isinstance(t, str) and t and not t.startswith("<")]


# The same word rule as isolation_scan.term_pattern (kept identical: test_matcher_matches_isolation_scan_engine).
WORD_CHAR = "0-9A-Za-zА-Яа-яЁё"


def term_pattern(term: str) -> str:
    body = re.escape(term)
    if re.match(f"[{WORD_CHAR}]", term):
        body = f"(?:(?<![{WORD_CHAR}])|(?=(?-i:[A-ZА-ЯЁ])))" + body
    if re.search(r"[A-Za-z]$", term):
        body += "(?-i:(?![a-z]))"
    return body


def compile_markers(markers: dict) -> dict[str, re.Pattern]:
    """One case-insensitive pattern per side, longest term first: the same engine as isolation_scan.py."""
    out = {}
    for side, spec in markers.get("isolated", {}).items():
        terms = real_terms(spec)
        if not terms:
            continue
        out[side] = re.compile("|".join(term_pattern(t) for t in sorted(terms, key=len, reverse=True)), re.I)
    return out


def scoped_allow_applies(entry: dict, path: str | None, repo: str | None) -> bool:
    """A scoped allow ({text, paths, repos, why}) applies only to a file whose path matches one of `paths` (fnmatch;
    `*` crosses `/`) in a repository named in `repos` (owner/name, case folded), when `repos` is given. Without a path
    (a caller that judges text, not a file) or without `paths` it never applies: it fails closed."""
    globs = [g for g in entry.get("paths") or [] if isinstance(g, str) and g]
    if path is None or not globs or not any(fnmatch.fnmatchcase(path, g) for g in globs):
        return False
    repos = [str(r).lower() for r in entry.get("repos") or []]
    return not repos or (repo or "").lower() in repos


def allow_patterns(markers: dict, side: str, path: str | None = None, repo: str | None = None) -> list[re.Pattern]:
    """A side's allows: every plain string, and each scoped allow whose path and repository match (CEO decision of
    2026-12-03 on a request of the platform: an infrastructure name kept in one folder of one repository, nowhere
    else)."""
    spec = markers.get("isolated", {}).get(side, {})
    out = [re.compile(re.escape(a), re.I) for a in spec.get("allow", []) if isinstance(a, str) and a]
    # Scoped allows live under their own key, so every older reader of `allow` (installed copies of this file and of
    # isolation_scan.py, which expect strings) never meets an object (an object in `allow` broke them, 03.12).
    for a in spec.get("allow_scoped", []):
        if isinstance(a, dict) and isinstance(a.get("text"), str) and a["text"] and scoped_allow_applies(a, path, repo):
            out.append(re.compile(re.escape(a["text"]), re.I))
    return out


def load_json(path: Path) -> dict:
    with Path(path).open(encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ConfigError(f"{Path(path).name}: not a JSON object")
    return data


def load_canary(path: Path) -> dict:
    """The canary file holds exactly one side, `canary`, with at least one term; anything else is refused, so a real
    marker can never ride in under the canary's name."""
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"canary unreadable: {exc.__class__.__name__}") from exc
    isolated = data.get("isolated", {})
    if list(isolated) != ["canary"] or not real_terms(isolated["canary"]):
        raise ConfigError("canary file must hold exactly one side, canary, with a term")
    return isolated


def load_markers(path: Path) -> dict:
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"markers unreadable: {exc.__class__.__name__}") from exc
    if not compile_markers(data):
        raise ConfigError("markers file holds no real term")
    return data


def count(text: str, pat: re.Pattern, allows: list[re.Pattern]) -> int:
    for a in allows:
        text = a.sub(" ", text)
    return len(pat.findall(text))


# ------------------------------------------------------------------ git


def git(*args: str, cwd: str | Path | None = None, input: str | None = None) -> str:
    # errors="replace": git cuts a combined-diff hunk header at a byte count, often inside a UTF-8 character
    # (board finding 799d4db7); strict decoding crashed the hook and refused the push.
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                         errors="replace", input=input)
    if out.returncode != 0:
        raise ConfigError(f"git {args[0]} failed: {out.stderr.strip()[:200]}")
    return out.stdout


def tracked_files(root: Path) -> list[str]:
    return [p for p in git("ls-files", "-z", cwd=root).split("\0") if p]


def read_text(path: Path) -> str | None:
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
            return None
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\0" in raw[:8192]:
        return None
    return raw.decode("utf-8", errors="ignore")


# ------------------------------------------------------------------ ci


LEDGER_FIXTURES = ".github/isolation/ledger-fixtures.sha256"


def ledger_fixtures(root: Path) -> dict:
    """Synthetic fixtures a repository may commit (a contract's own tests), each allowed by the SHA-256 of its exact
    text: `<sha256>  <path>` per line in .github/isolation/ledger-fixtures.sha256. A listed file passes the
    owner-ledger, markers-file and local-file checks (a tool that reads `<name>.<host>.json` with the host `local`
    keeps that name in its fixture, 35abc6c6); the canary check still reads it. A changed file, or one not listed, is
    a finding again."""
    f = root / LEDGER_FIXTURES
    out = {}
    if f.is_file():
        for line in f.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) == 2 and len(parts[0]) == 64 and not line.startswith("#"):
                out[parts[1]] = parts[0].lower()
    return out


def ci_findings(root: Path, canary_path: Path) -> list[dict]:
    canary = {"isolated": load_canary(canary_path)}
    pats = compile_markers(canary)
    try:
        canary_rel = str(canary_path.resolve().relative_to(root.resolve()))
    except ValueError:
        canary_rel = None
    findings = []
    fixtures = ledger_fixtures(root)
    for rel in tracked_files(root):
        if rel == canary_rel:
            continue
        name = rel.rsplit("/", 1)[-1]
        text = read_text(root / rel)
        listed = text is not None and fixtures.get(rel) == hashlib.sha256(text.encode("utf-8")).hexdigest()
        if name.endswith(".local.json") and not listed:
            findings.append({"check": "local-file", "path": rel, "hits": 1})
            continue
        if text is None:
            continue
        for side, pat in pats.items():
            hits = count(text, pat, allow_patterns(canary, side))
            if hits:
                findings.append({"check": "canary", "path": rel, "hits": hits})
        if name.endswith(".json") and not name.endswith(".example.json"):
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                continue
            if not isinstance(data, dict):
                continue
            schema = str(data.get("schema", ""))
            if schema.startswith("isolation-markers/") or "isolated" in data and isinstance(data["isolated"], dict):
                sides = [s for s, spec in data.get("isolated", {}).items()
                         if isinstance(spec, dict) and real_terms(spec)]
                if sides and not listed:
                    findings.append({"check": "markers-file", "path": rel, "hits": len(sides)})
            elif schema.startswith(LEDGER_SCHEMAS):
                if listed:
                    continue  # a listed synthetic fixture of the schema itself, exact bytes only
                findings.append({"check": "owner-ledger", "path": rel, "hits": 1})
    return findings


CHECK_WHY = {
    "canary": "the synthetic canary outside its own file",
    "markers-file": "a committed markers file with real terms (markers live only on a person's machine)",
    "local-file": "a committed *.local.json (a git-ignored private names file)",
    "owner-ledger": "a committed copy of the owner's ledger of sides or map of stores",
}


def cmd_ci(args) -> int:
    root = Path(args.root).resolve()
    try:
        findings = ci_findings(root, Path(args.canary))
    except ConfigError as exc:
        print(f"isolation guard ci: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"schema": "isolation-guard-ci/0.1", "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"{f['check']}: {f['path']} ({f['hits']}): {CHECK_WHY[f['check']]}")
        print(f"isolation guard ci: {len(findings)} finding(s)" if findings else "isolation guard ci: clean")
    return 1 if findings else 0


# ------------------------------------------------------------------ pre-push hook


def diff_hunks(diff: str) -> list[tuple[str, list[str], list[str]]]:
    """(path, added lines, removed lines) per hunk of a `git show -U0` diff.

    File headers are read only between a `diff ` line and the first `@@` of the file: inside a hunk every line starts
    with ` `, `+`, `-` or `\\`, so an added line `++ x` (shown as `+++ x`) is content, never taken for a header.
    A combined diff of a merge (`@@@`) keeps the earlier rule, every line starting with `+` is added, and pairs no
    removed line with it, so a merge is judged on its added text alone."""
    out: list[tuple[str, list[str], list[str]]] = []
    path: str | None = None
    in_hunk = combined = False
    for line in diff.splitlines():
        if line.startswith("diff "):
            path, in_hunk = None, False
        elif line.startswith("@@"):
            in_hunk, combined = True, line.startswith("@@@")
            if path is not None:
                out.append((path, [], []))
        elif not in_hunk:
            if line.startswith("+++ "):
                target = line[4:]
                path = None if target == "/dev/null" else target[2:] if target.startswith("b/") else target
        elif path is not None and line[:1] == "+":
            out[-1][1].append(line[1:])
        elif path is not None and line[:1] == "-" and not combined:
            out[-1][2].append(line[1:])
    return out


def added_lines(diff: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for path, added, _ in diff_hunks(diff):
        out.setdefault(path, []).extend(added)
    return out


def found(text: str, pat: re.Pattern, allows: list[re.Pattern]) -> dict[str, int]:
    """Each matched name (case folded) with its number of matches; never printed."""
    for a in allows:
        text = a.sub(" ", text)
    out: dict[str, int] = {}
    for m in pat.finditer(text):
        k = m.group(0).casefold()
        out[k] = out.get(k, 0) + 1
    return out


def net_new(added: list[str], removed: list[str], pat: re.Pattern, allows: list[re.Pattern]) -> int:
    """Matches a hunk really adds: per name, its matches on the + lines minus those on the paired - lines (request
    441da5a0). A name kept in a modified line counts 0; a name added, swapped in or repeated still counts."""
    plus = found("\n".join(added), pat, allows)
    minus = found("\n".join(removed), pat, allows)
    return sum(max(0, n - minus.get(k, 0)) for k, n in plus.items())


def pushed_commits(stdin: str) -> list[str]:
    commits: list[str] = []
    for line in stdin.splitlines():
        parts = line.split()
        if len(parts) < 4 or set(parts[1]) == {"0"}:
            continue  # a malformed line or a deletion pushes no content
        local, remote = parts[1], parts[3]
        # Commits any remote-tracking ref already holds are on a server: they passed this guard when pushed, or came
        # from the server. A branch that merged main would otherwise rescan all of main (request bae4a6fc).
        since = [] if set(remote) == {"0"} else [f"^{remote}"]
        rng = git("rev-list", local, *since, "--not", "--remotes")
        commits += [c for c in rng.split() if c not in commits]
    return commits


def cmd_hook(args) -> int:
    try:
        canary = load_canary(Path(args.canary))
    except ConfigError as exc:
        print(f"isolation guard: {exc}; the push is blocked (fail closed).", file=sys.stderr)
        return 1
    try:
        markers = load_markers(Path(args.markers))
    except ConfigError as exc:
        me = Path(__file__).resolve()
        print(f"isolation guard: {exc} at {args.markers}; the push is blocked (fail closed).\n"
              f"  Type your markers once: python3 {me} markers-add --side personal", file=sys.stderr)
        return 1
    sides = dict(markers.get("isolated", {}))
    sides["canary"] = canary["canary"]
    merged = {"isolated": sides}
    pats = compile_markers(merged)
    try:
        repo = remote_owner_repo(git("remote", "get-url", "origin"))
    except ConfigError:
        repo = ""  # no origin: a scoped allow naming a repository does not apply
    try:
        commits = pushed_commits(sys.stdin.read())
        blocked = []
        for c in commits:
            diff = git("show", "--format=", "-U0", "--no-color", "--no-ext-diff", "--no-renames", c)
            hits_of: dict[tuple[str, str], int] = {}
            for path, added, removed in diff_hunks(diff):
                if path.rsplit("/", 1)[-1] == DEFAULT_CANARY.name:
                    continue  # the canary's own definition
                for side, pat in pats.items():
                    hits = net_new(added, removed, pat, allow_patterns(merged, side, path, repo))
                    if hits:
                        hits_of[(path, side)] = hits_of.get((path, side), 0) + hits
            blocked += [(c[:10], side, path, hits) for (path, side), hits in hits_of.items()]
    except ConfigError as exc:
        print(f"isolation guard: {exc}; the push is blocked (fail closed).", file=sys.stderr)
        return 1
    if not blocked:
        return 0
    print("isolation guard (pre-push): blocked. Text this push adds names a side that must not reach this "
          "repository (new matches, counts and paths only):", file=sys.stderr)
    for c, side, path, hits in blocked:
        print(f"  {c} {path}: {hits} match(es) of side {side}", file=sys.stderr)
    print("Remove those lines (rewrite the unpushed commits), then push again. Rule: knowledge/memory-isolation.md.",
          file=sys.stderr)
    return 1


# ------------------------------------------------------------------ markers door


def read_terms() -> list[str]:
    if sys.stdin.isatty():
        terms = []
        while True:
            t = getpass.getpass("marker (empty line ends): ").strip()
            if not t:
                return terms
            terms.append(t)
    return [t.strip() for t in sys.stdin.read().splitlines() if t.strip()]


def cmd_markers_add(args) -> int:
    side = args.side
    if side == "canary" or side.startswith("<") or not re.fullmatch(r"[\w.-]+", side):
        print("isolation guard: a side name is a plain word and never `canary`", file=sys.stderr)
        return 2
    path = Path(args.markers)
    try:
        data = load_json(path) if path.exists() else {"schema": "isolation-markers/0.1", "isolated": {}}
    except (OSError, json.JSONDecodeError, ConfigError):
        print(f"isolation guard: {path} exists and is not a markers file; nothing written", file=sys.stderr)
        return 2
    terms = read_terms()
    if not terms or any(t.startswith("<") for t in terms):
        print("isolation guard: no term given, or a `<placeholder>`; nothing written", file=sys.stderr)
        return 2
    spec = data.setdefault("isolated", {}).setdefault(side, {"terms": [], "allow": []})
    before = list(spec.get("terms", []))
    spec.setdefault("terms", [])
    for t in terms:
        if t not in spec["terms"]:
            spec["terms"].append(t)
    spec.setdefault("allow", [])
    path.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.chmod(path, 0o600)
    print(f"side {side}: {len(spec['terms'])} terms ({len(spec['terms']) - len(before)} new); file {path} mode 600")
    return 0


# ------------------------------------------------------------------ installer

HOOK_SCRIPT = """#!/bin/sh
{mark} (installed by tools/isolation/guard.py install-hooks; knowledge/memory-isolation.md)
# Fails closed: without the guard or the markers a push to an organisation repository does not go.
guard="{guard}"
if [ ! -f "$guard" ]; then
  echo "isolation guard: missing on this machine ($guard); the push is blocked." >&2
  exit 1
fi
input=$(mktemp)
trap 'rm -f "$input"' EXIT
cat > "$input"
python3 "$guard" hook pre-push < "$input" || exit 1
chained="$(dirname "$0")/{chained}"
if [ -x "$chained" ]; then
  "$chained" "$@" < "$input" || exit $?
fi
exit 0
"""


# Our forges: GitHub and, since 2026-12-02, the organisation's self-hosted forge, reached over loopback (127.0.0.1 or
# localhost) on any port, as an ssh remote `ssh://git@<loopback>:<port>/<owner>/<repo>.git`. A clone whose origin moved
# to that forge is still the same organisation's clone and keeps its pre-push guard.
FORGE_REMOTE = re.compile(r"(?:github\.com|127\.0\.0\.1(?::\d+)?|localhost(?::\d+)?)[:/]([^/]+/[^/]+?)(\.git)?/?$")


def remote_owner_repo(url: str) -> str:
    m = FORGE_REMOTE.search(url.strip())
    return m.group(1).lower() if m else ""


def hooks_dir_of(repo: Path) -> tuple[Path, bool]:
    """(the hooks folder, whether it is inside the git directory and so never committed)."""
    hooks = Path(git("rev-parse", "--git-path", "hooks", cwd=repo).strip())
    hooks = hooks if hooks.is_absolute() else repo / hooks
    gitdir = Path(git("rev-parse", "--git-common-dir", cwd=repo).strip())
    gitdir = gitdir if gitdir.is_absolute() else repo / gitdir
    return hooks, hooks.resolve().is_relative_to(gitdir.resolve())


def is_ours(path: Path) -> bool:
    return path.exists() and HOOK_MARK in path.read_text(encoding="utf-8", errors="replace")


def install_into(repo: Path, guard_path: Path) -> str:
    """Write our pre-push into one clone. Our hook takes the `pre-push` slot, or, where the IP gate's hook holds it,
    the slot the IP gate chains (`pre-push.before-ip-gate`), so both run and neither checker flags the other. What
    held our slot before is kept as `pre-push.before-isolation` and run after us."""
    hooks, inside = hooks_dir_of(repo)
    if not inside:
        return "skipped"
    hooks.mkdir(parents=True, exist_ok=True)
    first = hooks / "pre-push"
    slot = hooks / "pre-push.before-ip-gate" if first.exists() and IP_GATE_MARK in first.read_text(
        encoding="utf-8", errors="replace") else first
    if slot.exists() and not is_ours(slot):
        chained = hooks / CHAINED
        if chained.exists():
            raise ConfigError(f"{repo.name}: both {slot.name} and {CHAINED} exist; resolve by hand")
        slot.rename(chained)
    slot.write_text(HOOK_SCRIPT.format(mark=HOOK_MARK, guard=str(guard_path), chained=CHAINED), encoding="utf-8")
    slot.chmod(0o755)
    return "installed"


def installed_in(repo: Path) -> bool:
    hooks, _ = hooks_dir_of(repo)
    return is_ours(hooks / "pre-push") or is_ours(hooks / "pre-push.before-ip-gate")


def org_clones(root: Path, orgs: list[str]) -> list[tuple[Path, str]]:
    out = []
    for gitdir in sorted(root.glob("*/.git")):
        repo = gitdir.parent
        try:
            name = remote_owner_repo(git("remote", "get-url", "origin", cwd=repo))
        except ConfigError:
            continue
        if name.split("/")[0] in {o.lower() for o in orgs}:
            out.append((repo, name))
    return out


# A clone whose core.hooksPath is a tracked folder of its work tree: our hook cannot be written there (it would be
# committed). As the IP gate does (tools/ipgate, wrap_tracked_hooks), the guard goes into <common git dir>/isolation-hooks
# with a forwarder for every other hook name to the tracked folder, resolved in the work tree it runs in, and the wrapper
# is named in <git dir>/isolation-hooks.config,
# included at the end of the clone's config so it wins over the clone's own core.hooksPath line, which stays as it is
# (a project's setup may rewrite it). A clone the IP gate wrapped already has its hooks inside the git dir and takes the
# ordinary install (the IP gate's slot). If the IP gate wraps a clone after us, its include comes later and wins: then
# --check reads its folder, names the clone missing, and install-hooks puts the guard into its slot.
WRAP_DIR = "isolation-hooks"
WRAP_CONFIG = "isolation-hooks.config"
FORWARDED_HOOKS = ("applypatch-msg", "pre-applypatch", "post-applypatch", "pre-commit", "pre-merge-commit",
                   "prepare-commit-msg", "commit-msg", "post-commit", "pre-rebase", "post-checkout", "post-merge",
                   "pre-push", "pre-receive", "update", "proc-receive", "post-receive", "post-update",
                   "reference-transaction", "push-to-checkout", "pre-auto-gc", "post-rewrite", "sendemail-validate",
                   "post-index-change")
FORWARD_SCRIPT = """#!/bin/sh
{mark} forwarder (installed by tools/isolation/guard.py install-hooks): runs the clone's tracked hook
tracked="{tracked}"
case "$tracked" in /*) ;; *) tracked="$(git rev-parse --show-toplevel)/$tracked" ;; esac
hook="$tracked/{which}"
if [ -x "$hook" ]; then
  exec "$hook" "$@"
fi
exit 0
"""


def local_hooks_path(repo: Path) -> str:
    """The clone's own core.hooksPath line (its local config, includes not followed)."""
    try:
        return git("config", "--local", "--no-includes", "--get", "core.hooksPath", cwd=repo).strip()
    except ConfigError:
        return ""


def wrap_tracked_hooks(repo: Path, guard_path: Path) -> Path:
    """Write the guard and the forwarders into <common git dir>/isolation-hooks and include the wrapper's config at the
    end of the clone's config. Raises ConfigError when the tracked folder cannot be read or the include does not win."""
    tracked = local_hooks_path(repo)
    if not tracked or Path(tracked).name == WRAP_DIR:
        raise ConfigError(f"{repo.name}: the tracked hooks folder cannot be read (core.hooksPath {tracked!r})")
    gitdir = Path(git("rev-parse", "--git-common-dir", cwd=repo).strip())
    gitdir = gitdir if gitdir.is_absolute() else repo / gitdir
    wrap = gitdir / WRAP_DIR
    wrap.mkdir(parents=True, exist_ok=True)
    for which in FORWARDED_HOOKS:
        target = wrap / (CHAINED if which == "pre-push" else which)
        target.write_text(FORWARD_SCRIPT.format(mark=HOOK_MARK, tracked=tracked, which=which), encoding="utf-8")
        target.chmod(0o755)
    hook = wrap / "pre-push"
    hook.write_text(HOOK_SCRIPT.format(mark=HOOK_MARK, guard=str(guard_path), chained=CHAINED), encoding="utf-8")
    hook.chmod(0o755)
    config = gitdir / WRAP_CONFIG
    config.write_text(f"# {HOOK_MARK[2:]}: install-hooks; the clone's own core.hooksPath stays in its config\n"
                      f"[core]\n\thooksPath = {wrap}\n", encoding="utf-8")
    try:
        includes = git("config", "--local", "--get-all", "include.path", cwd=repo).split("\n")
    except ConfigError:
        includes = []
    if str(config) not in includes:
        git("config", "--local", "--add", "include.path", str(config), cwd=repo)
    if Path(git("config", "--get", "core.hooksPath", cwd=repo).strip()) != wrap:
        raise ConfigError(f"{repo.name}: core.hooksPath does not read the wrapper after the include (an earlier "
                          f"include of the clone's config wins)")
    return wrap


def cmd_install_hooks(args) -> int:
    root = Path(os.path.expanduser(args.root))
    guard_path = Path(__file__).resolve()
    clones = org_clones(root, args.org)
    missing, done, skipped = [], [], []
    for repo, name in clones:
        _, inside = hooks_dir_of(repo)
        if args.check:
            if not inside:
                missing.append(f"{name} (hooks live in the tracked folder {local_hooks_path(repo) or '?'}; "
                               f"install-hooks wraps it)")
            elif not installed_in(repo):
                missing.append(name)
            continue
        if not inside:
            try:
                wrap_tracked_hooks(repo, guard_path)
            except ConfigError as exc:
                skipped.append(f"{name}: {exc}")
                continue
            done.append(f"{name} (wrapping the tracked {local_hooks_path(repo)})")
            continue
        install_into(repo, guard_path)
        done.append(name)
    for s in skipped:
        print(f"skipped: {s}")
    markers_ok = True
    try:
        load_markers(Path(args.markers))
    except ConfigError as exc:
        markers_ok = False
        print(f"markers: {exc} ({args.markers}); run markers-add")
    if args.check:
        for m in missing:
            print(f"missing: {m}")
        if not clones:
            print(f"no clone of {', '.join(args.org)} under {root}")
        ok = not missing and not skipped and markers_ok and bool(clones)
        print("every organisation clone has the pre-push guard" if ok else "the pre-push guard is not complete")
        return 0 if ok else 1
    for d in done:
        print(f"installed: {d}")
    if not clones:
        print(f"no clone of {', '.join(args.org)} under {root}")
    return 0


# ------------------------------------------------------------------ self-test


def cmd_self_test(args) -> int:
    """A real push to a throwaway local remote, through the installed hook: the canary must be refused, a clean
    commit must go. Proves the installer, the wrapper, the guard and the markers file on this machine."""
    try:
        markers = load_markers(Path(args.markers))
        sides = len(compile_markers(markers))
    except ConfigError:
        sides = 0
    canary_term = real_terms(load_canary(Path(args.canary))["canary"])[0]
    with tempfile.TemporaryDirectory(prefix="isolation-guard-selftest-") as tmp:
        tmp = Path(tmp)
        remote, work = tmp / "remote.git", tmp / "work"
        git("init", "-q", "--bare", str(remote))
        git("init", "-q", "-b", "main", str(work))
        for k, v in (("user.email", "selftest@example.invalid"), ("user.name", "selftest"),
                     ("commit.gpgsign", "false")):
            git("config", k, v, cwd=work)
        git("remote", "add", "origin", str(remote), cwd=work)
        install_into(work, Path(__file__).resolve())
        env_markers = args.markers
        if not sides:
            # No personal markers yet: prove the wiring with a synthetic side so the hook does not fail closed.
            env_markers = str(tmp / "synthetic.json")
            Path(env_markers).write_text(json.dumps({"isolated": {"selftest": {"terms": ["selftest-only-term"]}}}))
        env = dict(os.environ, ISOLATION_MARKERS=env_markers)

        def push() -> int:
            return subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=work, env=env,
                                  capture_output=True, text=True).returncode

        (work / "clean.md").write_text("a clean line\n")
        git("add", "clean.md", cwd=work)
        git("commit", "-q", "-m", "clean", cwd=work)
        clean = push()
        (work / "planted.md").write_text(f"planted {canary_term}\n")
        git("add", "planted.md", cwd=work)
        git("commit", "-q", "-m", "canary", cwd=work)
        planted = push()
    print(f"clean push: {'passed' if clean == 0 else 'REFUSED'}")
    print(f"canary push: {'blocked' if planted != 0 else 'WENT THROUGH'}")
    print(f"personal markers: {sides} side(s)" if sides else
          f"personal markers: none at {args.markers}; type them once with markers-add")
    return 0 if clean == 0 and planted != 0 and sides else 1


# ------------------------------------------------------------------ rollout

WORKFLOW = """# The CI half of the isolation scan (RP-1, BS-48; knowledge/memory-isolation.md). Written by
# tools/isolation/guard.py rollout in passioncode-ai/fabric-workspace; edit it there, never here.
# It needs no marker: the owner's markers never leave his MacBook, where RP-3 runs the marker half.
# When: every pull request (its gate), every merge to main or master (one light status each) and by hand. No run on a push to
# another branch: its pull request runs it. The complete suite runs nightly, never here (the CI policy of 2026-09-25).
# One group per branch, never cancelling the running scan: at most one running and one waiting.
name: isolation scan
on:
  push:
    branches: [main, master]
  pull_request:
  workflow_dispatch:
concurrency:
  group: isolation-scan-${{{{ github.event_name }}}}-${{{{ github.head_ref || github.ref }}}}
  cancel-in-progress: false
permissions:
  contents: read
jobs:
  isolation-scan:
    runs-on: {runs_on}
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v4
      - run: python3 {script} ci --canary {canary}
{tests}"""


# The runner label the scan asks for: a light runner process (capacity 1, 1 GiB) that takes short checks, so they do
# not queue behind heavy builds (CEO, 2026-12-03). Every side's runners carry the same label. On it a large
# repository's checkout alone takes 5 to 10 minutes, so the job has 20 (a 5-minute limit cut the scan off, 03.12).
RUNS_ON = "linux-light"


def workflow_yaml(script: str, canary: str, tests: str | None = None, runs_on: str = RUNS_ON) -> str:
    extra = f"      - run: python3 -m unittest discover -s {tests} -p 'test_guard.py'\n" if tests else ""
    return WORKFLOW.format(script=script, canary=canary, tests=extra, runs_on=runs_on)


def cmd_rollout(args) -> int:
    out = Path(args.out)
    dest = out / ".github" / "isolation"
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(__file__).resolve(), dest / "guard.py")
    shutil.copyfile(Path(args.canary), dest / "canary.markers.json")
    wf = out / ".github" / "workflows" / "isolation-scan.yml"
    wf.parent.mkdir(parents=True, exist_ok=True)
    wf.write_text(workflow_yaml(".github/isolation/guard.py", ".github/isolation/canary.markers.json"),
                  encoding="utf-8")
    print(f"written: {wf.relative_to(out)}, {(dest / 'guard.py').relative_to(out)}, "
          f"{(dest / 'canary.markers.json').relative_to(out)}")
    return 0


# ------------------------------------------------------------------ main


# ---- paths (709 step 12.5): every outbound path, its scanner and a fresh canary -------------------------------------

COVERED_MODES = {"enforce", "exempt"}


def _age_hours(at: str) -> float | None:
    import datetime as dt
    try:
        t = dt.datetime.fromisoformat(re.sub(r"\.\d+", "", at).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if t.tzinfo is None:
        return None
    return (dt.datetime.now(dt.timezone.utc) - t).total_seconds() / 3600


def probe_canary(canary: dict | None, mode: str, remote: bool) -> tuple[bool, str]:
    """(ok, detail). A path exempt by rule needs no canary; any other path without a readable, fresh, passing record
    or command is not ok. Nothing here prints a payload: only results, ages and reasons."""
    if mode == "exempt":
        return True, "exempt by rule"
    if not canary:
        return False, "no canary defined"
    kind = canary.get("kind")
    if kind == "command":
        argv = canary.get("argv")
        if not isinstance(argv, list) or not argv:
            return False, "command canary without argv"
        argv = [str(a).replace("{here}", str(HERE)).replace("{python}", sys.executable) for a in argv]
        try:
            r = subprocess.run(argv, capture_output=True, text=True, timeout=int(canary.get("timeout_s", 120)))
        except (OSError, subprocess.TimeoutExpired) as e:
            return False, f"command did not finish: {type(e).__name__}"
        return (r.returncode == 0), f"command exit {r.returncode}"
    if kind == "file":
        host = canary.get("host", "local")
        path = canary.get("path", "")
        if host != "local":
            if not remote:
                return False, f"record on {host}; run with --remote to read it"
            try:
                r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", host, "cat", path],
                                   capture_output=True, text=True, timeout=60)
            except (OSError, subprocess.TimeoutExpired) as e:
                return False, f"record on {host} not read: {type(e).__name__}"
            if r.returncode != 0:
                return False, f"record on {host} not readable"
            text = r.stdout
        else:
            f = Path(os.path.expanduser(path))
            if not f.is_file():
                return False, "record not found"
            text = f.read_text(encoding="utf-8", errors="replace")
        try:
            rec = json.loads(text)
        except ValueError:
            return False, "record is not JSON"
        field, want = canary.get("field"), canary.get("equals")
        got = rec.get(field) if isinstance(rec, dict) else None
        if got != want:
            return False, f"{field} is {got!r}, expected {want!r}"
        age = _age_hours(rec.get(canary.get("at_field", "at")))
        if age is None:
            return False, "record has no readable time"
        if age > float(canary.get("max_age_h", 26)):
            return False, f"record {age:.1f} h old, older than {canary.get('max_age_h', 26)} h"
        return True, f"{field} {want!r}, {age:.1f} h old"
    return False, f"unknown canary kind {kind!r}"


def cmd_paths(args) -> int:
    try:
        reg = json.loads(Path(args.registry).read_text(encoding="utf-8"))
        rows = reg["paths"]
        assert reg.get("schema") == "outbound-paths/1" and isinstance(rows, list)
    except (OSError, ValueError, KeyError, AssertionError, TypeError):
        print(f"paths: registry {args.registry} missing or not outbound-paths/1", file=sys.stderr)
        return 2
    import datetime as dt
    out = []
    for row in rows:
        mode = row.get("mode", "none")
        scanner = row.get("scanner")
        ok, detail = probe_canary(row.get("canary"), mode, args.remote)
        covered = scanner is not None and mode in COVERED_MODES
        out.append({"name": row.get("name"), "ref": row.get("ref"), "owner": row.get("owner"), "scanner": scanner,
                    "mode": mode, "covered": covered, "canary_ok": bool(ok and covered), "canary_detail": detail,
                    "request": row.get("request")})
    open_n = sum(1 for p in out if not p["covered"])
    failing = sum(1 for p in out if not p["canary_ok"])
    report = {"schema": "outbound-paths-status/1",
              "at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "registry": str(args.registry), "paths": out, "open": open_n, "canaries_not_ok": failing}
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        for p in out:
            state = "covered" if p["covered"] else "OPEN"
            print(f"{state:8} {'ok ' if p['canary_ok'] else 'no '} {p['name']:28} {p['mode']:8} {p['owner']}: "
                  f"{p['canary_detail']}")
        print(f"paths {len(out)}, open {open_n}, canaries not ok {failing}")
    return 0 if open_n == 0 and failing == 0 else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    markers_default = os.environ.get("ISOLATION_MARKERS") or str(DEFAULT_MARKERS)

    p = sub.add_parser("ci", help="the CI half: no marker needed")
    p.add_argument("--root", default=".")
    p.add_argument("--canary", default=str(DEFAULT_CANARY))
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("hook", help="run as a git hook")
    p.add_argument("which", choices=["pre-push"])
    p.add_argument("--canary", default=str(DEFAULT_CANARY))
    p.add_argument("--markers", default=markers_default)

    p = sub.add_parser("markers-add", help="type markers once, from stdin; prints counts only")
    p.add_argument("--side", default="personal")
    p.add_argument("--markers", default=markers_default)

    p = sub.add_parser("install-hooks", help="the pre-push guard in every local clone of an organisation repository")
    p.add_argument("--root", default="~/DATA")
    p.add_argument("--org", action="append", default=None)
    p.add_argument("--markers", default=markers_default)
    p.add_argument("--check", action="store_true")

    p = sub.add_parser("self-test", help="a real push to a throwaway remote: canary refused, clean push passes")
    p.add_argument("--canary", default=str(DEFAULT_CANARY))
    p.add_argument("--markers", default=markers_default)

    p = sub.add_parser("rollout", help="write the vendored CI files into another repository's checkout")
    p.add_argument("--out", required=True)
    p.add_argument("--canary", default=str(DEFAULT_CANARY))

    p = sub.add_parser("paths", help="every outbound path: its scanner and a fresh canary (709 step 12.5)")
    p.add_argument("--registry", default=str(HERE / "outbound-paths.json"))
    p.add_argument("--remote", action="store_true", help="read canary records kept on another machine over ssh")
    p.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    if getattr(args, "org", None) is None and args.cmd == "install-hooks":
        args.org = ["passioncode-ai"]
    return {"ci": cmd_ci, "hook": cmd_hook, "markers-add": cmd_markers_add, "install-hooks": cmd_install_hooks,
            "self-test": cmd_self_test, "rollout": cmd_rollout, "paths": cmd_paths}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
