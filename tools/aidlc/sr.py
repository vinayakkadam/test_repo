#!/usr/bin/env python3
"""AIDLC Phase 3 (Implementation) helper. Standard library only.

Cycle (Project Leader):
  sr.py cycle plan <nn>  [--write|--check]   generate CYCLE-<nn>-PLAN.md from the re-forecast master plan
  sr.py cycle close <nn> [--write|--check]   generate CYCLE-<nn>-CLOSE.md from the frozen plan, Git and records
  sr.py status [--cycle nn]                  read-only view of the cycle, computed from Git
Developer (any machine; nothing shared is written):
  sr.py next                     my next ready SR from my queue in the frozen cycle plan
  sr.py start [<SR ID>]          validate, then create the implementation record + brief on the feature branch
  sr.py resume                   continue the SR of the current feature branch (sync and staleness checks)
  sr.py brief <SR ID> [--accept] (re)generate the brief (.aidlc/briefs/, not committed); --accept records it
  sr.py plan-check <SR ID>       check the implementation plan (coverage, guardrails, design items, packages)
  sr.py pr-ready <SR ID>         sync check, plan vs diff, AC tests, local checks - before the AI code review
  sr.py review-rules <SR ID>     the org + project checklist and security rules for the AI code review
  sr.py ai-review <SR ID> [--write]   validate findings/waivers and (re)generate the PR summary block
  sr.py pr-body <SR ID> [--coverage-report F]   print the pull request description (TPL-PR)
CI:
  sr.py ci [--branch B] [--pr-body F] [--coverage-report F]
  sr.py coverage --report F                 line / branch / function coverage of changed code (LCOV or Cobertura)
  sr.py ac-tests <SR ID>                    every acceptance criterion ID appears in a test file
  sr.py check                               Phase 3 documents: cycle files, freeze, review rules
  sr.py review-id                           next free review record ID (dev + pushed feature branches)
Exit code 0 = OK, 1 = problems found, 2 = usage error.
"""
import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import id_registry as R  # noqa: E402
import planner as P      # noqa: E402

HERE = Path(__file__).resolve().parent
CYCLES_DIR = "docs/plan/cycles"
IMPL_DIR = "docs/impl"
POLICY_DIR = "docs/review/policy"
BRIEF_DIR = ".aidlc/briefs"
CONFIG = ".aidlc.json"
DEFAULT_CFG = {
    "dev_branch": "dev",
    "coverage": {"line": 80, "branch": 70, "function": 80},
    "diff_ignore": ["*.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "go.sum",
                    "Cargo.lock", "Gemfile.lock", "composer.lock"],
    "test_globs": ["test/*", "tests/*", "*/test/*", "*/tests/*", "*/__tests__/*", "*_test.*", "*.test.*",
                   "*.spec.*", "test_*", "*/test_*", "*Test.*", "*Tests.*"],
    "local_checks": [],
}
# Files a feature pull request must never change (owned by other steps, or generated on dev).
PROTECTED = [R.STATE_PATH, R.AUDIT_PATH, R.REGISTRY_PATH, R.INCOV_PATH, R.TRACE_PATH, R.PROGRESS_PATH,
             R.SIZE_PATH, R.TEAM_PATH, P.PLAN_PATH, P.BASELINE_DIR + "/", CYCLES_DIR + "/",
             R.CRS_DIR + "/", R.SRS_DIR + "/", R.CR_DIR + "/", "tools/aidlc/"]
# Files a feature pull request may change without listing them in the change list.
IMPLICIT_OK = ["docs/review/phase-3/", R.DESIGN_DIR + "/"]
CHECKPOINTS = ["Started", "Detailed design approved (gate 3.2)", "Implementation plan approved",
               "Implemented", "Unit tests and coverage", "Synced with dev and local checks passed",
               "AI code review passed", "Pull request opened", "Code review approved"]
NCP = len(CHECKPOINTS)
SEV = ["INFO", "MINOR", "MAJOR", "BLOCKER"]
RESOLUTIONS = {"FIXED", "NOT AN ISSUE", "DEFERRED", "WAIVED"}
LABEL = re.compile(r"^\s*3\s*/\s*Cycle\s*(\d+)\s*-\s*(plan|close)\s*$", re.I)
SR_ID = re.compile(r"\b[A-Z][A-Z0-9]*-SR-\d{2}-\d{3}\b")
BRANCH = re.compile(r"^feature/([A-Z][A-Z0-9]*-SR-\d{2}-\d{3})-[a-z0-9][a-z0-9-]*$")
TODAY = datetime.date.today
CTRL = r"^##\s+1\."


# ------------------------------------------------------------------ small helpers
def cfg(root):
    c = dict(DEFAULT_CFG)
    f = root / CONFIG
    if f.is_file():
        try:
            c.update(json.loads(f.read_text(encoding="utf-8")))
        except ValueError as e:
            sys.exit(f"ERROR: {CONFIG} is not valid JSON: {e}")
    return c


def git(root, *a):
    rc, out = R.run_git(root, *a)
    return out.strip() if rc == 0 else None


def dev_ref(root):
    d = cfg(root)["dev_branch"]
    for b in (f"origin/{d}", d):
        if git(root, "rev-parse", "--verify", "--quiet", b) is not None:
            return b
    return None


def show(root, ref, path):
    rc, out = R.run_git(root, "show", f"{ref}:{path}")
    return out if rc == 0 else None


def short(sha):
    return (sha or "")[:7]


def same_sha(a, b):
    a, b = (a or "").strip().lower(), (b or "").strip().lower()
    return bool(a) and bool(b) and (a.startswith(b) or b.startswith(a))


def tool_rel(root):
    try:
        return os.path.relpath(HERE, root)
    except ValueError:
        return str(HERE)


def table(cols, rows):
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("-" * (len(c) + 2) for c in cols) + "|"]
    out += ["| " + " | ".join(str(x).replace("|", "/") for x in r) + " |" for r in rows]
    return "\n".join(out)


def fmt_h(x):
    return f"{x:.1f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)


def heading_tables(text, heading_rx):
    """Data rows of the tables directly under the first heading matching heading_rx (until the next heading)."""
    out, inside, hdr = [], False, None
    for line in text.splitlines():
        s = line.strip()
        if re.match(r"^#{1,6}\s", s):
            if inside:
                break
            inside = bool(re.match(heading_rx, s))
            continue
        if not inside:
            continue
        if not s.startswith("|"):
            hdr = None
            continue
        c = R.cells(s)
        if hdr is None:
            hdr = c
            continue
        if set("".join(c)) <= set("-: "):
            continue
        out.append(dict(zip(hdr, c)))
    return out


def heading_text(text, heading_rx):
    """Body text (comments removed) under the first heading matching heading_rx, up to the next heading of the same or higher level."""
    lines, inside, level = [], False, 0
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s", line.strip())
        if m:
            if inside and len(m.group(1)) <= level:
                break
            if not inside and re.match(heading_rx, line.strip()):
                inside, level = True, len(m.group(1))
                continue
        if inside:
            lines.append(line)
    body = re.sub(r"<!--.*?-->", "", "\n".join(lines), flags=re.S)
    return "\n".join(l for l in body.splitlines()).strip()


def kv(text, heading_rx):
    return {r.get("Field", ""): r.get("Value", "") for r in heading_tables(text, heading_rx)}


def report(errors, warnings, ok_msg=None):
    for e in errors:
        print(f"  ERROR   {e}")
    for w in warnings:
        print(f"  WARNING {w}")
    if not errors and ok_msg:
        print(ok_msg)
    return 1 if errors else 0


def template_check(root, path):
    """(ok, output) of check_template.py on one file."""
    r = subprocess.run([sys.executable, str(HERE / "check_template.py"), "--artifact", str(path)],
                       capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def from_template(rel, values, region=None):
    t = R.template_file(rel).read_text(encoding="utf-8")
    for k, v in values.items():
        t = t.replace("{{" + k + "}}", v)
    if region is not None:
        t = R.replace_regions(t, region if isinstance(region, list) else [region])
    return t


def gen(body):
    return R.GEN_START + "\n" + body.strip("\n") + "\n" + R.GEN_END


def registry(root):
    f = root / R.REGISTRY_PATH
    if not f.is_file():
        sys.exit(f"ERROR: {R.REGISTRY_PATH} not found")
    code, rows, _ = R.read_registry(f)
    return code, {r["ID"]: r for r in rows}


def sr_file(root, sid):
    f = root / R.SRS_DIR / f"{sid}.md"
    return f if f.is_file() else None


def slug(title):
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return (s[:40].rstrip("-")) or "work"


def branch_sr(name):
    m = BRANCH.match(name or "")
    return m.group(1) if m else None


def current_branch(root):
    return os.environ.get("AIDLC_BRANCH") or git(root, "rev-parse", "--abbrev-ref", "HEAD")


def changed_files(root, base=None):
    base = base or dev_ref(root)
    out = git(root, "diff", "--name-only", f"{base}...HEAD") if base else None
    return [l for l in (out or "").splitlines() if l.strip()]


def matches(path, globs):
    name = path.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(path, g) or fnmatch.fnmatch(name, g) for g in globs)


def under(path, prefixes):
    return any(path == p or (p.endswith("/") and path.startswith(p)) for p in prefixes)


# ------------------------------------------------------------------ team and identity
def team_members(root):
    """{name: email} from TEAM-CAPACITY.md section 3."""
    f = root / R.TEAM_PATH
    out = {}
    if f.is_file():
        for r in R.rows_by_title(f.read_text(encoding="utf-8"), "Team Members") or []:
            if r and not R.is_na(r[0]):
                out[r[0]] = r[5].strip().lower() if len(r) >= 6 else ""
    return out


def me(root):
    email = (os.environ.get("AIDLC_EMAIL") or git(root, "config", "user.email") or "").strip().lower()
    for name, e in team_members(root).items():
        if e and e == email:
            return name, email
    return None, email


def assignee_names(cell):
    return [n.strip() for n in (cell or "").split("+") if n.strip()]


# ------------------------------------------------------------------ cycle state (from AUDIT.md, verified)
def cycle_events(root):
    """{(nn, 'plan'|'close'): {'approved', 'merged', 'date', 'errors'}} - approvals verified against gates.json,
    merges verified against dev."""
    team = R.read_team(root)
    out = defaultdict(lambda: {"approved": None, "merged": None, "date": None, "errors": []})
    for r in R.audit_log(root):
        m = LABEL.match(r[2])
        if not m:
            continue
        key = (int(m.group(1)), m.group(2).lower())
        e, ev = out[key], r[3].lower()
        where = f"{R.AUDIT_PATH} entry {r[0]}"
        if ev.startswith("approved"):
            rid = re.search(r"\b[A-Z][A-Z0-9]*-RV-\d{3}\b", r[6])
            if not rid:
                e["errors"].append(f"{where}: 'Approved' must cite the review record ID"); continue
            gate, errs = R.verify_review(root, rid.group(0), team)
            want = "3.1" if key[1] == "plan" else "3.3"
            if errs:
                e["errors"] += [f"{where}: {x}" for x in errs]
            elif gate != want:
                e["errors"].append(f"{where}: review {rid.group(0)} is for gate {gate}, not {want}")
            else:
                e["approved"] = rid.group(0)
        elif ev.startswith("merged to dev"):
            errs, warns = R.verify_merge(root, r[6])
            if errs:
                e["errors"] += [f"{where}: {x}" for x in errs]
            elif warns:
                e["errors"] += [f"{where}: {x}" for x in warns]
            elif not e["approved"]:
                e["errors"].append(f"{where}: cycle {key[0]} {key[1]} merged without a verified approval before it")
            else:
                sha = re.search(r"\b([0-9a-f]{7,40})\b", r[6]).group(1)
                path = cycle_path(key[0], key[1])
                if show(root, sha, path) is None:
                    e["errors"].append(f"{where}: commit {sha} does not contain {path}")
                else:
                    e["merged"], e["date"] = sha, R.parse_date(r[1])
    return out


def cycle_path(nn, kind):
    return f"{CYCLES_DIR}/CYCLE-{nn:02d}-{kind.upper()}.md"


def current_cycle(root, ev=None):
    ev = ev or cycle_events(root)
    frozen = [k[0] for k, v in ev.items() if k[1] == "plan" and v["merged"]]
    open_ = [n for n in frozen if not ev[(n, "close")]["merged"]]
    return max(open_) if open_ else None


def phase2_closed(root):
    return ("2", "3") in R.merged_all(root)


def cycle_dates(root, nn):
    loaded, errs = P.load_team(root)
    if errs:
        return None
    for n, a, b in P.cycles_of(loaded[0]):
        if n == nn:
            return a, b
    return None


def frozen_plan(root, nn, ev=None):
    """(text, sha) of the frozen cycle plan, read from its freeze commit."""
    ev = ev or cycle_events(root)
    sha = ev[(nn, "plan")]["merged"]
    return (show(root, sha, cycle_path(nn, "plan")), sha) if sha else (None, None)


def plan_rows(text):
    return heading_tables(text or "", r"^##\s+4\.\s+Committed SRs") if text else []


# ------------------------------------------------------------------ SR status from Git
def remote_branches(root, sid):
    out = git(root, "branch", "-r", "--list", f"origin/feature/{sid}-*") or ""
    names = [l.strip().replace("origin/", "", 1) for l in out.splitlines() if l.strip()]
    if not names:
        loc = git(root, "branch", "--list", f"feature/{sid}-*") or ""
        names = [l.strip().lstrip("* ").strip() for l in loc.splitlines() if l.strip()]
    return names


def merged_date(root, sid):
    """Date the SR's implementation record first reached dev (= SR merged), or None."""
    d = dev_ref(root)
    if not d:
        return None
    out = git(root, "log", d, "--diff-filter=A", "--format=%cs", "--", f"{IMPL_DIR}/{sid}.md")
    lines = [l for l in (out or "").splitlines() if l.strip()]
    return R.parse_date(lines[-1]) if lines else None


def record_text(root, sid):
    """The SR's implementation record: working tree on its branch, else dev, else its remote branch."""
    f = root / IMPL_DIR / f"{sid}.md"
    if f.is_file() and branch_sr(current_branch(root)) == sid:
        return f.read_text(encoding="utf-8")
    d = dev_ref(root)
    t = show(root, d, f"{IMPL_DIR}/{sid}.md") if d else None
    if t:
        return t
    for b in remote_branches(root, sid):
        for ref in (f"origin/{b}", b):
            t = show(root, ref, f"{IMPL_DIR}/{sid}.md")
            if t:
                return t
    return f.read_text(encoding="utf-8") if f.is_file() else None


def checkpoints(text):
    out = {}
    for r in heading_tables(text or "", r"^##\s+2\.\s+Checkpoints"):
        try:
            out[int(r.get("Step", "0"))] = r
        except ValueError:
            pass
    return out


def cp_done(cps, n):
    s = cps.get(n, {}).get("Status", "").upper()
    return s == "DONE" or s.startswith("N/A")


def sr_state(root, sid):
    if merged_date(root, sid):
        return "DONE"
    if not remote_branches(root, sid):
        return "NOT STARTED"
    cps = checkpoints(record_text(root, sid))
    return "IN REVIEW" if cps.get(8, {}).get("Status", "").upper() == "DONE" else "IN PROGRESS"


def master_plan(root):
    f = root / P.PLAN_PATH
    return f.read_text(encoding="utf-8") if f.is_file() else None


def plan_deps(root, sid):
    t = master_plan(root) or ""
    return [(r[1], r[2].upper()) for r in P.rows(t, "Dependencies") if len(r) >= 3 and r[0] == sid]


def milestones(root):
    t = master_plan(root) or ""
    return {r[0]: r[4].upper() for r in P.rows(t, "External Milestones") if len(r) >= 5}


def dep_status(root, dep, typ):
    """(satisfied, text)."""
    if typ == "MILESTONE" or "-MS-" in dep:
        st = milestones(root).get(dep, "UNKNOWN")
        return st == "MET", f"milestone {st}"
    if typ == "HARD":
        d = merged_date(root, dep)
        return bool(d), (f"merged to dev {d}" if d else f"not merged ({sr_state(root, dep).lower()})")
    # CONTRACT: the interface is approved = the other SR's detailed design is approved (or it is merged)
    if merged_date(root, dep):
        return True, "merged to dev"
    cps = checkpoints(record_text(root, dep))
    if cps and cp_done(cps, 2):
        return True, "contract approved (detailed design done)"
    return False, "contract not approved yet"


# ------------------------------------------------------------------ review rules
def rules_file(name):
    for base in (HERE / "review", HERE.parent / "review"):
        if (base / name).is_file():
            return base / name
    return None


def load_rules(root):
    """({rule id: {...}}, {set: 'org vX + project vY'}, errors)."""
    rules, versions, errs = {}, {}, []
    sets = [("CHECKLIST", "CHECKLIST.md", "PROJECT-CHECKLIST.md", "CHK", "PCHK"),
            ("SECURITY", "SECURITY-POLICY.md", "PROJECT-SECURITY-POLICY.md", "SEC", "PSEC")]
    for name, org_f, prj_f, org_p, prj_p in sets:
        of = rules_file(org_f)
        if of is None:
            errs.append(f"org rules file {org_f} not found next to the scripts (tools/aidlc/review/)")
            continue
        ot = of.read_text(encoding="utf-8")
        ver = ["org v" + kv(ot, CTRL).get("Version", "?")]
        for r in heading_tables(ot, r"^##\s+2\.\s+Rules"):
            rid = r.get("Rule ID", "")
            if not re.match(rf"^{org_p}-\d{{2}}$", rid):
                errs.append(f"{of.name}: rule ID '{rid}' must be {org_p}-##"); continue
            rules[rid] = {"set": name, "sev": r.get("Severity", "").upper(), "text": r.get("Check") or r.get("Rule", ""),
                          "how": r.get("How to check", ""), "scope": "ORG"}
        pf = root / POLICY_DIR / prj_f
        if pf.is_file():
            pt = pf.read_text(encoding="utf-8")
            ver.append("project v" + kv(pt, CTRL).get("Version", "?"))
            for r in heading_tables(pt, r"^##\s+2\.\s+Rules"):
                rid = r.get("Rule ID", "")
                if R.is_na(rid):
                    continue
                if not re.match(rf"^{prj_p}-\d{{2}}$", rid):
                    errs.append(f"{POLICY_DIR}/{prj_f}: rule ID '{rid}' must be {prj_p}-## (org IDs cannot be redefined)"); continue
                rules[rid] = {"set": name, "sev": r.get("Severity", "").upper(), "text": r.get("Check") or r.get("Rule", ""),
                              "how": r.get("How to check", ""), "scope": "PROJECT"}
            for r in heading_tables(pt, r"^##\s+3\.\s+Stricter"):
                rid = r.get("Rule ID", "")
                if R.is_na(rid):
                    continue
                if rid not in rules or rules[rid]["scope"] != "ORG":
                    errs.append(f"{POLICY_DIR}/{prj_f}: section 3 may only raise org rules; '{rid}' is not an org {name.lower()} rule"); continue
                new = r.get("Project severity", "").upper()
                if new not in SEV or SEV.index(new) <= SEV.index(rules[rid]["sev"]):
                    errs.append(f"{POLICY_DIR}/{prj_f}: {rid} project severity '{new}' must be higher than org {rules[rid]['sev']}"); continue
                rules[rid]["sev"] = new
                rules[rid]["raised"] = True
        versions[name] = " + ".join(ver)
    for rid, r in rules.items():
        if r["sev"] not in SEV:
            errs.append(f"rule {rid}: severity '{r['sev']}' must be one of {', '.join(SEV)}")
    return rules, versions, errs


# ------------------------------------------------------------------ implementation brief
def all_tables(text):
    """[(heading, header, [row dicts])] for every table, with the nearest heading above it."""
    out, head, hdr, rows = [], "", None, []
    for line in text.splitlines() + [""]:
        s = line.strip()
        if s.startswith("|"):
            c = R.cells(s)
            if hdr is None:
                hdr, rows = c, []
            elif not set("".join(c)) <= set("-: "):
                rows.append(dict(zip(hdr, c)))
            continue
        if hdr is not None:
            out.append((head, hdr, rows))
            hdr = None
        m = re.match(r"^#{1,6}\s+(.*)$", s)
        if m:
            head = m.group(1)
    return out


def dict_table(hdr, rows):
    return table(hdr, [[r.get(h, "") for h in hdr] for r in rows])


def has_id(row, ids):
    blob = " | ".join(row.values())
    return any(re.search(rf"(?<![A-Z0-9-]){re.escape(i)}(?![0-9])", blob) for i in ids)


def design_docs(root):
    out = {}
    for name in R.DESIGN_DOCS:
        f = root / R.DESIGN_DIR / name
        if f.is_file():
            out[name] = f.read_text(encoding="utf-8")
    return out


def sr_design(root, sid):
    """(linked design IDs, {item: first SR}) for one SR."""
    links, notes = P.design_links(root)
    ids = set()
    for v in links.get(sid, {}).values():
        ids |= set(v)
    return sorted(ids, key=R.natkey), notes


def pending_items(docs, sid=None):
    """[(doc, heading, item, owner SR)] for rows still 'Pending', 'Stub' or 'Change - Phase 3 (<SR>)'."""
    out = []
    for name, text in docs.items():
        for head, hdr, rows in all_tables(text):
            for r in rows:
                for v in r.values():
                    m = re.search(r"(Pending|Stub|Change) - Phase 3 \((\S+-SR-\d{2}-\d{3})\)", v)
                    if m and (sid is None or m.group(2) == sid):
                        out.append((name, head, list(r.values())[0], m.group(2), m.group(1)))
                        break
    return out


def build_brief(root, sid):
    """(brief text, fingerprint, errors)."""
    errs = []
    code, reg = registry(root)
    if sid not in reg:
        return None, None, [f"{sid} is not in {R.REGISTRY_PATH}"]
    row = reg[sid]
    if not (row["Status"] == "Approved" or row["Status"].startswith("Changed")):
        errs.append(f"{sid} has status '{row['Status']}' in the registry; only approved SRs can be implemented")
    f = sr_file(root, sid)
    if f is None:
        return None, None, errs + [f"SR file {R.SRS_DIR}/{sid}.md not found"]
    st = f.read_text(encoding="utf-8")
    epic_id = row["Parent"]
    ef = root / R.CRS_DIR / f"{epic_id}.md"
    et = ef.read_text(encoding="utf-8") if ef.is_file() else ""
    if not et:
        errs.append(f"CRS file {R.CRS_DIR}/{epic_id}.md not found")
    summ = {r[0]: r[1] for r in R.section_rows(st, 1) if len(r) >= 2}
    ctx = {r[0]: r[1] for r in R.section_rows(st, 3) if len(r) >= 2}
    secs = {}

    # 2 goal
    secs[2] = "\n\n".join([heading_text(st, r"^##\s+2\."), table(["Field", "Value"], [
        ["Actors", ctx.get("Actors", "N/A")], ["User story", ctx.get("User story", "N/A")],
        ["Why it matters", ctx.get("Why it matters", "N/A")], ["Type", summ.get("Type", "N/A")]] +
        ([["Change type", summ["Change type"]], ["Current behaviour", ctx.get("Current behaviour", "N/A")]]
         if "Change type" in summ else []) +
        [["Complexity", summ.get("Complexity", "N/A")]])])

    # 3 business context
    src = [s.strip() for s in summ.get("Source", "").split(";") if s.strip() and not R.is_na(s)]
    src_rows, ucs, rule_nos = [], {}, set()
    for s in src:
        m = re.match(r"^(.*-UC\d{2})-([SAE]\d+)$", s)
        if m:
            uc, step = m.groups()
            body = heading_text(et, rf"^####\s+{re.escape(uc)}:")
            if not body:
                errs.append(f"source {s}: use case {uc} not found in {epic_id}"); continue
            name = re.search(rf"^####\s+{re.escape(uc)}:\s*(.*)$", et, re.M).group(1)
            info = {}
            for _, hdr, rows in all_tables(body):
                for r in rows:
                    if "Field" in hdr:
                        info[r.get("Field")] = r.get("Value", "")
                    elif r.get("Step") == step:
                        src_rows.append([s, "Step", r.get("Action", "")])
                    elif r.get("Flow ID", "").split(" ")[0] == step:
                        kind = "Alternate" if step.startswith("A") else "Exception"
                        src_rows.append([s, kind, f"From {r.get('Branches from step', '')}: if {r.get('Condition', '')} then {r.get('Result', '')}"])
            if not any(x[0] == s for x in src_rows):
                errs.append(f"source {s}: step {step} not found in use case {uc} of {epic_id}")
            ucs[uc] = [uc, name, info.get("Actor", "N/A"), info.get("Goal", "N/A")]
            for n in re.findall(r"\d+", info.get("Business rules applied", "")):
                rule_nos.add(n)
            continue
        hit = None
        for title in ("Other In-Scope Items", "Quality and Compliance Expectations"):
            for r in heading_tables(et, rf"^#{{2,3}}\s+[\d.]+\s+{title}"):
                if list(r.values())[0] == s:
                    hit = [s, "In-scope item" if "-IS" in s else "Quality expectation",
                           " - ".join(v for k, v in list(r.items())[1:])]
        if hit:
            src_rows.append(hit)
        else:
            errs.append(f"source {s} not found in {epic_id}")
    for r in R.section_rows(st, 9):
        m = re.search(r"CRS RULE\s+(\d+)", (r[2] if len(r) > 2 else "").upper())
        if m:
            rule_nos.add(m.group(1))
    rules = [[r["#"], r["Rule"]] for r in heading_tables(et, r"^##\s+7\.\s+Business Rules") if r.get("#") in rule_nos]
    for n in sorted(rule_nos - {x[0] for x in rules}, key=int):
        errs.append(f"CRS rule {n} cited by {sid} does not exist in {epic_id}")
    parts = ["### Source steps and items\n" + (table(["ID", "Kind", "Text"], src_rows) if src_rows else "N/A - no sources")]
    if ucs:
        parts.append("### Use cases\n" + table(["UC ID", "Name", "Actor", "Goal"], list(ucs.values())))
    parts.append("### CRS business rules cited\n" + (table(["#", "Rule"], rules) if rules else "N/A - none cited"))
    secs[3] = "\n\n".join(parts)

    # 4-6 from the SR, verbatim
    secs[4] = "\n\n".join("### " + t + "\n" + heading_text(st, r"^##\s+" + str(n) + r"\.") for n, t in
                          ((4, "Scope boundaries"), (5, "Preconditions"), (6, "Behaviour"),
                           (7, "Error and alternate handling"), (8, "Data"), (9, "Validations and rules")))
    fp_extra = {5: heading_text(st, r"^##\s+10\.")}   # fingerprint covers approved content only, not skill wording
    secs[5] = heading_text(st, r"^##\s+10\.") + (
        "\n\nEvery test that verifies a criterion must contain its AC ID in the test name "
        f"(`{sid}-AC01`, or `{sid.replace('-', '_')}_AC01` where hyphens are not allowed). Negative criteria need their own tests.")
    secs[6] = heading_text(st, r"^##\s+11\.")

    # 7 design slice
    docs = design_docs(root)
    ids, first = sr_design(root, sid)
    found, parts = set(), []
    for name, text in docs.items():
        groups = []
        for head, hdr, rows in all_tables(text):
            if re.search(r"SR Coverage|Change History|Document Control", head):
                continue
            hit = [r for r in rows if has_id(r, ids)]
            if hit:
                for i in ids:
                    if any(has_id(r, [i]) for r in hit):
                        found.add(i)
                groups.append(f"#### {name} - {head}\n" + dict_table(hdr, hit))
        for m in re.finditer(r"^(#{3,4})\s+(\S+?):\s*(.*)$", text, re.M):
            if m.group(2) in ids:
                body = heading_text(text, rf"^{m.group(1)}\s+{re.escape(m.group(2))}:")
                groups.append(f"#### {name} - {m.group(2)}: {m.group(3)}\n{body}")
        parts += groups
    for i in ids:
        if i not in found:
            errs.append(f"design item {i} is linked to {sid} but not found in any design document")
    api = docs.get("API.md", "")
    cf = R.field(api, "Contract file") if api else None
    db = docs.get("DB.md", "")
    sf = R.field(db, "Schema file") if db else None
    ref = []
    if cf:
        ref.append(["API contract file (schemas, examples)", cf])
    if sf:
        ref.append(["DB schema file (physical structure)", sf])
    secs[7] = "\n\n".join(([table(["Source", "Path"], ref)] if ref else []) + (parts or ["N/A - no design items linked"]))
    for item in ids:
        owner = first.get(item)
        if owner and owner != sid:
            ok, why = dep_status(root, owner, "CONTRACT")
            if not ok:
                errs.append(f"design item {item} is designed by {owner} (first-SR rule) and is not approved yet: {why}")

    # 8 guardrails
    arch = docs.get("ARCHITECTURE.md", "")
    cmps = [i for i in ids if "-CMP-" in i]
    mod = heading_tables(arch, r"^###\s+11\.1")
    mod_rows = [r for r in mod if r.get("Component ID") in cmps] or mod
    g = ["### Technology stack (ARCHITECTURE.md 8) - nothing else may be used\n" +
         dict_table(["Layer", "Technology", "Version", "Licence"], heading_tables(arch, r"^##\s+8\.")),
         "### Module structure (11.1)\n" + dict_table(["Component ID", "Repository path", "Internal layout"], mod_rows),
         "### Dependency rules (11.2)\n" + dict_table(["#", "Rule"], heading_tables(arch, r"^###\s+11\.2")),
         "### Conventions (11.3)\n" + dict_table(["Area", "Convention"], heading_tables(arch, r"^###\s+11\.3")),
         "### Prohibited practices (11.4)\n" + dict_table(["#", "Prohibited practice", "Reason"], heading_tables(arch, r"^###\s+11\.4"))]
    adrs = []
    for aid, a in R.read_adrs(root).items():
        if a["Status"].upper() != "ACCEPTED":
            continue
        blob = " ".join([a["Related SRs"], a["Affected components"], a["Affected integrations"]])
        if sid in blob or any(i in blob for i in ids):
            dec = heading_text(a["_path"].read_text(encoding="utf-8"), r"^##\s+\d+\.\s+Decision")
            adrs.append(f"#### {aid}: {a['Title']}\n{dec or 'See ' + str(a['_path'].relative_to(root))}")
    g.append("### Accepted decisions that apply\n" + ("\n\n".join(adrs) if adrs else "N/A - none"))
    _, versions, _ = load_rules(root)
    fp_extra[8] = "\n\n".join(g)
    g.append("### Review rules\nThe AI code review applies: " +
             "; ".join(f"{k.lower()} {v}" for k, v in versions.items()) + " (python3 tools/aidlc/sr.py review-rules " + sid + ").")
    secs[8] = "\n\n".join(g)

    # 9 dependencies (live status; not part of the fingerprint)
    deps = plan_deps(root, sid)
    for r in R.section_rows(st, 12):
        if len(r) >= 3 and "MILESTONE" in r[2].upper() and not R.is_na(r[0]):
            deps.append((r[0], "EXTERNAL MILESTONE"))
    drows = []
    for d, t in deps:
        ok, why = (False, "track outside the team") if t == "EXTERNAL MILESTONE" and "-MS-" not in d else dep_status(root, d, t)
        drows.append([d, t, "MET" if ok else "NOT MET", why])
    secs[9] = table(["Depends on", "Type", "Status", "Detail"], drows) if drows else "N/A - no dependencies"

    # 10 design to complete (step 2)
    mine = pending_items(docs, sid)
    secs[10] = (table(["Document", "Section", "Item", "Status"], [[a, b, c, f"{k} - Phase 3 ({d})"] for a, b, c, d, k in mine]) +
                "\n\nThis SR is the first SR for these items: complete their detailed design, get Tech Leader approval "
                "(gate 3.2) and record the review ID in checkpoint 2 before any code changes. "
                "For 'Change' items, design the change to the existing item and keep everything else about it as is.") if mine else \
        "N/A - nothing to design; checkpoint 2 is N/A."

    # 11 do not build
    nb = [[i, f"designed by {first[i]} (first-SR rule): use as approved, do not change"] for i in ids
          if first.get(i) and first[i] != sid]
    nb += [[r.get("Item", ""), f"CRS out of scope: {r.get('Reason', '')}"]
           for r in heading_tables(et, r"^###\s+5\.3") if not R.is_na(r.get("Item", "N/A"))]
    secs[11] = (table(["Item", "Why"], nb) if nb else "N/A - nothing extra") + \
        "\n\nAlso see section 4 'Scope boundaries - Not included'."

    secs[12] = "\n".join([
        "- Every B#, ER# and VR# in section 4 implemented; nothing outside the approved implementation plan changed.",
        "- A unit test per acceptance criterion, its AC ID in the test name; all tests pass.",
        "- Coverage of new and changed code: lines >= {line:g}%, branches >= {branch:g}%, functions >= {function:g}% "
        "(sr.py coverage).".format(**coverage_targets(root)),
        "- Lint and security scanners clean (high/critical fixed).",
        "- Branch synced with dev; AI code review passed (no open BLOCKER or MAJOR).",
        "- Pull request description generated with sr.py pr-body; peer and Tech Leader code review approved."])

    titles = {2: "Goal", 3: "Business Context", 4: "What to Build", 5: "Acceptance Criteria",
              6: "Non-Functional Constraints", 7: "Design Slice", 8: "Guardrails", 9: "Dependencies",
              10: "Design to Complete First", 11: "Do Not Build", 12: "Definition of Done"}
    # Fingerprint: only content copied from approved documents. Excluded: live dependency status (9), the fixed
    # definition of done (12), the explanatory notes in 5, 10 and 11, and the review-rule versions in 8 - so a
    # skill update does not make every open SR's brief stale.
    fp_parts = dict(secs)
    fp_parts.update(fp_extra)
    fp_parts[10] = "\n".join(f"{a}|{b}|{c}" for a, b, c, d, _k in mine)
    fp_parts[11] = "\n".join("|".join(x) for x in nb)
    fp_src = "\n".join(f"{n}\n{fp_parts[n]}" for n in sorted(fp_parts) if n not in (9, 12))
    fp = hashlib.sha256(fp_src.encode("utf-8")).hexdigest()[:12]
    cyc, who = "N/A - not in a frozen cycle plan", "N/A"
    ev = cycle_events(root)
    cur = current_cycle(root, ev)
    if cur:
        t, _ = frozen_plan(root, cur, ev)
        for r in plan_rows(t):
            if r.get("SR ID") == sid:
                cyc, who = f"{cur:02d}", r.get("Assignee", "N/A")
    d = dev_ref(root)
    head = table(["Field", "Value"], [
        ["SR ID", sid], ["Title", row["Title"]], ["SR version", summ.get("Version", row["Current version"])],
        ["CRS", epic_id], ["Cycle", cyc], ["Assignee", who],
        ["Generated from", f"{d} @ {short(git(root, 'rev-parse', d))}" if d else "working tree (no dev branch)"],
        ["Fingerprint", fp]])
    text = [f"# Implementation Brief: {sid} - {row['Title']}",
            "<!-- GENERATED by sr.py brief. Do not edit; not committed. Everything here is copied from approved, "
            "baselined documents. If something is wrong or unclear, fix the source document (question to the "
            "Tech Leader or a change request) and regenerate. -->", "", "## 1. Header", head]
    for n in sorted(secs):
        text += ["", f"## {n}. {titles[n]}", secs[n]]
    return "\n".join(text) + "\n", fp, errs


def write_brief(root, sid):
    text, fp, errs = build_brief(root, sid)
    if text is None:
        return None, None, errs, None
    d = root / BRIEF_DIR
    d.mkdir(parents=True, exist_ok=True)
    gi = root / ".aidlc" / ".gitignore"
    if not gi.is_file():
        gi.write_text("*\n", encoding="utf-8")
    out = d / f"{sid}-BRIEF.md"
    old = out.read_text(encoding="utf-8") if out.is_file() else None
    out.write_text(text, encoding="utf-8")
    return out, fp, errs, old


def brief_changes(old, new):
    """Section titles whose content differs between two briefs."""
    def split(t):
        out, cur = {}, None
        for line in (t or "").splitlines():
            m = re.match(r"^##\s+\d+\.\s+(.*)$", line)
            if m:
                cur = m.group(1); out[cur] = []
            elif cur:
                out[cur].append(line)
        return out
    a, b = split(old), split(new)
    return [k for k in b if k not in ("Header", "Dependencies") and a.get(k) != b.get(k)]


# ------------------------------------------------------------------ cycle plan and close
def project_info(root):
    st = root / R.STATE_PATH
    t = st.read_text(encoding="utf-8") if st.is_file() else ""
    m = re.search(r"^# AIDLC State:\s*(.*?)\s*\(([A-Z][A-Z0-9]*)\)\s*$", t, re.M)
    return (m.group(1), m.group(2)) if m else ("{{PROJECT_NAME}}", "{{CODE}}")


def prepared_by(root):
    name, _ = me(root)
    name = name or (git(root, "config", "user.name") or "{{NAME}}")
    role = (R.read_team(root) or {}).get(name.lower(), "ROLE")
    return f"{name} ({role})"


def earlier_cycle_files(root, nn, kind="plan"):
    d = root / CYCLES_DIR
    out = []
    for f in d.glob(f"CYCLE-*-{kind.upper()}.md") if d.is_dir() else []:
        m = re.match(r"CYCLE-(\d+)-", f.name)
        if m and int(m.group(1)) < nn:
            out.append(int(m.group(1)))
    return sorted(out)


def gen_cycle_plan(root, nn, ev):
    errs, warns = [], []
    if not phase2_closed(root):
        errs.append("Phase 2 is not closed (no verified 'Merged to dev' for 2 / Stage 3); Phase 3 cannot start")
    prev = sorted(set(earlier_cycle_files(root, nn)) | {k[0] for k in ev if k[1] == "plan" and k[0] < nn})
    if prev and not ev[(prev[-1], "close")]["merged"]:
        errs.append(f"cycle {prev[-1]:02d} is not closed (no approved and merged CYCLE-{prev[-1]:02d}-CLOSE.md); "
                    f"the cycle {nn:02d} plan cannot be made")
    mp = master_plan(root)
    if mp is None:
        return None, errs + [f"{P.PLAN_PATH} not found"], warns
    dates = cycle_dates(root, nn)
    if dates is None:
        return None, errs + [f"cycle {nn} is not within the planning horizon of {R.TEAM_PATH}"], warns
    _, reg = registry(root)
    sched = [r for r in P.rows(mp, "Schedule") if len(r) >= 10 and r[8].strip() == str(nn)]
    if not sched:
        errs.append(f"the master plan places no SRs in cycle {nn}; re-forecast it first (phases/02-planning.md)")
    deps = defaultdict(list)
    for r in P.rows(mp, "Dependencies"):
        if len(r) >= 3:
            deps[r[0]].append(f"{r[1]} ({r[2].upper()})")
    carry = {r[0] for r in P.rows(mp, "Delivery Status") if len(r) >= 2 and r[1].upper() == "IN PROGRESS"}
    sched.sort(key=lambda r: (r[6], R.natkey(r[0])))
    rows, total, queues = [], 0.0, defaultdict(list)
    for r in sched:
        h = float(r[5] or 0)
        total += h
        rows.append([r[0], reg.get(r[0], {}).get("Title", "N/A"), r[1], r[2], r[4], fmt_h(h), r[6], r[7],
                     "; ".join(deps[r[0]]) or "N/A - none", "YES" if r[0] in carry else "NO"])
        names = assignee_names(r[4])
        for n in names:
            queues[n].append((r[0], h / len(names)))
    tt = (root / R.TEAM_PATH).read_text(encoding="utf-8")
    cap = {r[0]: r for r in R.rows_by_title(tt, "Capacity per Cycle") or []}.get(str(nn))
    plannable = float(cap[5]) if cap and len(cap) >= 6 else 0.0
    reserve = cap[4] if cap and len(cap) >= 5 else "N/A"
    pcap = {r[1]: r[3] for r in R.rows_by_title(tt, "Capacity per Person") or [] if len(r) >= 4 and r[0] == str(nn)}
    util = round(100 * total / plannable) if plannable else 0
    if plannable and total > plannable:
        warns.append(f"committed hours {fmt_h(total)} exceed plannable hours {fmt_h(plannable)} ({util}%)")
    emails = team_members(root)
    summary = table(["Measure", "Value"], [
        ["Start", dates[0]], ["End (cut-off)", dates[1]], ["Plannable hours", fmt_h(plannable)],
        ["Integration reserve (hours)", reserve], ["Committed hours", fmt_h(total)], ["Utilisation (%)", util],
        ["Committed SRs", len(rows)], ["Carried-over SRs", sum(1 for r in rows if r[9] == "YES")]])
    qrows = []
    for n in sorted(queues):
        hh = sum(h for _, h in queues[n])
        qrows.append([n, emails.get(n) or "N/A - not in TEAM-CAPACITY", "; ".join(s for s, _ in queues[n]),
                      fmt_h(round(hh, 1)), pcap.get(n, "N/A")])
        if n in pcap:
            try:
                if hh > float(pcap[n]):
                    warns.append(f"{n} is loaded {fmt_h(round(hh, 1))} h against {pcap[n]} h capacity")
            except ValueError:
                pass
    region = gen("\n\n".join([
        "## 3. Cycle Summary\n" + summary,
        "## 4. Committed SRs\n" + table(["SR ID", "Title", "CRS ID", "Priority", "Assignee", "Hours", "Start", "Finish",
                                        "Depends on", "Carry-over"], rows),
        "## 5. Developer Queues\n" + table(["Developer", "Email", "Queue (in order)", "Hours", "Capacity (hours)"], qrows)]))
    goal = next((r[1] for r in P.rows(mp, "Cycle Goals") if len(r) >= 2 and r[0] == str(nn)), None)
    meta = {"version": R.field(mp, "Version") or "?", "from": R.field(mp, "Plan from") or "?", "goal": goal}
    return (region, meta), errs, warns


def records_for(root, sid):
    t = record_text(root, sid)
    effort = 0.0
    for r in heading_tables(t or "", r"^##\s+6\.\s+Effort"):
        try:
            effort += float(r.get("Hours", "0"))
        except ValueError:
            pass
    co = kv(t or "", r"^##\s+7\.\s+Carry-over")
    hand = [r for r in heading_tables(t or "", r"^##\s+8\.\s+Handover") if not R.is_na(r.get("Date", "N/A"))]
    return t, effort, co, hand


def gen_cycle_close(root, nn, ev):
    errs, warns = [], []
    plan, sha = frozen_plan(root, nn, ev)
    if plan is None:
        return None, [f"cycle {nn:02d} plan is not frozen (approved and merged to dev); nothing to close"], warns
    dates = cycle_dates(root, nn)
    cf = root / cycle_path(nn, "close")
    cutoff = R.parse_date(R.field(cf.read_text(encoding="utf-8"), "Cut-off") or "") if cf.is_file() else None
    cutoff = cutoff or (dates[1] if dates else TODAY())
    sizing = P.load_sizing(root)
    bands, _, _ = R.sizing_settings(root)
    res, band_act, dev_rows, status_rows = [], defaultdict(list), [], []
    planned_all = done_planned = done_actual = 0.0
    for r in plan_rows(plan):
        sid = r["SR ID"]
        planned = float(r.get("Hours") or 0)
        planned_all += planned
        md = merged_date(root, sid)
        t, effort, co, hand = records_for(root, sid)
        who = kv(t or "", r"^##\s+1\.").get("Developer") or r["Assignee"]
        for h in hand:
            dev_rows.append([h.get("Date"), h.get("Event"), sid, f"{h.get('From')} -> {h.get('To')}: {h.get('Reason')}",
                             "IMPLEMENTATION RECORD"])
        if md and md <= cutoff:
            res.append([sid, who, "DONE", "MERGED", fmt_h(planned), fmt_h(round(effort, 1)), "N/A", "N/A"])
            done_planned += planned
            done_actual += effort
            cx = sizing.get(sid, {}).get("cx")
            if cx:
                band_act[cx].append(effort)
            status_rows.append([sid, "DONE", who, "0", cutoff])
            continue
        if md:
            state = "MERGED AFTER CUT-OFF"
        elif remote_branches(root, sid):
            state = "IN REVIEW" if checkpoints(t).get(8, {}).get("Status", "").upper() == "DONE" else "IN PROGRESS"
        else:
            state = "NOT STARTED"
        try:
            rem = float(co.get("Remaining hours", ""))
        except ValueError:
            rem = planned if state == "NOT STARTED" else max(round(planned - effort, 1), 1.0)
            if state != "NOT STARTED":
                warns.append(f"{sid}: no 'Remaining hours' in its implementation record; {fmt_h(rem)} h estimated")
        note = co.get("Reason", "N/A") if not R.is_na(co.get("Reason", "N/A")) else "N/A"
        res.append([sid, who, "CARRIED OVER", state, fmt_h(planned),
                    fmt_h(round(effort, 1)) if effort else "N/A", fmt_h(rem), note if note else "N/A"])
        if state != "NOT STARTED":
            status_rows.append([sid, "IN PROGRESS", who, fmt_h(rem), cutoff])
    for a in R.audit_log(root):
        if re.match(rf"^\s*3\s*/\s*Cycle\s*0*{nn}\b", a[2]) and a[3].lower().startswith("cycle deviation"):
            dev_rows.append([a[1], "CYCLE DEVIATION", (SR_ID.search(a[4]) or [a[4]])[0], f"{a[5]}: {a[6]}", "AUDIT.md"])
    done = [x for x in res if x[2] == "DONE"]
    comp = round(100 * len(done) / len(res)) if res else 0
    acc = f"{round(100 * done_actual / done_planned)}%" if done_planned and done_actual else "N/A - no effort logged"
    summary = table(["Measure", "Value"], [
        ["Cycle", f"{nn:02d} (frozen plan @ {short(sha)})"], ["Cut-off", cutoff], ["Committed SRs", len(res)],
        ["Done", len(done)], ["Carried over", len(res) - len(done)], ["Completion (%)", comp],
        ["Planned hours (committed)", fmt_h(round(planned_all, 1))], ["Planned hours (done)", fmt_h(round(done_planned, 1))],
        ["Actual hours (done)", fmt_h(round(done_actual, 1))], ["Actual vs planned (done)", acc]])
    brows = []
    for b in ("LOW", "MEDIUM", "HIGH"):
        xs = [x for x in band_act.get(b, []) if x > 0]
        bh = bands.get(b, 0)
        if xs:
            avg = sum(xs) / len(xs)
            var = round(100 * (avg - bh) / bh) if bh else 0
            sug = fmt_h(round(avg * 2) / 2) if len(xs) >= 3 and abs(var) >= 15 else \
                ("N/A - within 15%" if len(xs) >= 3 else "N/A - fewer than 3 SRs")
            brows.append([b, len(xs), fmt_h(bh), fmt_h(round(avg, 1)), var, sug])
        else:
            brows.append([b, 0, fmt_h(bh), "N/A", "N/A", "N/A - no done SRs with effort"])
    region = gen("\n\n".join([
        "## 6. Delivery Summary\n" + summary,
        "## 7. SR Results\n" + table(["SR ID", "Assignee", "Result", "State at cut-off", "Planned hours", "Actual hours",
                                     "Remaining hours", "Developer note"], res),
        "## 8. Estimate Accuracy by Band\n" + table(["Band", "Done SRs", "Band hours", "Average actual", "Variance (%)",
                                                     "Suggested band hours"], brows),
        "## 9. Deviations\n" + table(["Date", "Type", "SR ID", "Detail", "Source"],
                                     sorted(dev_rows, key=lambda x: str(x[0])) or [["N/A - none", "N/A", "N/A", "N/A", "N/A"]]),
        "## 10. Delivery Status for the Master Plan\n" +
        "<!-- Copy these rows into MASTER-PLAN.md section 6 before the next re-forecast. -->\n" +
        table(["SR ID", "Status", "Assignee", "Remaining hours", "As of"],
              status_rows or [["N/A - nothing to report", "N/A", "N/A", "N/A", "N/A"]])]))
    carried = [x[0] for x in res if x[2] == "CARRIED OVER"]
    return (region, {"cutoff": cutoff, "carried": carried}), errs, warns


def carry_decision_errors(text, carried, rel):
    errs = []
    dec = {r.get("SR ID"): r for r in heading_tables(text, r"^##\s+5\.\s+Carry-over")}
    for s in carried:
        if s not in dec:
            errs.append(f"{rel}: carried-over SR {s} needs a row in section 5 (reason and decision)")
    for s, r in dec.items():
        if not R.is_na(s or "N/A") and s not in carried:
            errs.append(f"{rel}: section 5 lists {s}, which is not carried over")
    return errs


def cmd_cycle(args, root):
    nn, kind = args.nn, args.kind
    git(root, "fetch", "origin", "--quiet")
    ev = cycle_events(root)
    rel = cycle_path(nn, kind)
    f = root / rel
    frozen = ev[(nn, kind)]["merged"]
    errs = [e for k, v in ev.items() if k == (nn, kind) for e in v["errors"]]
    if frozen and args.write:
        return report([f"{rel} is frozen (approved and merged at {short(frozen)}); it cannot be regenerated. "
                       "Record mid-cycle changes as 'Cycle deviation' events in AUDIT.md"], [])
    if frozen:
        cur = f.read_text(encoding="utf-8") if f.is_file() else None
        if cur != show(root, frozen, rel):
            errs.append(f"{rel} changed after it was frozen at {short(frozen)}")
        return report(errs, [], f"{rel}: frozen at {short(frozen)}, unchanged")
    out, e2, warns = (gen_cycle_plan if kind == "plan" else gen_cycle_close)(root, nn, ev)
    errs += e2
    if out is None:
        return report(errs, warns)
    region, meta = out
    if args.write:
        if errs:
            return report(errs, warns)
        if f.is_file():
            new = R.replace_regions(f.read_text(encoding="utf-8"), [region])
            if new is None:
                return report([f"{rel}: GENERATED markers missing or altered"], warns)
        else:
            pname, code = project_info(root)
            vals = {"NN": f"{nn:02d}", "PROJECT_NAME": pname, "CODE": code, "X.Y": "0.1",
                    "NAME (ROLE)": prepared_by(root), "YYYY-MM-DD": str(TODAY()),
                    "N/A - planning data": "N/A - planning data"}
            if kind == "plan":
                vals.update({"DRAFT / IN REVIEW / APPROVED - FROZEN": "DRAFT",
                             "MASTER-PLAN vX.Y, plan from YYYY-MM-DD": f"MASTER-PLAN v{meta['version']}, plan from {meta['from']}",
                             "CHANGE": "Initial draft from the re-forecast master plan"})
                if meta.get("goal"):
                    vals["GOAL"] = meta["goal"]
            else:
                vals.update({"DRAFT / IN REVIEW / APPROVED - FROZEN": "DRAFT",
                             "YYYY-MM-DD - cycle end date": str(meta["cutoff"])})
            tpl = "phase-3/TPL-CYCLE-PLAN.md" if kind == "plan" else "phase-3/TPL-CYCLE-CLOSE.md"
            new = from_template(tpl, vals, region)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(new, encoding="utf-8")
        print(f"Wrote {rel}. Fill the remaining {{{{...}}}} fields, then: python3 {tool_rel(root)}/check_template.py --artifact {rel}")
        return report([], warns)
    # --check
    if not f.is_file():
        return report(errs + [f"{rel} not found; generate it with: sr.py cycle {kind} {nn} --write"], warns)
    text = f.read_text(encoding="utf-8")
    spans = R.gen_regions(text)
    if not spans or text[spans[0][0]:spans[0][1]] != region:
        errs.append(f"{rel}: generated sections are out of date; run sr.py cycle {kind} {nn} --write")
    ok, msg = template_check(root, f)
    if not ok:
        errs.append(msg)
    if kind == "close":
        errs += carry_decision_errors(text, meta["carried"], rel)
    return report(errs, warns, f"{rel}: OK")


def cmd_status(args, root):
    git(root, "fetch", "origin", "--quiet")
    ev = cycle_events(root)
    nn = args.cycle or current_cycle(root, ev)
    if not nn:
        print("No frozen cycle plan is open. The PL makes one with: sr.py cycle plan <nn> --write")
        return 1
    plan, sha = frozen_plan(root, nn, ev)
    if plan is None:
        print(f"Cycle {nn:02d} plan is not frozen yet.")
        return 1
    today = TODAY()
    rows, touched = [], defaultdict(list)
    d = dev_ref(root)
    for r in plan_rows(plan):
        sid = r["SR ID"]
        state = sr_state(root, sid)
        cps = checkpoints(record_text(root, sid))
        last = max([n for n, c in cps.items() if c.get("Status", "").upper() == "DONE"], default=0)
        nxt = next((CHECKPOINTS[n - 1] for n in range(1, NCP + 1) if n in cps and not cp_done(cps, n)), "N/A")
        blocked = [f"{x} ({t})" for x, t in plan_deps(root, sid) if state == "NOT STARTED" and not dep_status(root, x, t)[0]]
        fin = R.parse_date(r.get("Finish", ""))
        late = "LATE" if state != "DONE" and fin and today > fin else ""
        br = remote_branches(root, sid)
        if br and state != "DONE" and d:
            ref = f"origin/{br[0]}" if git(root, "rev-parse", "--verify", "--quiet", f"origin/{br[0]}") else br[0]
            for p in (git(root, "diff", "--name-only", f"{d}...{ref}") or "").splitlines():
                if not p.startswith(IMPL_DIR + "/"):
                    touched[p].append(sid)
        rows.append([sid, r["Assignee"], state + (" - BLOCKED: " + "; ".join(blocked) if blocked else ""),
                     f"{last} - {CHECKPOINTS[last - 1]}" if last else "N/A", nxt if state != "DONE" else "N/A",
                     r.get("Finish", ""), late or "on track" if state != "DONE" else "N/A"])
    print(f"## Cycle {nn:02d} status (frozen plan @ {short(sha)}, as of {today})\n")
    print(table(["SR ID", "Assignee", "State", "Last checkpoint", "Next step", "Planned finish", "Schedule"], rows))
    over = {p: s for p, s in touched.items() if len(s) > 1}
    if over:
        print("\nOverlap warning - files changed on more than one open branch (talk early):")
        for p, s in sorted(over.items()):
            print(f"  {p}: {', '.join(s)}")
    return 0


# ------------------------------------------------------------------ implementation record helpers
def record_path(root, sid):
    return root / IMPL_DIR / f"{sid}.md"


def set_rows(text, heading_rx, rows):
    """Replace the data rows of the first table under the heading matching heading_rx."""
    lines = text.splitlines()
    inside, i = False, 0
    while i < len(lines):
        s = lines[i].strip()
        if re.match(r"^#{1,6}\s", s):
            if inside:
                break
            inside = bool(re.match(heading_rx, s))
        elif inside and s.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].strip()) <= set("|-: "):
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            lines[i + 2:j] = ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
            return "\n".join(lines) + ("\n" if text.endswith("\n") else "")
        i += 1
    return text


def set_field(text, name, value):
    return re.sub(r"^(\|\s*" + re.escape(name) + r"\s*\|).*?\|\s*$", lambda m: f"{m.group(1)} {value} |",
                  text, count=1, flags=re.M)


def sr_items(root, sid):
    """(B/ER/VR IDs, AC IDs) from the SR file."""
    st = sr_file(root, sid).read_text(encoding="utf-8")
    items = [r[0] for n in (6, 7, 9) for r in R.section_rows(st, n) if r and re.match(r"^(B|ER|VR)\d+$", r[0])]
    acs = [r[0] for r in R.section_rows(st, 10) if r and re.match(rf"^{re.escape(sid)}-AC\d{{2}}$", r[0])]
    return items, acs


def change_list(text):
    return [r for r in heading_tables(text, r"^###\s+3\.3") if not R.is_na(r.get("File", "N/A")) and "{{" not in r.get("File", "")]


def ac_forms(a):
    """An AC ID as written in test code: as is, or with hyphens as underscores (for languages that need it)."""
    return {a, a.replace("-", "_")}


def has_ac(a, s):
    s = s or ""
    return any(f.lower() in s.lower() for f in ac_forms(a))


def test_plan(text):
    return [r for r in heading_tables(text, r"^###\s+3\.4") if not R.is_na(r.get("AC ID", "N/A"))
            and "{{" not in r.get("Test file", "") + r.get("Test name", "")]


def sr_change(root, sid):
    """'CHANGE' or 'NEW' (SR files before TPL-SR v2.4 count as NEW)."""
    f = sr_file(root, sid)
    return (R.sr_change_type(f.read_text(encoding="utf-8")) if f else None) or "NEW"


def char_tests(text):
    """Characterization test rows (record section 3.9), placeholders and N/A rows excluded."""
    return [r for r in heading_tables(text, r"^###\s+3\.9") if not R.is_na(r.get("CT ID", "N/A"))
            and "{{" not in "".join(r.values())]


def char_plan_errors(root, sid, text, acs):
    """Plan rules for section 3.9: a CHANGE SR pins the behaviour it changes before changing it."""
    errs, warns = [], []
    rows = char_tests(text)
    if sr_change(root, sid) != "CHANGE":
        if rows:
            errs.append(f"characterization tests (3.9) are for CHANGE SRs; {sid} is NEW: write 'N/A - new behaviour'")
        return errs, warns
    if not heading_tables(text, r"^###\s+3\.9"):
        return [f"{sid} is a CHANGE SR but the record has no section 3.9 (Characterization Tests); "
                "recreate it from TPL-IMPL v1.2"], warns
    if not rows:
        errs.append(f"{sid} is a CHANGE SR: list at least one characterization test (3.9) for the current behaviour it changes")
    seen = set()
    globs = cfg(root)["test_globs"]
    for r in rows:
        cid = r.get("CT ID", "")
        if not re.fullmatch(r"CT\d{2}", cid) or cid in seen:
            errs.append(f"characterization test ID '{cid}' must be CT## and unique")
        seen.add(cid)
        after = r.get("After change", "").strip()
        m = re.fullmatch(r"UPDATED \((\S+)\)", after, re.I)
        if after.upper() != "KEPT" and not (m and m.group(1) in acs):
            errs.append(f"characterization test {cid}: After change '{after}' must be KEPT or UPDATED (<AC ID of {sid}>)")
        if not matches(r.get("Test file", ""), globs):
            warns.append(f"characterization test {cid}: {r.get('Test file')} does not match test_globs in {CONFIG}")
    return errs, warns


def char_test_errors(root, sid, text):
    """Each characterization test exists, and was committed before the first commit that changed existing code."""
    if sr_change(root, sid) != "CHANGE":
        return []
    errs = []
    d = dev_ref(root)
    commits = (git(root, "rev-list", "--reverse", "--topo-order", f"{d}..HEAD") or "").split() if d else []
    pos = {c: n for n, c in enumerate(commits)}
    globs = cfg(root)["test_globs"]
    code = [r["File"] for r in change_list(text) if r.get("Action", "").upper() == "MODIFY" and not matches(r["File"], globs)]
    first_code = None
    if code and commits:
        idx = [pos[c] for c in (git(root, "log", "--format=%H", f"{d}..HEAD", "--", *code) or "").split() if c in pos]
        first_code = min(idx) if idx else None
    for r in char_tests(text):
        tf, name, cid = r.get("Test file", ""), r.get("Test name", ""), r.get("CT ID", "")
        p = root / tf
        if not p.is_file() or name not in p.read_text(encoding="utf-8", errors="ignore"):
            errs.append(f"characterization test {cid}: '{name}' not found in {tf}")
            continue
        if first_code is None:
            continue
        adds = [pos[c] for c in (git(root, "log", "--format=%H", "-S", name, f"{d}..HEAD", "--", tf) or "").split() if c in pos]
        if adds and min(adds) >= first_code:
            errs.append(f"characterization test {cid} ('{name}') was first committed with or after the first change to "
                        f"existing code; commit it on its own first, run it on the unchanged code, then change the code")
    return errs


def last_code_commit(root, sid):
    return git(root, "log", "-1", "--format=%h", "HEAD", "--", ".", f":(exclude){IMPL_DIR}/{sid}.md")


def plan_check(root, sid, text, fp=None):
    errs, warns = [], []
    pc = kv(text, r"^###\s+3\.1")
    sect = text[text.find("## 3. Implementation Plan"):text.find("## 4. Plan Amendments")]
    if "{{" in re.sub(r"<!--.*?-->", "", sect, flags=re.S):
        errs.append("implementation plan (section 3) still has {{...}} placeholders")
    if fp and pc.get("Based on brief fingerprint") != fp:
        errs.append(f"plan is based on brief {pc.get('Based on brief fingerprint')} but the current brief is {fp}; "
                    "review what changed (sr.py resume) and amend the plan")
    items, acs = sr_items(root, sid)
    cl = change_list(text)
    impl = set()
    for r in cl:
        if r.get("Action", "").upper() not in ("CREATE", "MODIFY", "DELETE"):
            errs.append(f"change list: {r.get('File')} action '{r.get('Action')}' must be CREATE, MODIFY or DELETE")
        for tok in [x.strip() for x in r.get("Implements", "").split(";") if x.strip()]:
            if tok.upper().startswith("SUPPORT -"):
                continue
            if tok not in items:
                errs.append(f"change list: {r.get('File')} implements '{tok}', which is not a B#, ER# or VR# of {sid} "
                            "(use 'SUPPORT - reason' for wiring files)")
            impl.add(tok)
    for i in items:
        if i not in impl:
            errs.append(f"{i} of {sid} is not implemented by any file in the change list")
    tp = test_plan(text)
    for a in acs:
        rows = [r for r in tp if r.get("AC ID") == a]
        if not rows:
            errs.append(f"{a} has no row in the test plan")
        for r in rows:
            if not has_ac(a, r.get("Test name", "")):
                errs.append(f"test plan: test name '{r.get('Test name')}' must contain {a} (or {a.replace('-', '_')})")
    for r in tp:
        if r.get("AC ID") not in acs:
            errs.append(f"test plan: '{r.get('AC ID')}' is not an acceptance criterion of {sid}")
    e, w = char_plan_errors(root, sid, text, acs)
    errs += e; warns += w
    ids, first = sr_design(root, sid)
    dst = R.design_status(root)
    for r in heading_tables(text, r"^###\s+3\.5"):
        i = r.get("Item ID", "N/A")
        if R.is_na(i):
            continue
        if i not in ids:
            errs.append(f"design item {i} is not linked to {sid} in the design documents (SR Coverage)")
        elif r.get("Use", "").upper() == "CHANGE" and first.get(i) not in (None, sid):
            errs.append(f"design item {i} belongs to {first[i]} (first-SR rule); {sid} may only USE it")
        elif r.get("Use", "").upper() == "CHANGE" and dst.get(i, "").strip().lower().startswith("existing (as-is)"):
            errs.append(f"design item {i} is existing and was not planned for change at Stage 3; changing it needs "
                        f"a change request that sets its status to 'Change - Phase 3 ({sid})'")
    arch = (root / R.DESIGN_DIR / "ARCHITECTURE.md")
    at = arch.read_text(encoding="utf-8") if arch.is_file() else ""
    stack = " ".join(r.get("Technology", "") for r in heading_tables(at, r"^##\s+8\.")).lower()
    for r in heading_tables(text, r"^###\s+3\.6"):
        pkg = r.get("Package", "N/A")
        if R.is_na(pkg):
            continue
        if pkg.lower() not in stack:
            errs.append(f"new dependency '{pkg}' is not in ARCHITECTURE.md section 8 (technology stack); "
                        "it needs an architecture change first")
    paths = {r.get("Component ID"): r.get("Repository path", "").strip().lstrip("./") for r in heading_tables(at, r"^###\s+11\.1")}
    mine = [paths[c] for c in ids if c in paths and paths[c]]
    for r in cl:
        f = r.get("File", "")
        if any(f.startswith(p) for p in mine):
            continue
        other = [c for c, p in paths.items() if p and f.startswith(p)]
        if other:
            errs.append(f"change list: {f} is in component {other[0]}, which is not linked to {sid}")
        elif mine:
            warns.append(f"change list: {f} is outside the SR's component paths ({', '.join(mine)})")
    cx = P.load_sizing(root).get(sid, {}).get("cx") or \
        {r[0]: r[1] for r in R.section_rows(sr_file(root, sid).read_text(encoding="utf-8"), 1)}.get("Complexity", "").upper()
    limit = {"LOW": 6, "MEDIUM": 12, "HIGH": 25}.get(cx)
    if limit and len(cl) > limit:
        warns.append(f"change list has {len(cl)} files for a {cx} SR (guide: up to {limit}); the SR may be oversize")
    return errs, warns


def plan_vs_diff(root, sid, text):
    changed = changed_files(root)
    impl = f"{IMPL_DIR}/{sid}.md"
    planned = {r.get("File") for r in change_list(text)} | {r.get("Test file") for r in test_plan(text)} | \
        {r.get("Test file") for r in char_tests(text)}
    ignore = cfg(root)["diff_ignore"]
    errs, warns = [], []
    unplanned, extra = [], []
    for f in changed:
        if under(f, PROTECTED):
            errs.append(f"{f} must not be changed in a feature branch (owned by planning or generated on dev)")
        elif f.startswith(IMPL_DIR + "/") and f != impl:
            errs.append(f"{f} is another SR's implementation record")
        elif f in planned:
            continue
        elif f == impl or under(f, IMPLICIT_OK) or matches(f, ignore):
            extra.append(f)
        else:
            unplanned.append(f)
    for f in unplanned:
        errs.append(f"{f} changed but is not in the implementation plan; amend the plan (section 4) or revert it")
    untouched = sorted(p for p in planned if p and p not in changed)
    for f in untouched:
        warns.append(f"{f} is planned but unchanged")
    stats = {"planned": len([p for p in planned if p]), "changed": len(changed), "unplanned": len(unplanned),
             "untouched": len(untouched), "extra": len(extra)}
    return errs, warns, stats


def test_files(root):
    out = git(root, "ls-files")
    files = out.splitlines() if out else [str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()]
    globs = cfg(root)["test_globs"]
    return [f for f in files if matches(f, globs) and not f.startswith(("docs/", ".aidlc/", "tools/"))]


def ac_test_map(root, sid):
    _, acs = sr_items(root, sid)
    found = {a: [] for a in acs}
    for f in test_files(root):
        try:
            t = (root / f).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for a in acs:
            if has_ac(a, t):
                found[a].append(f)
    return found


# ------------------------------------------------------------------ AI code review
def ai_parts(text):
    find = [r for r in heading_tables(text, r"^###\s+5\.2") if not R.is_na(r.get("Finding ID", "N/A"))]
    res = {r.get("Rule ID"): r for r in heading_tables(text, r"^###\s+5\.3")}
    waiv = [r for r in heading_tables(text, r"^###\s+5\.4") if not R.is_na(r.get("Finding ID", "N/A"))]
    return kv(text, r"^###\s+5\.1"), find, res, waiv


def ai_review_check(root, sid, text):
    """(errors, warnings, open counts)."""
    rules, versions, errs = load_rules(root)
    errs = list(errs)
    warns = []
    ctl, find, res, waiv = ai_parts(text)
    team = R.read_team(root) or {}
    rc = ctl.get("Reviewed commit", "")
    if R.is_na(rc or "N/A"):
        errs.append("AI code review not done yet (5.1 Reviewed commit is N/A)")
    else:
        lc = last_code_commit(root, sid)
        if lc and not same_sha(rc, lc):
            errs.append(f"AI code review covers commit {rc}, but the last code commit is {lc}; review the new changes "
                        "and update 5.1-5.3")
        syn = ctl.get("Synced with dev at", "")
        if git(root, "merge-base", "--is-ancestor", syn, "HEAD") is None:
            errs.append(f"'Synced with dev at' {syn} is not in this branch's history")
    open_ = {"BLOCKER": 0, "MAJOR": 0}
    seen = set()
    for r in find:
        fid, sev, rid, resn = r.get("Finding ID"), r.get("Severity", "").upper(), r.get("Rule ID", ""), r.get("Resolution", "").upper()
        if not re.match(r"^AIR-\d{2,}$", fid or ""):
            errs.append(f"finding ID '{fid}' must be AIR-##")
        if fid in seen:
            errs.append(f"finding {fid} listed twice")
        seen.add(fid)
        if sev not in SEV:
            errs.append(f"{fid}: severity '{sev}' must be one of {', '.join(SEV)}")
        if rid.upper() != "GENERAL" and rid not in rules:
            errs.append(f"{fid}: rule '{rid}' is not in the checklist or security policy (or use GENERAL)")
        if resn not in RESOLUTIONS:
            errs.append(f"{fid}: resolution '{resn}' must be FIXED, NOT AN ISSUE, DEFERRED or WAIVED")
        if R.is_na(r.get("Note", "N/A")) and resn in ("NOT AN ISSUE", "DEFERRED", "WAIVED"):
            errs.append(f"{fid}: {resn} needs a one-line justification in Note")
        if sev in ("BLOCKER", "MAJOR"):
            ok = resn in ("FIXED", "NOT AN ISSUE")
            if resn == "WAIVED":
                need = ["TECH LEADER"] + (["PROJECT MANAGER"] if rules.get(rid, {}).get("set") == "SECURITY" else [])
                have = {w.get("Role", "").upper() for w in waiv if w.get("Finding ID") == fid
                        and team.get(w.get("Waived by", "").lower(), "").upper() == w.get("Role", "").upper()}
                miss = [x for x in need if x not in have]
                if miss:
                    errs.append(f"{fid}: {sev} waiver needs {' and '.join(miss)} (named in the Team table with that role)")
                else:
                    ok = True
            elif resn == "DEFERRED":
                errs.append(f"{fid}: {sev} findings cannot be DEFERRED; fix or waive them")
            if not ok:
                open_[sev] += 1
    for w in waiv:
        if w.get("Finding ID") not in seen:
            errs.append(f"waiver for unknown finding {w.get('Finding ID')}")
    for rid in rules:
        r = res.get(rid)
        v = (r or {}).get("Result", "").upper()
        if r is None:
            errs.append(f"rule {rid} has no row in 5.3 Rule Results")
        elif not (v in ("PASS", "FIXED") or v.startswith("N/A -")):
            errs.append(f"rule {rid}: result '{r.get('Result')}' must be PASS, FIXED or N/A - reason")
    for rid in res:
        if rid not in rules and not R.is_na(rid or "N/A"):
            warns.append(f"5.3 lists {rid}, which is not a current rule")
    if open_["BLOCKER"] or open_["MAJOR"]:
        errs.append(f"{open_['BLOCKER']} open BLOCKER and {open_['MAJOR']} open MAJOR findings")
    return errs, warns, open_


def ai_summary_tables(root, sid, text):
    rules, versions, _ = load_rules(root)
    ctl, find, res, waiv = ai_parts(text)
    errs, _, open_ = ai_review_check(root, sid, text)
    rc = ctl.get("Reviewed commit", "N/A")
    if R.is_na(rc or "N/A"):
        result = "NOT REVIEWED"
    elif errs:
        pend = sum(1 for rid in rules if not ((res.get(rid) or {}).get("Result", "").upper() in ("PASS", "FIXED")
                                              or (res.get(rid) or {}).get("Result", "").upper().startswith("N/A -")))
        result = f"FAIL - {open_['BLOCKER']} open BLOCKER / {open_['MAJOR']} open MAJOR / {pend} rules not concluded"
    else:
        result = "PASS - 0 open BLOCKER / 0 open MAJOR"
    t1 = table(["Field", "Value"], [
        ["Reviewed commit", rc or "N/A"], ["Synced with dev at", ctl.get("Synced with dev at", "N/A")],
        ["Rule sets", "; ".join(f"{k.lower()} {v}" for k, v in versions.items()) or "N/A"],
        ["Result", result], ["Waivers", len({w.get('Finding ID') for w in waiv}) or "none"],
        ["Review rounds", ctl.get("Review rounds", "0")]])
    t2 = table(["Finding ID", "Severity", "Rule ID", "Location", "Resolution"],
               [[r.get("Finding ID"), r.get("Severity"), r.get("Rule ID"), r.get("Location"), r.get("Resolution")] for r in find]
               or [["N/A - no findings", "N/A", "N/A", "N/A", "N/A"]])
    rows = []
    for s in ("CHECKLIST", "SECURITY"):
        ids = [i for i, r in rules.items() if r["set"] == s]
        vals = [(res.get(i) or {}).get("Result", "").upper() for i in ids]
        rows.append([s.lower(), sum(v == "PASS" for v in vals), sum(v == "FIXED" for v in vals),
                     sum(v.startswith("N/A") for v in vals), len(ids)])
    t3 = table(["Rule set", "Passed", "Fixed", "Not applicable", "Total"], rows)
    return "\n\n".join([t1, t2, t3]), result


def ai_region(root, sid, text):
    body, _ = ai_summary_tables(root, sid, text)
    return gen("### 5.5 Summary for the Pull Request\n" + body)


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


# ------------------------------------------------------------------ developer commands
def need_cycle(root):
    ev = cycle_events(root)
    nn = current_cycle(root, ev)
    if not nn:
        return None, None, ["no frozen cycle plan is open: the Project Leader generates, gets approval for and "
                            "merges CYCLE-<nn>-PLAN.md first (sr.py cycle plan <nn> --write)"]
    plan, _ = frozen_plan(root, nn, ev)
    return nn, plan_rows(plan), []


def queue(rows, name):
    mine = [r for r in rows if name in assignee_names(r.get("Assignee"))]
    return sorted(mine, key=lambda r: (r.get("Start", ""), R.natkey(r["SR ID"])))


def cmd_next(args, root):
    nn, rows, errs = need_cycle(root)
    if errs:
        return report(errs, [])
    name, email = me(root)
    if not name:
        return report([f"your git user.email '{email}' is not in {R.TEAM_PATH} section 3 (Email column)"], [])
    out, pick = [], None
    for r in queue(rows, name):
        sid = r["SR ID"]
        state = sr_state(root, sid)
        unmet = [f"{d} ({t}): {why}" for d, t in plan_deps(root, sid) for ok, why in [dep_status(root, d, t)] if not ok]
        ready = state == "NOT STARTED" and not unmet
        if state == "IN PROGRESS" and pick is None:
            pick = (sid, "resume")
        if ready and pick is None:
            pick = (sid, "start")
        out.append([sid, r.get("Start"), r.get("Finish"), state, "; ".join(unmet) or "N/A - none"])
    print(f"## {name}: queue in cycle {nn:02d}\n")
    print(table(["SR ID", "Planned start", "Planned finish", "State", "Blocked by"], out) if out else "N/A - nothing assigned")
    if pick:
        print(f"\nNext: {'continue' if pick[1] == 'resume' else 'start'} {pick[0]}" +
              (f"  ->  python3 tools/aidlc/sr.py start {pick[0]}" if pick[1] == "start" else
               "  ->  git checkout its branch, then: python3 tools/aidlc/sr.py resume"))
    else:
        print("\nNothing ready: every SR in your queue is done or blocked. Tell the Project Leader.")
    return 0


def cmd_start(args, root):
    if not args.sr:
        return cmd_next(args, root)
    sid = args.sr
    nn, rows, errs = need_cycle(root)
    if errs:
        return report(errs, [])
    warns = []
    row = next((r for r in rows if r["SR ID"] == sid), None)
    if row is None:
        return report([f"{sid} is not committed in the frozen cycle {nn:02d} plan. Ask the Project Leader: a swap is "
                       "logged as a 'Cycle deviation' in AUDIT.md, the plan itself does not change"], [])
    name, email = me(root)
    if not name:
        return report([f"your git user.email '{email}' is not in {R.TEAM_PATH} section 3 (Email column)"], [])
    if name not in assignee_names(row.get("Assignee")):
        warns.append(f"{sid} is assigned to {row.get('Assignee')}, not {name}; it will be recorded in the "
                     "implementation record (section 8) and shown in the cycle close")
    if merged_date(root, sid):
        return report([f"{sid} is already merged to dev"], [])
    git(root, "fetch", "origin", "--quiet")
    _, reg = registry(root)
    br = f"feature/{sid}-{slug(reg[sid]['Title'])}"
    cur = current_branch(root)
    existing = remote_branches(root, sid)
    if existing and cur not in existing:
        return report([f"{sid} is already started on {existing[0]}. To continue it: git fetch origin && "
                       f"git checkout {existing[0]} && python3 tools/aidlc/sr.py resume"], warns)
    unmet = [f"{d} ({t}): {why}" for d, t in plan_deps(root, sid) for ok, why in [dep_status(root, d, t)] if not ok]
    if unmet:
        report([f"{sid} is blocked by " + "; ".join(unmet)], warns)
        print("Run 'python3 tools/aidlc/sr.py next' for your next ready SR.")
        return 1
    if branch_sr(cur) != sid:
        report([], warns)
        print(f"Checks passed for {sid}. Create its branch from the latest dev, then run start again:\n\n"
              f"  git fetch origin\n  git checkout -b {br} origin/{cfg(root)['dev_branch']}\n"
              f"  python3 tools/aidlc/sr.py start {sid}")
        return 0
    rp = record_path(root, sid)
    if rp.is_file():
        print(f"{IMPL_DIR}/{sid}.md already exists on this branch; use: python3 tools/aidlc/sr.py resume")
        return 0
    out, fp, berrs, _ = write_brief(root, sid)
    if berrs:
        return report(["implementation brief cannot be generated, so the SR cannot start:"] + berrs, warns)
    rules, _, rerrs = load_rules(root)
    if rerrs:
        return report(rerrs, warns)
    st = sr_file(root, sid).read_text(encoding="utf-8")
    ver = {r[0]: r[1] for r in R.section_rows(st, 1)}.get("Version", reg[sid]["Current version"])
    ids, first = sr_design(root, sid)
    pend = pending_items(design_docs(root), sid)
    today = str(TODAY())
    t = from_template("phase-3/TPL-IMPL.md", {"SR_ID": sid, "SR_TITLE": reg[sid]["Title"], "X.Y": ver, "NN": f"{nn:02d}",
                                              "NAME": name, "feature/SR_ID-slug": br, "FINGERPRINT": fp,
                                              "YYYY-MM-DD": today, "vN": "v1", "DRAFT / APPROVED": "DRAFT",
                                              "N": "0"})
    t = t.replace("{{NAME (DEVELOPER) or N/A - not yet approved}}", "N/A - not yet approved")
    t = t.replace("{{YYYY-MM-DD or N/A - not yet approved}}", "N/A - not yet approved")
    t = t.replace("{{SHORT_SHA of the last commit that changed code or N/A - not reviewed yet}}", "N/A - not reviewed yet")
    t = t.replace("{{SHORT_SHA of origin/dev or N/A - not reviewed yet}}", "N/A - not reviewed yet")
    cps = []
    for n, c in enumerate(CHECKPOINTS, 1):
        s, d = "PENDING", "N/A"
        if n == 1:
            s, d = "DONE", today
        if n == 2 and not pend:
            s = "N/A - no deferred design items"
        cps.append([n, c, s, d, "N/A - none"])
    t = set_rows(t, r"^##\s+2\.\s+Checkpoints", cps)
    _, acs = sr_items(root, sid)
    t = set_rows(t, r"^###\s+3\.4", [[a, "{{PATH}}", "{{TEST_NAME containing " + a + "}}", "{{POSITIVE / NEGATIVE / BOUNDARY}}"] for a in acs])
    t = set_rows(t, r"^###\s+3\.5", [[i, "CHANGE" if first.get(i) == sid else "USE",
                                      "first SR: complete its detailed design" if first.get(i) == sid else
                                      (f"designed by {first[i]}" if first.get(i) else "approved at Stage 3")] for i in ids]
                 or [["N/A - none", "N/A", "N/A"]])
    t = set_rows(t, r"^###\s+3\.6", [["N/A - none", "N/A", "N/A", "N/A"]])
    t = set_rows(t, r"^###\s+3\.7", [["1", "N/A - none", "N/A"]])
    t = set_rows(t, r"^###\s+3\.8", [["1", "N/A - none", "N/A", "N/A"]])
    t = set_rows(t, r"^###\s+3\.9", [["CT01", "{{CURRENT_BEHAVIOUR this SR changes}}", "{{PATH}}", "{{TEST_NAME}}",
                                      "{{KEPT / UPDATED (AC ID)}}"]] if sr_change(root, sid) == "CHANGE"
                 else [["N/A - new behaviour", "N/A", "N/A", "N/A", "N/A"]])
    t = set_rows(t, r"^##\s+4\.\s+Plan Amendments", [["N/A - none", "N/A", "N/A", "N/A", "N/A"]])
    t = set_rows(t, r"^###\s+5\.2", [["N/A - no findings", "N/A", "N/A", "N/A", "N/A", "N/A", "N/A"]])
    t = set_rows(t, r"^###\s+5\.3", [[rid, "PENDING", "N/A - none"] for rid in sorted(rules, key=R.natkey)])
    t = set_rows(t, r"^###\s+5\.4", [["N/A - none", "N/A", "N/A", "N/A", "N/A"]])
    t = set_rows(t, r"^##\s+6\.\s+Effort", [[today, "0", "Started"]])
    t = set_field(t, "Remaining hours", "N/A - not carried over")
    t = set_field(t, "Reason", "N/A - not carried over")
    hand = [[today, "STARTED BY NON-ASSIGNEE", row.get("Assignee"), name, "{{REASON}}"]] if any("not " + name in w for w in warns) else \
        [["N/A - none", "N/A", "N/A", "N/A", "N/A"]]
    t = set_rows(t, r"^##\s+8\.\s+Handover", hand)
    t = R.replace_regions(t, [ai_region(root, sid, t)])
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(t, encoding="utf-8")
    report([], warns)
    print(f"Started {sid} on {br}.\n  Brief:  {out.relative_to(root)} (fingerprint {fp}, not committed)\n"
          f"  Record: {IMPL_DIR}/{sid}.md\nNext:\n"
          + ("  1. Detailed design of: " + ", ".join(p[2] for p in pend) + " -> Tech Leader approval (gate 3.2) -> checkpoint 2\n" if pend else "")
          + "  2. AI drafts the implementation plan (record section 3); you approve it (3.1) -> checkpoint 3\n"
          f"  3. Commit the record and push the branch now (recommended): git add {IMPL_DIR}/{sid}.md && "
          f"git commit -m \"{sid}: start\" && git push -u origin {br}")
    return 0


def cmd_resume(args, root):
    sid = branch_sr(current_branch(root))
    if not sid:
        return report([f"current branch '{current_branch(root)}' is not a feature/<SR ID>-<slug> branch"], [])
    rp = record_path(root, sid)
    if not rp.is_file():
        return report([f"{IMPL_DIR}/{sid}.md not found on this branch; run: python3 tools/aidlc/sr.py start {sid}"], [])
    text = rp.read_text(encoding="utf-8")
    errs, warns = [], []
    git(root, "fetch", "origin", "--quiet")
    d = dev_ref(root)
    behind = int(git(root, "rev-list", "--count", f"HEAD..{d}") or 0) if d else 0
    if behind:
        warns.append(f"branch is {behind} commit(s) behind {d}; sync now to keep conflicts small: git merge {d}")
    out, fp, berrs, old = write_brief(root, sid)
    errs += berrs
    recfp = kv(text, r"^##\s+1\.").get("Brief fingerprint")
    if fp and recfp != fp:
        changed = brief_changes(old, out.read_text(encoding="utf-8")) if old else []
        warns.append(f"the brief changed since the SR started (record {recfp}, now {fp})" +
                     (f" in: {', '.join(changed)}" if changed else "") +
                     ". Check the change, then: sr.py brief " + sid + " --accept")
    me_name, _ = me(root)
    dev_name = kv(text, r"^##\s+1\.").get("Developer")
    if me_name and dev_name and me_name != dev_name:
        warns.append(f"record developer is {dev_name}; you are {me_name}. Add a HANDOVER row to section 8 "
                     "(the Project Leader logs the reassignment as a 'Cycle deviation')")
    cps = checkpoints(text)
    nxt = next((n for n in range(1, NCP + 1) if not cp_done(cps, n)), None)
    pc = kv(text, r"^###\s+3\.1")
    report(errs, warns)
    print(f"{sid}: plan {pc.get('Plan version')} {pc.get('Status')}; next checkpoint: "
          f"{f'{nxt} - {CHECKPOINTS[nxt - 1]}' if nxt else 'all done - waiting for merge'}")
    if nxt == 3 or (nxt and nxt > 3 and pc.get("Status", "").upper() != "APPROVED"):
        print("The AI must not change code until the plan in section 3 is approved by you (3.1 Status APPROVED).")
    return 1 if errs else 0


def cmd_review_id(args, root):
    """Next free review record ID, looking at dev and every pushed feature branch (parallel developers)."""
    code, _ = registry(root)
    git(root, "fetch", "origin", "--quiet")
    refs = [dev_ref(root) or "HEAD", "HEAD"] + [l.strip() for l in (git(root, "branch", "-r", "--list", "origin/feature/*") or "").splitlines() if l.strip()]
    best = 0
    for ref in refs:
        for p in (git(root, "ls-tree", "-r", "--name-only", ref, R.REVIEW_DIR) or "").splitlines():
            m = re.search(rf"{code}-RV-(\d{{3}})\.md$", p)
            if m:
                best = max(best, int(m.group(1)))
    for p in (root / R.REVIEW_DIR).rglob(f"{code}-RV-*.md") if (root / R.REVIEW_DIR).is_dir() else []:
        m = re.search(r"-RV-(\d{3})$", p.stem)
        if m:
            best = max(best, int(m.group(1)))
    print(f"{code}-RV-{best + 1:03d}")
    print("Push the review record soon: another developer's branch may take the same number until it is pushed "
          "(a clash shows up as an add/add conflict when syncing with dev; renumber the later one).", file=sys.stderr)
    return 0


def cmd_brief(args, root):
    out, fp, errs, old = write_brief(root, args.sr)
    if out:
        print(f"Wrote {out.relative_to(root)} (fingerprint {fp})")
        if old and old != out.read_text(encoding="utf-8"):
            ch = brief_changes(old, out.read_text(encoding="utf-8"))
            if ch:
                print("Changed since the previous brief: " + ", ".join(ch))
    warns = []
    if args.accept and out and not errs:
        rp = record_path(root, args.sr)
        if not rp.is_file():
            return report([f"{IMPL_DIR}/{args.sr}.md not found"], [])
        t = set_field(rp.read_text(encoding="utf-8"), "Brief fingerprint", fp)
        if kv(t, r"^###\s+3\.1").get("Status", "").upper() == "APPROVED":
            if kv(t, r"^###\s+3\.1").get("Based on brief fingerprint") != fp:
                warns.append("the approved plan is based on an older brief: check the change, add a row to section 4 "
                             f"(Plan Amendments), bump the plan version and set 'Based on brief fingerprint' to {fp}")
        else:
            t = set_field(t, "Based on brief fingerprint", fp)
        rp.write_text(t, encoding="utf-8")
        print(f"Accepted brief {fp} into {IMPL_DIR}/{args.sr}.md")
    return report(errs, warns)


def load_record(root, sid):
    rp = record_path(root, sid)
    if not rp.is_file():
        sys.exit(f"ERROR: {IMPL_DIR}/{sid}.md not found (run sr.py start {sid} on its feature branch)")
    return rp.read_text(encoding="utf-8")


def cmd_plan_check(args, root):
    text = load_record(root, args.sr)
    _, fp, berrs = build_brief(root, args.sr)
    errs, warns = plan_check(root, args.sr, text, fp)
    return report(berrs + errs, warns, f"Implementation plan for {args.sr}: OK - ready for your approval")


def cmd_pr_ready(args, root):
    sid = args.sr
    text = load_record(root, sid)
    errs, warns = [], []
    git(root, "fetch", "origin", "--quiet")
    d = dev_ref(root)
    behind = int(git(root, "rev-list", "--count", f"HEAD..{d}") or 0) if d else 0
    if behind:
        errs.append(f"branch is {behind} commit(s) behind {d}. Sync first: git merge {d} (resolve conflicts, "
                    "re-run ALL tests), then run pr-ready again")
    cps = checkpoints(text)
    for n in range(1, 6):
        if not cp_done(cps, n):
            errs.append(f"checkpoint {n} '{CHECKPOINTS[n - 1]}' is not DONE")
    pc = kv(text, r"^###\s+3\.1")
    dev_name = kv(text, r"^##\s+1\.").get("Developer", "")
    if pc.get("Status", "").upper() != "APPROVED" or dev_name.lower() not in pc.get("Approved by", "").lower():
        errs.append(f"implementation plan must be APPROVED by the developer ({dev_name}) in 3.1")
    _, fp, berrs = build_brief(root, sid)
    errs += berrs
    if kv(text, r"^##\s+1\.").get("Brief fingerprint") != fp:
        errs.append("brief is stale (fingerprint differs); run sr.py resume to see what changed")
    e, w = plan_check(root, sid, text, fp)
    errs += e; warns += w
    e, w, _ = plan_vs_diff(root, sid, text)
    errs += e; warns += w
    for a, fs in ac_test_map(root, sid).items():
        if not fs:
            errs.append(f"{a} does not appear in any test file")
    errs += char_test_errors(root, sid, text)
    for c in cfg(root)["local_checks"]:
        print(f"  running: {c}")
        r = subprocess.run(c, shell=True, cwd=root)
        if r.returncode != 0:
            errs.append(f"local check failed: {c}")
    rc = report(errs, warns, f"{sid}: ready for the AI code review. Set checkpoint 6 to DONE, then:\n"
                             f"  python3 tools/aidlc/sr.py review-rules {sid}   (rules + changed files for the AI)\n"
                             f"  record findings in section 5, fix them, then: python3 tools/aidlc/sr.py ai-review {sid} --write")
    return rc


def cmd_review_rules(args, root):
    rules, versions, errs = load_rules(root)
    if errs:
        return report(errs, [])
    print(f"## Review rules for {args.sr} (" + "; ".join(f"{k.lower()} {v}" for k, v in versions.items()) + ")\n")
    print(table(["Rule ID", "Set", "Severity", "Rule", "How to check"],
                [[i, r["set"].lower(), r["sev"] + (" (raised by project)" if r.get("raised") else ""), r["text"], r["how"]]
                 for i, r in sorted(rules.items(), key=lambda x: R.natkey(x[0]))]))
    d = dev_ref(root)
    print(f"\n## Changed files ({d}...HEAD)\n")
    for f in changed_files(root):
        print(f"- {f}")
    print(f"\nReview the diff (git diff {d}...HEAD) against these rules and the brief ({BRIEF_DIR}/{args.sr}-BRIEF.md). "
          "Record every finding in 5.2 and a result for every rule in 5.3; set 5.1 Reviewed commit to the last code commit "
          f"({last_code_commit(root, args.sr)}) and Synced with dev at to {short(git(root, 'rev-parse', d)) if d else 'N/A'}.")
    return 0


def cmd_ai_review(args, root):
    sid = args.sr
    rp = record_path(root, sid)
    text = load_record(root, sid)
    errs, warns, _ = ai_review_check(root, sid, text)
    region = ai_region(root, sid, text)
    spans = R.gen_regions(text)
    current = text[spans[0][0]:spans[0][1]] if spans else None
    if args.write:
        new = R.replace_regions(text, [region])
        if new is None:
            return report([f"{IMPL_DIR}/{sid}.md: GENERATED markers missing or altered"], [])
        rp.write_text(new, encoding="utf-8")
        print(f"Updated section 5.5 of {IMPL_DIR}/{sid}.md")
    elif current != region:
        errs.append("section 5.5 is out of date; run: sr.py ai-review " + sid + " --write")
    print(region.split("\n", 2)[2].rsplit("\n", 1)[0])
    return report(errs, warns, "AI code review: PASS")


def build_pr_body(root, sid, coverage=None):
    text = load_record(root, sid)
    _, reg = registry(root)
    c1 = kv(text, r"^##\s+1\.")
    pc = kv(text, r"^###\s+3\.1")
    amend = [r for r in heading_tables(text, r"^##\s+4\.\s+Plan") if not R.is_na(r.get("Version", "N/A"))]
    _, fp, _ = build_brief(root, sid)
    e, w, st = plan_vs_diff(root, sid, text)
    pe, pw = plan_check(root, sid, text, fp)
    d = dev_ref(root)
    behind = int(git(root, "rev-list", "--count", f"HEAD..{d}") or 0) if d else 0
    found = ac_test_map(root, sid)
    tpl_lines = R.template_file("phase-3/TPL-PR.md").read_text(encoding="utf-8").splitlines()
    ai, _ = ai_summary_tables(root, sid, text)
    parts = [tpl_lines[0], tpl_lines[1], f"# {sid}: {reg[sid]['Title']}", "",
             "## 1. Pull Request Control", table(["Field", "Value"], [
                 ["SR ID", sid], ["Cycle", c1.get("Cycle")], ["Developer", c1.get("Developer")],
                 ["Branch", c1.get("Branch")], ["Implementation record", f"{IMPL_DIR}/{sid}.md"],
                 ["Plan version", f"{pc.get('Plan version')} ({len(amend)} amendment(s))"],
                 ["Brief fingerprint", f"{fp} ({'current' if c1.get('Brief fingerprint') == fp else 'STALE'})"]]), "",
             "## 2. Approach", heading_text(text, r"^###\s+3\.2") or "N/A - not written", "",
             "## 3. Plan vs Actual", table(["Measure", "Value"], [
                 ["Planned files", st["planned"]], ["Changed files", st["changed"]],
                 ["Unplanned changes", st["unplanned"]], ["Planned but unchanged", st["untouched"]],
                 ["Allowed extra (record, design, reviews, lock files)", st["extra"]],
                 ["Plan-check warnings for the reviewer", "; ".join(pw) or "none"]]), "",
             "## 4. Acceptance Criteria and Tests", table(["AC ID", "Test file", "Test name", "Found in tests"],
                 [[r.get("AC ID"), r.get("Test file"), r.get("Test name"),
                   "YES" if r.get("Test file") in found.get(r.get("AC ID"), []) else "NO"] for r in test_plan(text)]
                 or [["N/A - no criteria", "N/A", "N/A", "NO"]]), "",
             "## 5. Quality Checks", table(["Check", "Result"], [
                 ["Synced with dev", f"{d} @ {short(git(root, 'rev-parse', d)) if d else 'N/A'} - " +
                  ("up to date" if not behind else f"BEHIND by {behind} commit(s)")],
                 ["Diff coverage (line / branch / function)", coverage or "N/A - measured in CI"],
                 ["Plan vs diff", "PASS" if not e else f"FAIL - {len(e)} issue(s)"],
                 ["Build, unit tests, lint, scanners", "See the CI pipeline of this pull request"]]), "",
             "## 6. AI Code Review", ai, ""]
    return "\n".join(parts)


def cmd_pr_body(args, root):
    cov = None
    if args.coverage_report:
        _, _, cov = diff_coverage(root, args.coverage_report)
    body = build_pr_body(root, args.sr, cov)
    if args.out:
        Path(args.out).write_text(body, encoding="utf-8")
        print(f"Wrote {args.out}; paste it as the pull request description.")
    else:
        print(body)
    return 0


# ------------------------------------------------------------------ coverage and AC tests
def changed_lines(root, base):
    out = git(root, "diff", "-U0", "--no-color", f"{base}...HEAD") or ""
    lines, cur = defaultdict(set), None
    for l in out.splitlines():
        if l.startswith("+++ "):
            p = l[4:].strip()
            cur = p[2:] if p.startswith("b/") else (None if p == "/dev/null" else p)
        elif l.startswith("@@") and cur:
            m = re.search(r"\+(\d+)(?:,(\d+))?", l)
            a, n = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
            lines[cur].update(range(a, a + n))
    return lines


def read_coverage(path):
    """{file: {"lines": {line: hits}, "branches": {line: [covered, total]}, "funcs": [[start, end, name, hits]],
    "has_br": bool, "has_fn": bool}} from LCOV or Cobertura XML."""
    t = Path(path).read_text(encoding="utf-8", errors="ignore")
    data = {}

    def entry(f):
        return data.setdefault(f, {"lines": {}, "branches": {}, "funcs": [], "has_br": False, "has_fn": False})
    if t.lstrip().startswith("<"):
        import xml.etree.ElementTree as ET
        root = ET.fromstring(t)
        sources = [s.text.strip() for s in root.iter("source") if s.text]
        for c in root.iter("class"):
            e = entry(c.get("filename", ""))
            ml = c.find("lines")
            for ln in (ml.iter("line") if ml is not None else c.iter("line")):
                try:
                    n, h = int(ln.get("number")), int(ln.get("hits", "0"))
                except (TypeError, ValueError):
                    continue
                e["lines"][n] = max(h, e["lines"].get(n, 0))
                m = re.search(r"\((\d+)/(\d+)\)", ln.get("condition-coverage", "") or "")
                if ln.get("branch") == "true" and m:
                    e["branches"][n] = [int(m.group(1)), int(m.group(2))]
                    e["has_br"] = True
            for meth in c.iter("method"):
                nums = [(int(l.get("number")), int(l.get("hits", "0"))) for l in meth.iter("line") if l.get("number")]
                if nums:
                    e["funcs"].append([min(n for n, _ in nums), max(n for n, _ in nums), meth.get("name", "?"),
                                       1 if any(h > 0 for _, h in nums) else 0])
                    e["has_fn"] = True
            e["has_br"] = e["has_br"] or root.get("branch-rate") not in (None, "0", "0.0") or root.get("branches-valid") not in (None, "0")
        for f in list(data):
            for s_ in sources:
                data.setdefault(s_.rstrip("/") + "/" + f, data[f])
    else:
        cur, fn_hits = None, {}
        for l in t.splitlines():
            if l.startswith("SF:"):
                cur, fn_hits = entry(l[3:].strip()), {}
            elif cur is None:
                continue
            elif l.startswith("DA:"):
                a_ = l[3:].split(",")
                try:
                    cur["lines"][int(a_[0])] = int(a_[1])
                except (IndexError, ValueError):
                    pass
            elif l.startswith("BRDA:"):
                a_ = l[5:].split(",")
                try:
                    n = int(a_[0])
                except (IndexError, ValueError):
                    continue
                b_ = cur["branches"].setdefault(n, [0, 0])
                b_[1] += 1
                b_[0] += 1 if a_[-1].strip() not in ("-", "0") else 0
                cur["has_br"] = True
            elif l.startswith(("BRF:",)):
                cur["has_br"] = True
            elif l.startswith("FN:"):
                a_ = l[3:].split(",")
                try:
                    start = int(a_[0])
                    end = int(a_[1]) if len(a_) >= 3 else None
                except ValueError:
                    continue
                cur["funcs"].append([start, end, a_[-1], 0])
                cur["has_fn"] = True
            elif l.startswith("FNDA:"):
                a_ = l[5:].split(",", 1)
                try:
                    fn_hits[a_[1]] = fn_hits.get(a_[1], 0) + int(a_[0])
                except (IndexError, ValueError):
                    pass
            elif l.startswith("FNF:"):
                cur["has_fn"] = True
            elif l.startswith("end_of_record"):
                for f_ in cur["funcs"]:
                    f_[3] = fn_hits.get(f_[2], f_[3])
                fs = sorted(cur["funcs"])
                for i, f_ in enumerate(fs):      # older LCOV: FN without end line -> up to the next function
                    if f_[1] is None:
                        f_[1] = (fs[i + 1][0] - 1) if i + 1 < len(fs) else 10 ** 9
                cur = None
    return data


def coverage_targets(root):
    c = cfg(root)
    t = {"line": 80.0, "branch": 70.0, "function": 80.0}
    if "coverage_min" in c and isinstance(c["coverage_min"], (int, float)):
        t["line"] = float(c["coverage_min"])
    t.update({k: float(v) for k, v in (c.get("coverage") or {}).items() if k in t})
    return t


def overall_coverage(root, cov):
    """({measure: pct or None}, {measure: [covered, total]}) over every non-test source file in the report."""
    tests = cfg(root)["test_globs"]
    cnt = {"line": [0, 0], "branch": [0, 0], "function": [0, 0]}
    has = {"branch": False, "function": False}
    seen = set()
    for f, e in cov.items():
        p = f.replace("\\", "/").lstrip("./")
        if id(e) in seen or matches(p, tests) or p.startswith(("docs/", "tools/")):
            continue
        seen.add(id(e))
        cnt["line"][1] += len(e["lines"])
        cnt["line"][0] += sum(1 for h in e["lines"].values() if h > 0)
        for c, t in e["branches"].values():
            cnt["branch"][0] += c
            cnt["branch"][1] += t
        cnt["function"][1] += len(e["funcs"])
        cnt["function"][0] += sum(1 for fn in e["funcs"] if fn[3] > 0)
        has["branch"] |= e["has_br"]
        has["function"] |= e["has_fn"]
    pct = {}
    for m, (c, t) in cnt.items():
        pct[m] = round(100.0 * c / t, 1) if t and has.get(m, True) else None
    return pct, cnt


def coverage_baseline(root):
    """{measure: pct} from .aidlc.json coverage_baseline (legacy projects), or None when not set."""
    b = cfg(root).get("coverage_baseline")
    if not isinstance(b, dict):
        return None
    out = {}
    for k in ("line", "branch", "function"):
        try:
            out[k] = float(b.get(k, 0) or 0)
        except (TypeError, ValueError):
            out[k] = 0.0
    return out


def diff_coverage(root, report_path, minimum=None):
    """(results {measure: pct or None}, problems, message) for changed lines, branches on changed lines and
    functions that contain a changed line."""
    tgt = coverage_targets(root)
    if minimum:
        tgt.update({k: v for k, v in minimum.items() if v is not None})
    if not Path(report_path).is_file():
        return None, [f"coverage report {report_path} not found"], "N/A - report missing"
    cov = read_coverage(report_path)
    tests = cfg(root)["test_globs"]
    cnt = {"line": [0, 0], "branch": [0, 0], "function": [0, 0]}
    missing, no_br, no_fn = [], [], []
    for f, ls in changed_lines(root, dev_ref(root)).items():
        if matches(f, tests) or f.startswith(("docs/", "tools/")):
            continue
        key = next((k for k in cov if k.replace("\\", "/").endswith(f) or f.endswith(k.replace("\\", "/").lstrip("./"))), None)
        if key is None:
            missing.append(f)
            continue
        e = cov[key]
        inst = [l for l in ls if l in e["lines"]]
        cnt["line"][1] += len(inst)
        cnt["line"][0] += sum(1 for l in inst if e["lines"][l] > 0)
        for l in ls:
            if l in e["branches"]:
                cnt["branch"][0] += e["branches"][l][0]
                cnt["branch"][1] += e["branches"][l][1]
        if inst and not e["has_br"]:
            no_br.append(f)
        touched = [fn for fn in e["funcs"] if any(fn[0] <= l <= fn[1] for l in ls)]
        cnt["function"][1] += len(touched)
        cnt["function"][0] += sum(1 for fn in touched if fn[3] > 0)
        if inst and not e["has_fn"]:
            no_fn.append(f)
    probs, res, parts = [], {}, []
    for m, label, unit in (("line", "Line", "changed lines"), ("branch", "Branch", "branches on changed lines"),
                           ("function", "Function", "changed functions")):
        cov_, tot = cnt[m]
        gap = {"branch": no_br, "function": no_fn}.get(m)
        if gap:
            res[m] = None
            probs.append(f"{label.lower()} coverage cannot be measured: the report has no {label.lower()} data for "
                         f"{', '.join(gap[:3])}{' ...' if len(gap) > 3 else ''}. "
                         + ("Enable branch coverage (e.g. pytest --cov-branch, Jest/JaCoCo/Istanbul record it by default)."
                            if m == "branch" else "Use an LCOV report (FN/FNDA records) or a Cobertura report with <methods>."))
            parts.append(f"{label} N/A - no data (min {tgt[m]:g}%)")
            continue
        if tot == 0:
            res[m] = None
            parts.append(f"{label} N/A - no {unit} (min {tgt[m]:g}%)")
            continue
        pct = round(100.0 * cov_ / tot, 1)
        res[m] = pct
        parts.append(f"{label} {pct}% of {tot} {unit} (min {tgt[m]:g}%)")
        if pct < tgt[m]:
            probs.append(f"{label.lower()} coverage {pct}% is below the minimum {tgt[m]:g}%")
    base = coverage_baseline(root)
    if base is not None:
        allp, _ = overall_coverage(root, cov)
        for m, label in (("line", "Line"), ("branch", "Branch"), ("function", "Function")):
            if allp[m] is None:
                parts.append(f"Overall {label.lower()} N/A - no data (baseline {base[m]:g}%)")
                if base[m] > 0:
                    probs.append(f"overall {label.lower()} coverage cannot be measured, but the baseline is {base[m]:g}%")
                continue
            parts.append(f"Overall {label.lower()} {allp[m]}% (baseline {base[m]:g}%)")
            if allp[m] < base[m]:
                probs.append(f"overall {label.lower()} coverage {allp[m]}% is below the codebase baseline {base[m]:g}% "
                             f"({R.BASELINE_PATH} 7.1); add tests so it does not drop")
    msg = "; ".join(parts) + (f"; not in report: {', '.join(missing)}" if missing else "")
    return res, probs, msg


def cmd_coverage(args, root):
    res, probs, msg = diff_coverage(root, args.report, {"line": args.min_line, "branch": args.min_branch,
                                                        "function": args.min_function})
    for part in msg.split("; "):
        print(f"  {part}")
    return report(probs, [], "Diff coverage: PASS")


def cmd_ac_tests(args, root):
    found = ac_test_map(root, args.sr)
    print(table(["AC ID", "Test files"], [[a, ", ".join(f) or "NONE"] for a, f in found.items()]))
    return report([f"{a} does not appear in any test file" for a, f in found.items() if not f], [])


# ------------------------------------------------------------------ CI and document checks
def freeze_errors(root, ev):
    errs = []
    for (nn, kind), e in sorted(ev.items()):
        errs += e["errors"]
        if e["merged"]:
            rel = cycle_path(nn, kind)
            f = root / rel
            cur = f.read_text(encoding="utf-8") if f.is_file() else None
            if cur != show(root, e["merged"], rel):
                errs.append(f"{rel} was changed after it was frozen at {short(e['merged'])}")
    return errs


def ci_feature(root, sid, args, ev):
    errs, warns = [], []
    nn = current_cycle(root, ev)
    plan, _ = frozen_plan(root, nn, ev) if nn else (None, None)
    if not nn or sid not in {r["SR ID"] for r in plan_rows(plan)}:
        errs.append(f"{sid} is not committed in the open frozen cycle plan" + (f" (cycle {nn:02d})" if nn else ""))
    d = dev_ref(root)
    if d and git(root, "merge-base", "--is-ancestor", d, "HEAD") is None:
        errs.append(f"branch is not up to date with {d}: merge {d} into it, re-run tests and the AI review")
    rp = record_path(root, sid)
    if not rp.is_file():
        return errs + [f"{IMPL_DIR}/{sid}.md is missing"], warns
    text = rp.read_text(encoding="utf-8")
    ok, msg = template_check(root, rp)
    if not ok:
        errs.append(msg)
    c1 = kv(text, r"^##\s+1\.")
    pc = kv(text, r"^###\s+3\.1")
    if pc.get("Status", "").upper() != "APPROVED" or c1.get("Developer", "?").lower() not in pc.get("Approved by", "").lower():
        errs.append(f"implementation plan is not APPROVED by the developer ({c1.get('Developer')})")
    cps = checkpoints(text)
    for n in range(1, 8):
        if not cp_done(cps, n):
            errs.append(f"checkpoint {n} '{CHECKPOINTS[n - 1]}' is not DONE")
    team = R.read_team(root)
    for n, gate in ((2, "3.2"),):
        c = cps.get(n, {})
        if c.get("Status", "").upper() == "DONE":
            rid = re.search(r"\b[A-Z][A-Z0-9]*-RV-\d{3}\b", c.get("Reference", ""))
            if not rid:
                errs.append(f"checkpoint {n} is DONE but cites no review record (gate {gate})"); continue
            g, e = R.verify_review(root, rid.group(0), team)
            errs += e
            if not e and g != gate:
                errs.append(f"checkpoint {n}: review {rid.group(0)} is for gate {g}, not {gate}")
    _, fp, berrs = build_brief(root, sid)
    errs += berrs
    if c1.get("Brief fingerprint") != fp:
        errs.append(f"brief is stale: record {c1.get('Brief fingerprint')}, current {fp}")
    e, w = plan_check(root, sid, text, fp)
    errs += e; warns += w
    e, w, _ = plan_vs_diff(root, sid, text)
    errs += e; warns += w
    e, w, _ = ai_review_check(root, sid, text)
    errs += e; warns += w
    spans = R.gen_regions(text)
    if not spans or text[spans[0][0]:spans[0][1]] != ai_region(root, sid, text):
        errs.append("record section 5.5 is out of date; run sr.py ai-review --write and commit")
    for a, fs in ac_test_map(root, sid).items():
        if not fs:
            errs.append(f"{a} does not appear in any test file")
    errs += char_test_errors(root, sid, text)
    if R.project_type(root) == "LEGACY" and coverage_baseline(root) is None and not R.tailored(root, R.NO_BASELINE):
        errs.append(f"legacy project: {CONFIG} has no coverage_baseline (set it from {R.BASELINE_PATH} section 7.1)")
    for dep, t in plan_deps(root, sid):
        if t == "HARD":
            okd, why = dep_status(root, dep, t)
            if not okd:
                errs.append(f"HARD dependency {dep} is {why}; this SR cannot be merged before it")
    if args.pr_body:
        pb = Path(args.pr_body)
        if not pb.is_file():
            errs.append(f"PR description file {pb} not found")
        else:
            ok, msg = template_check(root, pb)
            if not ok:
                errs.append("PR description: " + msg)
            body = pb.read_text(encoding="utf-8")
            if not re.search(rf"^#\s+{re.escape(sid)}:", body, re.M):
                errs.append(f"PR description title must start with '{sid}:'")
            ai, _ = ai_summary_tables(root, sid, text)
            if norm(ai) not in norm(body):
                errs.append("PR description section 6 (AI Code Review) does not match the implementation record; "
                            "regenerate it with sr.py pr-body and paste it again")
            if f"| Plan version | {pc.get('Plan version')} " not in body:
                errs.append("PR description plan version does not match the implementation record")
    if args.coverage_report:
        _, probs, msg = diff_coverage(root, args.coverage_report)
        print(f"  Diff coverage: {msg}")
        errs += probs
    return errs, warns


def cmd_ci(args, root):
    ev = cycle_events(root)
    errs, warns = freeze_errors(root, ev), []
    br = args.branch or current_branch(root)
    devb = cfg(root)["dev_branch"]
    print(f"AIDLC Phase 3 CI - branch {br}")
    if br in (devb, f"origin/{devb}", "HEAD"):
        return report(errs, warns, "OK (dev branch: freeze and gate checks only)")
    sid = branch_sr(br)
    if sid:
        e, w = ci_feature(root, sid, args, ev)
        errs += e; warns += w
    elif phase2_closed(root):
        code = [f for f in changed_files(root) if not f.startswith(("docs/", "tools/aidlc/"))]
        if code:
            errs.append(f"branch '{br}' changes code ({', '.join(code[:5])}{' ...' if len(code) > 5 else ''}); "
                        "code changes need a feature/<SR ID>-<slug> branch")
        for f in changed_files(root):
            if f.startswith(IMPL_DIR + "/"):
                errs.append(f"{f} may only change on its own SR's feature branch")
    return report(errs, warns, "OK")


def cmd_check(args, root):
    ev = cycle_events(root)
    errs, warns = freeze_errors(root, ev), []
    _, _, rerrs = load_rules(root)
    errs += rerrs
    for name in ("PROJECT-CHECKLIST.md", "PROJECT-SECURITY-POLICY.md"):
        f = root / POLICY_DIR / name
        if f.is_file():
            ok, msg = template_check(root, f)
            if not ok:
                errs.append(msg)
    d = root / CYCLES_DIR
    for f in sorted(d.glob("CYCLE-*-*.md")) if d.is_dir() else []:
        m = re.match(r"CYCLE-(\d+)-(PLAN|CLOSE)\.md$", f.name)
        if not m:
            errs.append(f"{CYCLES_DIR}/{f.name}: name must be CYCLE-<nn>-PLAN.md or CYCLE-<nn>-CLOSE.md"); continue
        nn, kind = int(m.group(1)), m.group(2).lower()
        if ev[(nn, kind)]["merged"]:
            continue  # frozen: covered by freeze_errors
        ok, msg = template_check(root, f)
        if not ok:
            errs.append(msg)
        out, e, w = (gen_cycle_plan if kind == "plan" else gen_cycle_close)(root, nn, ev)
        errs += e; warns += w
        if out:
            text = f.read_text(encoding="utf-8")
            spans = R.gen_regions(text)
            if not spans or text[spans[0][0]:spans[0][1]] != out[0]:
                errs.append(f"{CYCLES_DIR}/{f.name}: generated sections are out of date (sr.py cycle {kind} {nn} --write)")
            if kind == "close":
                errs += carry_decision_errors(text, out[1]["carried"], f"{CYCLES_DIR}/{f.name}")
    return report(errs, warns, "Phase 3 documents: OK")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", help="repository root (default: git top level, else current folder)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cycle", help="generate or check a cycle plan or close")
    c.add_argument("kind", choices=["plan", "close"])
    c.add_argument("nn", type=int)
    g = c.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    s = sub.add_parser("status")
    s.add_argument("--cycle", type=int)
    sub.add_parser("next")
    s = sub.add_parser("start")
    s.add_argument("sr", nargs="?")
    sub.add_parser("resume")
    for name in ("plan-check", "pr-ready", "review-rules", "ac-tests"):
        s = sub.add_parser(name)
        s.add_argument("sr")
    s = sub.add_parser("brief")
    s.add_argument("sr")
    s.add_argument("--accept", action="store_true", help="record the new brief fingerprint in the implementation record")
    s = sub.add_parser("ai-review")
    s.add_argument("sr")
    s.add_argument("--write", action="store_true")
    s = sub.add_parser("pr-body")
    s.add_argument("sr")
    s.add_argument("--coverage-report")
    s.add_argument("--out")
    s = sub.add_parser("ci")
    s.add_argument("--branch")
    s.add_argument("--pr-body")
    s.add_argument("--coverage-report")
    s = sub.add_parser("coverage")
    s.add_argument("--report", required=True)
    s.add_argument("--min-line", "--min", type=float, dest="min_line")
    s.add_argument("--min-branch", type=float)
    s.add_argument("--min-function", type=float)
    sub.add_parser("check")
    sub.add_parser("review-id", help="next free review record ID across dev and pushed feature branches")
    args = ap.parse_args()
    if args.root:
        root = Path(args.root).resolve()
    else:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        root = Path(top.stdout.strip()) if top.returncode == 0 else Path.cwd()
    fn = {"cycle": cmd_cycle, "status": cmd_status, "next": cmd_next, "start": cmd_start, "resume": cmd_resume,
          "brief": cmd_brief, "plan-check": cmd_plan_check, "pr-ready": cmd_pr_ready,
          "review-rules": cmd_review_rules, "ai-review": cmd_ai_review, "pr-body": cmd_pr_body, "ci": cmd_ci,
          "coverage": cmd_coverage, "ac-tests": cmd_ac_tests, "check": cmd_check, "review-id": cmd_review_id}[args.cmd]
    return fn(args, root)


if __name__ == "__main__":
    sys.exit(main())
