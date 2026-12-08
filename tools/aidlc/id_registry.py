#!/usr/bin/env python3
"""AIDLC ID registry tool: issue the next free ID and check traceability.

  next   Print the next free ID of a type (never reuses numbers, Dropped included).
         Only the Project Leader issues CRS IDs (and sets each CRS's owner in the
         same registry row); only that owner issues the CRS's UC/IS/QE/SR IDs.
         The issuer is --as "<name>" or git config user.name, matched against the
         Team table of docs/AIDLC-STATE.md.
         python3 id_registry.py next --type CRS
         python3 id_registry.py next --type SR --crs 03
         python3 id_registry.py next --type UC --crs 03      (also IS, QE)

  owners Print approved CRSs with current owner and UC/IS/QE counts, for the
         Project Leader to confirm or reassign owners when Stage 1 is approved.
         python3 id_registry.py owners

  adrs   List architecture decisions (docs/specs/design/adr/*.md) with status,
         supersedes and related SRs. --accepted for binding decisions only.
         python3 id_registry.py next --type ADR      (Tech Leader / Project Leader)

  trace  Generate the traceability matrix from the registry, CRSs, SRs, design
         documents and ADRs. --write creates/updates the file (people own only
         Document Control, Gap Actions and Change History); --check fails if it is
         out of date or a gap has no action.
         python3 id_registry.py trace --write

  progress  Generate the progress tracker from AUDIT.md, AIDLC-STATE.md, the
         registry, change requests and the traceability matrix, with a suggested
         RED/AMBER/GREEN status. --write creates/updates the file.
         python3 id_registry.py progress --write

  capacity  Validate docs/plan/TEAM-CAPACITY.md and generate capacity per cycle
         and per person (Phase 2 Stage 1). --write updates the file.

  plan   Generate the master plan from sizing, capacity, dependencies and
         priorities (Phase 2 Stage 3): --write, --check, --baseline. See planner.py.

  size   Compute planning effort (complexity bands, TL overrides) and required
         skills (derived from design links, TL adjustments) for every approved SR,
         with capacity fit and oversize SRs (Phase 2 Stage 2). --write / --check.

  check  Verify the input coverage record (every client requirement statement
         lands in a CRS or Out of Scope), that the registry and the requirement documents agree, that the
         trace-back rules hold, (stage 3+) that design documents cover every approved SR, UI-UX, API and DB links resolve and ADR files are consistent, and (stage 2+) that each SR is complete enough to
         implement and test: acceptance criteria cover every source, behaviour,
         error and validation; functional SRs have a negative criterion; approved
         SRs have no open questions; vague wording is flagged. --stage 1 checks CRSs; --stage 2 (default) also
         checks SRs and coverage.
         python3 id_registry.py check --stage 2

Paths default to the repository layout (run from the repo root, or pass --root):
  docs/specs/ID-REGISTRY.md, docs/specs/crs/*.md, docs/specs/srs/*.md
Exit code: 0 = PASS, 1 = FAIL, 2 = usage error. Standard library only.
"""
import argparse
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

# ---------------------------------------------------------------- repository layout
# Every path the AIDLC scripts read or write, relative to the repository root.
# Change the layout here only; the skill's documents and templates use the same paths.
STATE_PATH = "docs/AIDLC-STATE.md"
AUDIT_PATH = "docs/AUDIT.md"
REGISTRY_PATH = "docs/specs/ID-REGISTRY.md"
INCOV_PATH = "docs/specs/INPUT-COVERAGE.md"
CRS_DIR = "docs/specs/crs"
SRS_DIR = "docs/specs/srs"
DESIGN_DIR = "docs/specs/design"
ADR_DIR = "docs/specs/design/adr"
CR_DIR = "docs/specs/change-requests"
TRACE_PATH = "docs/plan/TRACEABILITY-MATRIX.md"
PROGRESS_PATH = "docs/plan/PROGRESS-TRACKER.md"
REVIEW_DIR = "docs/review"
TEAM_PATH = "docs/plan/TEAM-CAPACITY.md"
SIZE_PATH = "docs/plan/SIZING.md"
BASELINE_PATH = "docs/specs/design/CODEBASE-BASELINE.md"
CONFIG_PATH = ".aidlc.json"


def template_file(rel):
    """Locate a template next to this script (tools/aidlc layout) or one level up (skill layout)."""
    here = Path(__file__).resolve().parent
    for base in (here / "templates", here.parent / "templates"):
        if (base / rel).is_file():
            return base / rel
    sys.exit(f"ERROR: template {rel} not found next to {here}")

C = r"[A-Z][A-Z0-9]*"
PAT = {
    "CRS": re.compile(rf"^({C})-CRS-(\d{{2}})$"),
    "UC": re.compile(rf"^({C})-CRS-(\d{{2}})-UC(\d{{2}})$"),
    "IS": re.compile(rf"^({C})-CRS-(\d{{2}})-IS(\d{{2}})$"),
    "QE": re.compile(rf"^({C})-CRS-(\d{{2}})-QE(\d{{2}})$"),
    "SR": re.compile(rf"^({C})-SR-(\d{{2}})-(\d{{3}})$"),
}
ADR = re.compile(rf"^({C})-ADR-(\d{{3}})$")
ADR_STATUS = re.compile(rf"^(PROPOSED|ACCEPTED|REJECTED|SUPERSEDED BY ({C}-ADR-\d{{3}}))$")
STEP = re.compile(rf"^({C})-CRS-(\d{{2}})-UC(\d{{2}})-([SAE]\d+)$")
ANY_ID = re.compile(rf"\b{C}-(?:CRS-\d{{2}}(?:-(?:UC\d{{2}}(?:-[SAE]\d+)?|IS\d{{2}}|QE\d{{2}}))?|SR-\d{{2}}-\d{{3}})\b")
STATUS = re.compile(r"^(Draft|In review|Approved|Changed \(" + C + r"-CR-\d{3}\)|Changed \(CR-\d{3}\)|Dropped)$")
RELATED = re.compile(r"^(Split from|Merged into|Replaces|Replaced by) (\S+)$")
COLS = ["ID", "Type", "Title", "Parent", "CRS Owner", "Current version", "Status", "Related IDs",
        "Tracker key", "Issued on", "Notes"]


def cells(line):
    s = line.strip().strip("|")
    return [c.strip() for c in s.split("|")]


def read_registry(path):
    text = path.read_text(encoding="utf-8")
    code = None
    m = re.search(r"^# ID Registry: .*\((" + C + r")\)\s*$", text, re.M)
    if m:
        code = m.group(1)
    rows, header, lines = [], None, text.splitlines()
    for n, line in enumerate(lines, 1):
        if not line.strip().startswith("|"):
            header = None if header and not line.strip() else header
            continue
        c = cells(line)
        if c[:1] == ["ID"]:
            header = c
            continue
        if header and set(c[0]) <= set("-: "):
            continue
        if header == COLS:
            rows.append(dict(zip(COLS, c), _line=n))
    return code, rows, header


def read_team(root):
    """Return {lower-case name: role} from the Team table of docs/AIDLC-STATE.md, or None."""
    f = root / STATE_PATH
    if not f.is_file():
        return None
    team, in_team = {}, False
    for line in f.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("#"):
            in_team = s.lower().endswith("team")
            continue
        if in_team and s.startswith("|"):
            c = cells(s)
            if len(c) >= 2 and c[0] not in ("Name", "") and not set(c[0]) <= set("-: "):
                team[c[0].lower()] = c[1].upper()
    return team


def is_pl(role):
    return "PROJECT LEADER" in role or role.strip() == "PL"


def whoami(args, root):
    if args.as_:
        return args.as_.strip()
    try:
        r = subprocess.run(["git", "-C", str(root), "config", "user.name"], capture_output=True, text=True)
        return r.stdout.strip() or None
    except OSError:
        return None


def id_type(i):
    for t, p in PAT.items():
        if p.match(i):
            return t
    return None


VAGUE = re.compile(r"\b(fast|quickly|slow|user[- ]friendly|intuitive|appropriate(?:ly)?|robust|efficient(?:ly)?|"
                   r"seamless(?:ly)?|easy|easily|reasonable|sufficient|adequate|as needed|etc\.?)(?=\W|$)", re.I)


def section_rows(text, number):
    """Data rows (as cell lists) of every table under '## <number>. ...' (including its ### subsections)."""
    rows, inside, header_seen = [], False, False
    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"^##\s+(\d+)\.", s)
        if m:
            inside = (m.group(1) == str(number))
            header_seen = False
            continue
        if not inside or not s.startswith("|"):
            if inside and not s.startswith("|"):
                header_seen = False
            continue
        c = cells(s)
        if not header_seen:
            header_seen = True
            continue
        if set("".join(c)) <= set("-: "):
            continue
        rows.append(c)
    return rows


def is_na(v):
    return v.strip().upper().startswith("N/A")


def sr_content_checks(text, sid, rel, source_ids, status, errors, warnings):
    """Checks that make an SR safe to implement and test by an LLM (TPL-SR v2)."""
    if "AIDLC-TEMPLATE: TPL-SR v2" not in text.splitlines()[0]:
        warnings.append(f"{rel}: not on TPL-SR v2; content checks skipped")
        return
    sr_type = (field(text, "Type") or "").upper()
    functional = sr_type.startswith("FUNCTIONAL")
    beh = [r for r in section_rows(text, 6) if r and not is_na(r[0])]
    ers = [r for r in section_rows(text, 7) if r and not is_na(r[0])]
    vrs = [r for r in section_rows(text, 9) if r and not is_na(r[0])]
    acs = [r for r in section_rows(text, 10) if r]
    qas = [r for r in section_rows(text, 13) if r and not is_na(r[0])]
    local = {}
    for kind, rows, pat in (("behaviour", beh, r"B\d+"), ("error", ers, r"ER\d+"), ("validation", vrs, r"VR\d+")):
        for r in rows:
            if not re.fullmatch(pat, r[0]):
                errors.append(f"{rel}: {kind} ID '{r[0]}' must look like {pat.replace(chr(92)+'d+', '1')}")
            elif r[0] in local:
                errors.append(f"{rel}: duplicate ID {r[0]}")
            else:
                local[r[0]] = kind
    if functional and not beh:
        errors.append(f"{rel}: functional SR has no behaviour rows (section 6)")
    for r in beh:
        if len(r) >= 3 and not is_na(r[2]):
            for x in [y.strip() for y in r[2].split(";")]:
                if x not in source_ids:
                    errors.append(f"{rel}: behaviour {r[0]} implements {x}, which is not in the Source field")
    covered, ac_ids, negatives = set(), set(), 0
    for r in acs:
        if len(r) < 6:
            errors.append(f"{rel}: acceptance criterion row has {len(r)} columns, expected 6")
            continue
        aid, cov, typ = r[0], r[1], r[2].upper()
        if not re.fullmatch(re.escape(sid) + r"-AC\d{2}", aid):
            errors.append(f"{rel}: acceptance criterion ID '{aid}' must be {sid}-AC##")
        if aid in ac_ids:
            errors.append(f"{rel}: duplicate acceptance criterion {aid}")
        ac_ids.add(aid)
        if typ not in ("POSITIVE", "NEGATIVE", "BOUNDARY"):
            errors.append(f"{rel}: {aid} Type '{r[2]}' must be POSITIVE, NEGATIVE or BOUNDARY")
        negatives += typ == "NEGATIVE"
        for x in [y.strip() for y in cov.split(";") if y.strip()]:
            if x in local or x in source_ids:
                covered.add(x)
            else:
                errors.append(f"{rel}: {aid} covers '{x}', which is not a B/ER/VR ID of this SR or a Source ID")
    if not acs:
        errors.append(f"{rel}: no acceptance criteria")
    for x in list(local) + sorted(source_ids):
        if x not in covered:
            errors.append(f"{rel}: {x} is not covered by any acceptance criterion")
    if functional and negatives == 0:
        errors.append(f"{rel}: functional SR needs at least one NEGATIVE acceptance criterion")
    for r in qas:
        if len(r) >= 5:
            st = r[4].upper()
            if st in ("OPEN", "UNCONFIRMED") and status == "Approved":
                errors.append(f"{rel}: approved SR has {r[1].lower()} {r[0]} still {st}")
            elif st in ("OPEN", "UNCONFIRMED"):
                warnings.append(f"{rel}: {r[0]} is {st}; must be resolved before approval")
    body = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    for n, line in enumerate(body.splitlines(), 1):
        m = VAGUE.search(line)
        no_ids = re.sub(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*\d[A-Z0-9-]*\b", "", line)  # IDs are not numbers
        if m and not re.search(r"\d", no_ids):
            warnings.append(f"{rel}: vague wording '{m.group(0)}' without a number: {line.strip()[:90]}")


# ---------------------------------------------------------------- gate verification
_GATES = None


def load_gates():
    global _GATES
    if _GATES is None:
        import json
        f = Path(__file__).resolve().parent / "gates.json"
        if not f.is_file():
            sys.exit(f"ERROR: {f} not found; it must sit next to this script")
        _GATES = json.loads(f.read_text(encoding="utf-8"))
    return _GATES


def audit_log(root):
    f = root / AUDIT_PATH
    return [r for r in (rows_by_title(f.read_text(encoding="utf-8"), "Log") or []) if len(r) >= 7] if f.is_file() else []


def phase_stage(label):
    m = re.match(r"\s*(\d+)", label or "")
    n = stage_no(label)
    return (m.group(1), n) if m and n else None


def find_review(root, rid):
    d = root / REVIEW_DIR
    hits = list(d.rglob(f"{rid}.md")) if d.is_dir() else []
    return hits[0] if hits else None


def strip_role(name):
    return re.sub(r"\s*\(.*\)\s*$", "", name or "").strip()


def verify_review(root, rid, team):
    """Return (gate id or None, [errors]) for one review record."""
    f = find_review(root, rid)
    if f is None:
        return None, [f"review record {rid} not found under {REVIEW_DIR}/"]
    rel = f.relative_to(root)
    t = f.read_text(encoding="utf-8")
    G = load_gates()
    gate = (field(t, "Gate") or "").strip()
    if gate not in G["gates"]:
        return None, [f"{rel}: Gate '{gate}' is not defined in gates.json"]
    rule = G["gates"][gate]
    errs = []
    prep = strip_role(field(t, "Prepared by"))
    reviewers = [r for r in (rows_by_title(t, "Reviewers") or []) if len(r) >= 3 and not is_na(r[0])]
    accepted_by_other = any(strip_role(r[0]).lower() != prep.lower() and r[2].upper() == "ACCEPTED" for r in reviewers)
    apps = [r for r in (rows_by_title(t, "Approvals") or []) if len(r) >= 5 and not is_na(r[1])]
    last_date, last_order = None, 0
    for code in rule["approvers"]:
        role = G["roles"][code]
        row = next((r for r in apps if r[2].upper() == role and r[3].upper().startswith("APPROVED")), None)
        if row is None:
            errs.append(f"{rel}: gate {gate} needs approval by {role}; none recorded as APPROVED")
            continue
        name = strip_role(row[1])
        if team is not None and team.get(name.lower()) != role:
            errs.append(f"{rel}: {name} approved as {role} but the Team table gives {team.get(name.lower(), 'no role')}")
        if name.lower() == prep.lower() and not (rule.get("self_approval_if_reviewed") and accepted_by_other):
            errs.append(f"{rel}: {name} approved their own draft" +
                        (" without another reviewer's ACCEPTED review" if rule.get("self_approval_if_reviewed") else ""))
        d = parse_date(row[4])
        try:
            order = int(row[0])
        except ValueError:
            order = 0
        if (last_date and d and d < last_date) or order <= last_order:
            errs.append(f"{rel}: approvals for gate {gate} are out of the required order ({' -> '.join(rule['approvers'])})")
        last_date, last_order = d or last_date, order
    if any(r[3].upper() == "REJECTED" for r in apps):
        errs.append(f"{rel}: contains a REJECTED decision; a new round must be approved")
    return gate, errs


def run_git(root, *args):
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def verify_merge(root, ref):
    """Return (errors, warnings) for a 'Merged to dev' reference."""
    m = re.search(r"\b([0-9a-f]{7,40})\b", ref or "")
    if not m:
        return [f"'Merged to dev' reference '{ref}' must include the merge commit SHA, e.g. PR #12 (a1b2c3d)"], []
    sha = m.group(1)
    if run_git(root, "rev-parse", "--is-inside-work-tree")[0] != 0:
        return [], [f"not a Git repository; merge commit {sha} not verified"]
    # A developer's local dev branch is often behind; the commit counts if it is on origin/dev or dev.
    devs = [b for b in ("origin/dev", "dev") if run_git(root, "rev-parse", "--verify", "--quiet", b)[0] == 0]
    if not devs:
        return [], [f"no dev or origin/dev branch available; merge commit {sha} not verified"]
    if run_git(root, "cat-file", "-e", f"{sha}^{{commit}}")[0] != 0:
        return [f"merge commit {sha} does not exist in this repository (fetch origin dev first)"], []
    if not any(run_git(root, "merge-base", "--is-ancestor", sha, d)[0] == 0 for d in devs):
        return [f"commit {sha} is not on {' or '.join(devs)}"], []
    rc, out = run_git(root, "diff", "--name-only", f"{sha}^", sha)
    if rc != 0:
        rc, out = run_git(root, "show", "--name-only", "--format=", sha)
    if not any(l.startswith("docs/") for l in out.splitlines()):
        return [f"commit {sha} did not change anything under docs/, so it is not a baseline merge"], []
    return [], []


def verified_exits(root):
    """Return ({(phase, stage)}, errors, warnings) for stages whose exit is fully verified:
    a 'Merged to dev' event with a real merge on dev, and every required gate approved per gates.json."""
    G, team = load_gates(), read_team(root)
    log = audit_log(root)
    errors, warnings, ok = [], [], set()
    approved = defaultdict(dict)  # (phase, stage) -> gate -> review id
    for r in log:
        ps = phase_stage(r[2])
        if not ps or not r[3].lower().startswith("approved"):
            continue
        rid = (re.search(r"\b[A-Z][A-Z0-9]*-RV-\d{3}\b", r[6]) or [None])[0]
        if not rid:
            errors.append(f"{AUDIT_PATH} entry {r[0]}: 'Approved' must cite the review record ID in Reference")
            continue
        gate, errs = verify_review(root, rid, team)
        errors.extend(f"{AUDIT_PATH} entry {r[0]}: {e}" for e in errs)
        if gate and not errs:
            gp = gate.split("-")[0]
            if gp != f"{ps[0]}.{ps[1]}":
                errors.append(f"{AUDIT_PATH} entry {r[0]}: review {rid} is for gate {gate}, not {ps[0]} / Stage {ps[1]}")
            else:
                approved[ps][gate] = rid
    for r in log:
        ps = phase_stage(r[2])
        if not ps or not r[3].lower().startswith("merged to dev"):
            continue
        errs, warns = verify_merge(root, r[6])
        errors.extend(f"{AUDIT_PATH} entry {r[0]}: {e}" for e in errs)
        warnings.extend(f"{AUDIT_PATH} entry {r[0]}: {w}" for w in warns)
        need = G["stage_exit"].get(f"{ps[0]}.{ps[1]}", [])
        missing = [g for g in need if g not in approved[ps]]
        if missing:
            errors.append(f"{AUDIT_PATH} entry {r[0]}: {ps[0]} / Stage {ps[1]} merged without verified approval for gate(s) {', '.join(missing)}")
        if not errs and not missing:
            ok.add(ps)
    return ok, errors, warnings


def project_type(root):
    """'SCRATCH', 'LEGACY', another value as written, or None, from AIDLC-STATE.md section 1."""
    f = root / STATE_PATH
    if not f.is_file():
        return None
    for r in rows_by_title(f.read_text(encoding="utf-8"), "Current Position") or []:
        if len(r) >= 2 and r[0].strip().lower() == "project type":
            return r[1].strip().upper() or None
    return None


def tailored(root, phrase):
    """True if a Tailoring row in AIDLC-STATE.md contains the phrase (case-insensitive)."""
    f = root / STATE_PATH
    if not f.is_file():
        return False
    return any(phrase.lower() in " ".join(r).lower() for r in rows_by_title(f.read_text(encoding="utf-8"), "Tailoring") or [])


NO_BASELINE = "codebase baseline not required"


def phase0_errors(root, ok=None):
    """Errors while Phase 0 is not closed: Stage 1 (gate 0.1) always, Stage 2 (gate 0.2) for legacy projects."""
    ok = verified_exits(root)[0] if ok is None else ok
    errs = []
    if ("0", "1") not in ok:
        errs.append("Phase 0 is not closed (no verified 'Merged to dev' for 0 / Stage 1)")
    pt = project_type(root)
    if pt not in ("SCRATCH", "LEGACY"):
        errs.append(f"Project type in {STATE_PATH} must be SCRATCH or LEGACY (found '{pt or 'nothing'}')")
    elif pt == "LEGACY" and ("0", "2") not in ok and not tailored(root, NO_BASELINE):
        errs.append("Phase 0 is not closed: a legacy project also needs a verified 'Merged to dev' for "
                    "0 / Stage 2 (codebase baseline, gate 0.2)")
    return errs


# ---------------------------------------------------------------- stage baselines
def baseline_status(root):
    """Return ({stage_no: merged_date}, owners_confirmed_date) for Phase 1 from AUDIT.md."""
    f = root / AUDIT_PATH
    merged, owners = {}, None
    if not f.is_file():
        return merged, owners
    ok, _, _ = verified_exits(root)
    for r in rows_by_title(f.read_text(encoding="utf-8"), "Log") or []:
        if len(r) < 4:
            continue
        d, stage, ev = parse_date(r[1]), r[2], r[3].lower()
        if not d or not stage.strip().startswith("1"):
            continue
        n = stage_no(stage)
        if ev.startswith("merged to dev") and n and ("1", n) in ok:
            merged[n] = d
        if ev.startswith("owners confirmed"):
            owners = d
    return merged, owners


def baseline_gate(root, target_stage):
    """Errors if work for target_stage (2, 3, 4) may not start yet."""
    merged, owners = baseline_status(root)
    errs = [f"{e}; Phase 1 cannot start" for e in phase0_errors(root)]
    for k in range(1, target_stage):
        if str(k) not in merged:
            errs.append(f"Stage {k} baseline is not merged to dev (no verified 'Merged to dev' event for 1 / Stage {k} in AUDIT.md); "
                        f"Stage {target_stage} work cannot start")
    if target_stage >= 2 and "1" in merged and (owners is None or owners > merged["1"]):
        errs.append("CRS owners must be confirmed before the Stage 1 baseline is merged, and go to dev in that pull "
                    "request (no 'Owners confirmed' event on or before the 'Merged to dev' date); Stage 2 work cannot start")
    return errs


def cmd_next(args, root, reg_path):
    code, rows, _ = read_registry(reg_path)
    me = whoami(args, root)
    if not me:
        sys.exit("ERROR: cannot tell who is issuing the ID; pass --as \"<your name>\" or set git config user.name")
    team = read_team(root)
    if team is None:
        sys.exit("ERROR: docs/AIDLC-STATE.md not found; it is needed to check who may issue IDs")
    if me.lower() not in team:
        sys.exit(f"ERROR: '{me}' is not in the Team table of docs/AIDLC-STATE.md")
    i_am_pl = is_pl(team[me.lower()])
    gate = {"SR": 2, "ADR": 3, "CRS": 1}.get(args.type)
    if gate:
        errs = baseline_gate(root, gate)
        if errs:
            sys.exit("ERROR: " + "\nERROR: ".join(errs))
    if args.type == "ADR":
        role = team[me.lower()]
        if not (i_am_pl or "TECH LEADER" in role or role.strip() == "TL"):
            sys.exit(f"ERROR: only the Tech Leader or Project Leader issues ADR IDs ('{me}' is {role.title()})")
        if not code:
            sys.exit("ERROR: project code not found in registry title; pass --code")
        adr_dir = root / ADR_DIR
        nums = [int(m.group(2)) for f in (adr_dir.glob("*.md") if adr_dir.is_dir() else [])
                for m in [ADR.match(f.stem)] if m and m.group(1) == code]
        n = max(nums, default=0) + 1
        if n > 999:
            sys.exit("ERROR: ADR numbers exhausted")
        print(f"{code}-ADR-{n:03d}")
        print("Claim it now: create docs/specs/design/adr/<ID>.md from TPL-ADR and publish it to dev.", file=sys.stderr)
        return 0
    code = args.code or code
    if not code:
        sys.exit("ERROR: project code not found in registry title; pass --code")
    t = args.type
    if t != "CRS" and not args.epic:
        sys.exit(f"ERROR: --crs ## is required for type {t}")
    ep = f"{int(args.epic):02d}" if args.epic else None
    if t == "CRS" and not i_am_pl:
        sys.exit(f"ERROR: only the Project Leader issues CRS IDs ('{me}' is {team[me.lower()].title()})")
    if t != "CRS":
        epic_row = next((r for r in rows if r["ID"] == f"{code}-CRS-{ep}"), None)
        if epic_row is None:
            sys.exit(f"ERROR: CRS {code}-CRS-{ep} is not in the registry")
        owner = epic_row.get("CRS Owner", "")
        if owner.startswith("N/A") or not owner:
            sys.exit(f"ERROR: {code}-CRS-{ep} has no owner; the Project Leader must set its CRS Owner in the registry first")
        if owner.lower() != me.lower():
            sys.exit(f"ERROR: {code}-CRS-{ep} is owned by '{owner}'; only the owner issues IDs under it (ask the Project Leader to reassign)")
    nums = []
    for r in rows:
        m = PAT[t].match(r["ID"])
        if not m or m.group(1) != code:
            continue
        if t == "CRS":
            nums.append(int(m.group(2)))
        elif m.group(2) == ep:
            nums.append(int(m.group(3)))
    n = max(nums, default=0) + 1
    out = {"CRS": f"{code}-CRS-{n:02d}", "SR": f"{code}-SR-{ep}-{n:03d}",
           "UC": f"{code}-CRS-{ep}-UC{n:02d}", "IS": f"{code}-CRS-{ep}-IS{n:02d}",
           "QE": f"{code}-CRS-{ep}-QE{n:02d}"}[t]
    limit = 999 if t == "SR" else 99
    if n > limit:
        sys.exit(f"ERROR: {t} numbers exhausted for this scope")
    print(out)
    print(f"Claim it now: add the registry row as Draft and publish it to dev before drafting the document.", file=sys.stderr)
    return 0


def parse_epic(path):
    """Return ids declared in a CRS file: UC (with step/flow ids), IS, QE."""
    text = path.read_text(encoding="utf-8")
    ucs, steps, iss, qes = set(), set(), set(), set()
    cur_uc = None
    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"^####\s+(\S+):", s)
        if m:
            cur_uc = m.group(1) if PAT["UC"].match(m.group(1)) else None
            if cur_uc:
                ucs.add(cur_uc)
            continue
        if re.match(r"^#{1,3}\s", s):
            cur_uc = None
        if not s.startswith("|"):
            continue
        first = cells(s)[0]
        if cur_uc and re.fullmatch(r"[SAE]\d+", first):
            steps.add(f"{cur_uc}-{first}")
        if PAT["IS"].match(first):
            iss.add(first)
        if PAT["QE"].match(first):
            qes.add(first)
    return ucs, steps, iss, qes


def field(text, name):
    m = re.search(r"^\|\s*" + re.escape(name) + r"\s*\|\s*(.*?)\s*\|\s*$", text, re.M)
    return m.group(1) if m else None


def cmd_owners(args, root, reg_path):
    """Print the CRS-to-owner table used by the Stage 1 approval trigger."""
    code, rows, _ = read_registry(reg_path)
    counts = defaultdict(lambda: defaultdict(int))
    for r in rows:
        t = id_type(r["ID"])
        if t in ("UC", "IS", "QE") and r["Status"] != "Dropped":
            counts[r["Parent"]][t] += 1
    print("| CRS ID | Title | Current CRS owner | UC | IS | QE | Proposed CRS owner for Stage 2 |")
    print("|---------|-------|--------------------|----|----|----|---------------------------------|")
    n = 0
    for r in rows:
        if id_type(r["ID"]) != "CRS" or r["Status"] == "Dropped":
            continue
        if args.approved_only and r["Status"] != "Approved":
            continue
        c = counts[r["ID"]]
        print(f"| {r['ID']} | {r['Title']} | {r['CRS Owner']} | {c['UC']} | {c['IS']} | {c['QE']} | (Project Leader to confirm) |")
        n += 1
    if n == 0:
        print("No matching CRSs.", file=sys.stderr)
    return 0


def read_adrs(root):
    """Return {ADR ID: {field: value, '_path': Path}} from docs/specs/design/adr/*.md."""
    out = {}
    d = root / ADR_DIR
    for f in sorted(d.glob("*.md")) if d.is_dir() else []:
        text = f.read_text(encoding="utf-8")
        rec = {k: (field(text, k) or "") for k in ("ADR ID", "Title", "Status", "Supersedes", "Related SRs",
                                                  "Affected components", "Affected integrations")}
        rec["_path"] = f
        out[f.stem] = rec
    return out


def cmd_adrs(args, root, reg_path):
    adrs = read_adrs(root)
    print("| ADR ID | Title | Status | Supersedes | Related SRs |")
    print("|--------|-------|--------|------------|-------------|")
    for i, a in adrs.items():
        if args.accepted_only and a["Status"].upper() != "ACCEPTED":
            continue
        print(f"| {i} | {a['Title']} | {a['Status']} | {a['Supersedes']} | {a['Related SRs']} |")
    if not adrs:
        print("No ADR files found.", file=sys.stderr)
    return 0


def check_adrs(root, reg, code, errors, warnings):
    adrs = read_adrs(root)
    for i, a in adrs.items():
        rel = a["_path"].relative_to(root)
        m = ADR.match(i)
        if not m:
            errors.append(f"{rel}: file name must be <CODE>-ADR-### ")
            continue
        if code and m.group(1) != code:
            errors.append(f"{rel}: does not use project code {code}")
        if a["ADR ID"] != i:
            errors.append(f"{rel}: ADR ID field '{a['ADR ID']}' differs from file name")
        st = a["Status"].upper()
        sm = ADR_STATUS.match(st)
        if not sm:
            errors.append(f"{rel}: invalid Status '{a['Status']}' (PROPOSED / ACCEPTED / REJECTED / SUPERSEDED BY <ADR ID>)")
        elif sm.group(2):
            newer = sm.group(2)
            if newer not in adrs:
                errors.append(f"{rel}: superseded by {newer}, which does not exist")
            elif adrs[newer]["Supersedes"] != i:
                errors.append(f"{rel}: superseded by {newer}, but {newer} does not name {i} under Supersedes")
        sup = a["Supersedes"]
        if sup and not is_na(sup):
            if sup not in adrs:
                errors.append(f"{rel}: supersedes {sup}, which does not exist")
            elif adrs[sup]["Status"].upper() != f"SUPERSEDED BY {i}" and st == "ACCEPTED":
                errors.append(f"{rel}: is ACCEPTED and supersedes {sup}, but {sup} Status is not 'SUPERSEDED BY {i}'")
        for x in ANY_ID.findall(a["Related SRs"]):
            if x not in reg or id_type(x) != "SR":
                errors.append(f"{rel}: Related SRs cites {x}, which is not a registered SR")
            elif reg[x]["Status"] == "Dropped" and st == "ACCEPTED":
                warnings.append(f"{rel}: related SR {x} is Dropped")
    return adrs


def rows_by_title(text, title):
    """Data rows of every table under the '## <n>. <title>' section."""
    m = re.search(r"^##\s+(\d+)\.\s+" + re.escape(title) + r"\s*$", text, re.M)
    return section_rows(text, m.group(1)) if m else None


DESIGN_DOCS = ["ARCHITECTURE.md", "UI-UX.md", "API.md", "DB.md"]
# (document, inventory section, status column): Origin for components and integrations, design status elsewhere.
STATUS_COLS = [("ARCHITECTURE.md", "Components", 4), ("ARCHITECTURE.md", "External Integrations", 5),
               ("UI-UX.md", "Screen Inventory", 4), ("API.md", "Endpoint Inventory", 5), ("API.md", "Events", 7),
               ("DB.md", "Entity Inventory", 6)]
CHANGE_OWNER = re.compile(r"^Change - Phase 3 \((\S+-SR-\d{2}-\d{3})\)$", re.I)


def is_existing(status):
    """True for items that exist in the code before AIDLC: 'Existing (as-is)' or Origin 'EXISTING'."""
    return (status or "").strip().lower().startswith("existing")


def is_change(status):
    """True for existing items a CHANGE SR will change: 'Change - Phase 3 (<SR ID>)'."""
    return (status or "").strip().lower().startswith("change - phase 3")


def design_status(root):
    """{design ID: status cell} from the design inventories (see STATUS_COLS)."""
    out = {}
    for name, title, col in STATUS_COLS:
        f = root / DESIGN_DIR / name
        if not f.is_file():
            continue
        for r in rows_by_title(f.read_text(encoding="utf-8"), title) or []:
            if r and not is_na(r[0]):
                for x in design_ids(r[0]):
                    out[x] = r[col] if len(r) > col else ""
    return out


def coverage_links(root):
    """{SR ID: {design IDs}} from the SR Coverage sections of the design documents."""
    links = defaultdict(set)
    for name in DESIGN_DOCS:
        f = root / DESIGN_DIR / name
        if f.is_file():
            for r in rows_by_title(f.read_text(encoding="utf-8"), "SR Coverage") or []:
                if r and not is_na(r[0]):
                    for cell in r[1:]:
                        links[r[0]].update(design_ids(cell))
    return links


def sr_change_type(text):
    """'NEW', 'CHANGE', another value, or None (SR files before TPL-SR v2.4)."""
    v = field(text, "Change type")
    return v.strip().upper() if v is not None else None


def check_change_type(text, rel, ptype, errors):
    """TPL-SR v2.4: Change type and Current behaviour must agree with each other and with the project type."""
    ct = sr_change_type(text)
    if ct is None:
        return
    cur = field(text, "Current behaviour") or ""
    if ct not in ("NEW", "CHANGE"):
        errors.append(f"{rel}: Change type '{ct}' must be NEW or CHANGE")
    elif ct == "CHANGE":
        if ptype != "LEGACY":
            errors.append(f"{rel}: Change type CHANGE is only for legacy projects (Project type is {ptype or 'not set'})")
        if is_na(cur) or not cur.strip():
            errors.append(f"{rel}: a CHANGE SR must describe the current behaviour it changes (section 3)")
        elif not re.search(r"\bMOD-\d{2}\b", cur) and not design_ids(cur):
            errors.append(f"{rel}: Current behaviour must cite the module (MOD-## from {BASELINE_PATH}) "
                          "or the design items it changes")
    elif not is_na(cur):
        errors.append(f"{rel}: a NEW SR has no current behaviour; write 'N/A - new behaviour' (or set Change type CHANGE)")


def sr_local_ids(root, sid):
    """B# and ER# IDs declared in an SR file (sections 6 and 7)."""
    f = root / SRS_DIR / f"{sid}.md"
    if not f.is_file():
        return None
    t = f.read_text(encoding="utf-8")
    return {r[0] for n in (6, 7) for r in section_rows(t, n) if r and re.fullmatch(r"(B|ER)\d+", r[0])}


def core_approved(root):
    f = root / AUDIT_PATH
    if not f.is_file():
        return False
    for r in rows_by_title(f.read_text(encoding="utf-8"), "Log") or []:
        if len(r) >= 5 and r[3].lower().startswith("approved") and r[4].lower().startswith("architecture core"):
            return True
    return False


def check_as_is(root, reg, approved, errors):
    """Legacy as-is design: Origin values, 'Existing (as-is)' and 'Change - Phase 3 (<SR ID>)' statuses, CHANGE SR links."""
    ptype = project_type(root)
    st = design_status(root)
    links = coverage_links(root)
    arch = root / DESIGN_DIR / "ARCHITECTURE.md"
    if arch.is_file():
        at = arch.read_text(encoding="utf-8")
        for title, col in (("Components", 4), ("External Integrations", 5)):
            for r in rows_by_title(at, title) or []:
                if r and not is_na(r[0]) and len(r) > col and r[col].strip().upper() not in ("NEW", "EXISTING", "N/A"):
                    errors.append(f"{DESIGN_DIR}/ARCHITECTURE.md: {r[0]} Origin '{r[col]}' must be NEW or EXISTING")
    old = sorted((i for i, s in st.items() if is_existing(s) or is_change(s)), key=natkey)
    if old and ptype != "LEGACY":
        errors.append(f"design items {', '.join(old[:5])}{' ...' if len(old) > 5 else ''} are marked existing, "
                      f"but Project type is {ptype or 'not set'}; existing items are for legacy projects only")
    for i, s in sorted(st.items(), key=lambda kv: natkey(kv[0])):
        if not is_change(s):
            continue
        m = CHANGE_OWNER.match(s.strip())
        if not m:
            errors.append(f"{i}: status '{s}' must name the SR that changes it: 'Change - Phase 3 (<SR ID>)'")
        elif m.group(1) not in reg or id_type(m.group(1)) != "SR":
            errors.append(f"{i}: is to be changed by {m.group(1)}, which is not a registered SR")
        elif i not in links.get(m.group(1), set()):
            errors.append(f"{i}: is to be changed by {m.group(1)}, but that SR's SR Coverage row does not link it")
    srs_dir = root / SRS_DIR
    for sid in sorted(approved, key=natkey):
        f = srs_dir / f"{sid}.md"
        if not f.is_file() or sr_change_type(f.read_text(encoding="utf-8")) != "CHANGE":
            continue
        if not any(x in old for x in links.get(sid, set())):
            errors.append(f"{sid} is a CHANGE SR but links no existing design item (Origin EXISTING, "
                          "'Existing (as-is)' or 'Change - Phase 3 (<SR ID>)') in any SR Coverage section")


def check_design(root, reg, errors, warnings):
    ddir = root / DESIGN_DIR
    started = [n for n in ("DB.md", "UI-UX.md", "API.md") if (ddir / n).is_file()]
    if started and not core_approved(root):
        errors.append(f"{', '.join(started)} drafted before the architecture core was approved "
                      f"(no 'Approved' event for 'Architecture core' in AUDIT.md); Stage 3 step 4 is a formal checkpoint")
    approved = {i for i, r in reg.items() if id_type(i) == "SR" and r["Status"] == "Approved"}
    live_sr = {i for i, r in reg.items() if id_type(i) == "SR" and r["Status"] != "Dropped"}
    check_as_is(root, reg, approved, errors)
    for name in DESIGN_DOCS:
        f = ddir / name
        if not f.is_file():
            continue
        rel = f.relative_to(root)
        text = f.read_text(encoding="utf-8")
        cov = rows_by_title(text, "SR Coverage")
        if cov is None:
            errors.append(f"{rel}: no 'SR Coverage' section")
            continue
        listed = set()
        for r in cov:
            sid = r[0]
            if is_na(sid) or sid.startswith("{{"):
                continue
            if sid not in reg or id_type(sid) != "SR":
                errors.append(f"{rel}: SR Coverage lists {sid}, which is not a registered SR")
            elif sid not in live_sr:
                warnings.append(f"{rel}: SR Coverage lists dropped SR {sid}")
            if sid in listed:
                errors.append(f"{rel}: SR Coverage lists {sid} more than once")
            listed.add(sid)
        for sid in sorted(approved - listed):
            errors.append(f"{rel}: approved SR {sid} is missing from SR Coverage (use N/A - reason if it does not apply)")
    # DB specifics
    f = ddir / "DB.md"
    if f.is_file():
        rel = f.relative_to(root)
        text = f.read_text(encoding="utf-8")
        conv = {r[0]: r[1] for r in (rows_by_title(text, "Database Overview") or []) if len(r) >= 2}
        arch = ddir / "ARCHITECTURE.md"
        cmps = None
        if arch.is_file():
            cmps = {r[0] for r in (rows_by_title(arch.read_text(encoding="utf-8"), "Components") or []) if r}
        ents = {}
        for r in rows_by_title(text, "Entity Inventory") or []:
            if not r or is_na(r[0]):
                continue
            if not re.fullmatch(r"[A-Z][A-Z0-9]*-ENT-\d{2}", r[0]):
                errors.append(f"{rel}: '{r[0]}' is not a valid entity ID (<CODE>-ENT-##)")
                continue
            if r[0] in ents:
                errors.append(f"{rel}: duplicate entity ID {r[0]}")
            ents[r[0]] = r
            if len(r) < 7:
                errors.append(f"{rel}: inventory row {r[0]} has {len(r)} columns, expected 7")
                continue
            if cmps is not None and r[3] not in cmps:
                errors.append(f"{rel}: {r[0]} owning component {r[3]} is not in ARCHITECTURE.md Components")
        classified = set()
        for r in rows_by_title(text, "Data Classification and Retention") or []:
            if not r or len(r) < 3 or is_na(r[0]):
                continue
            if r[0] not in ents:
                errors.append(f"{rel}: classification row cites {r[0]}, which is not in the Entity Inventory")
            if r[2].upper() not in ("PUBLIC", "INTERNAL", "CONFIDENTIAL", "PERSONAL"):
                errors.append(f"{rel}: classification '{r[2]}' for {r[0]} must be PUBLIC, INTERNAL, CONFIDENTIAL or PERSONAL")
            classified.add(r[0])
        for e in sorted(set(ents) - classified):
            errors.append(f"{rel}: {e} has no data classification row")
        done = {e: r[1] for e, r in ents.items()
                if len(r) >= 7 and r[6].lower().startswith(("done", "required at stage 3", "existing", "change - phase 3"))}
        spath, sfmt = conv.get("Schema file", ""), conv.get("Schema format", "").upper()
        if done:
            if not spath or is_na(spath) or not (root / spath).is_file():
                errors.append(f"{rel}: entities {', '.join(sorted(done))} are physically designed but the schema file '{spath}' is missing")
            else:
                stext = (root / spath).read_text(encoding="utf-8")
                if "SQL" in sfmt:
                    tables = {t.lower() for t in re.findall(r'create\s+table\s+(?:if\s+not\s+exists\s+)?(?:[\w"`\[\]]+\.)?["`\[]?(\w+)', stext, re.I)}
                elif "DBML" in sfmt:
                    tables = {t.lower() for t in re.findall(r'^\s*Table\s+(?:\w+\.)?"?(\w+)"?', stext, re.M)}
                else:
                    tables = None
                    warnings.append(f"{rel}: schema format '{sfmt or '?'}' - tables not checked automatically; reviewer must confirm")
                if tables is not None:
                    for e, tname in sorted(done.items()):
                        if tname.lower() not in tables:
                            errors.append(f"{spath}: {e} is physically designed but table '{tname}' is not defined in the schema file")

    # API specifics
    f = ddir / "API.md"
    if f.is_file():
        rel = f.relative_to(root)
        text = f.read_text(encoding="utf-8")
        conv = {r[0]: r[1] for r in (rows_by_title(text, "API Conventions") or []) if len(r) >= 2}
        inv = {}
        for r in rows_by_title(text, "Endpoint Inventory") or []:
            if not r or is_na(r[0]):
                continue
            if not re.fullmatch(r"[A-Z][A-Z0-9]*-API-\d{3}", r[0]):
                errors.append(f"{rel}: '{r[0]}' is not a valid API ID (<CODE>-API-###)")
                continue
            if r[0] in inv:
                errors.append(f"{rel}: duplicate API ID {r[0]}")
            inv[r[0]] = r
        for aid, r in inv.items():
            if len(r) < 6:
                errors.append(f"{rel}: inventory row {aid} has {len(r)} columns, expected 6")
                continue
            consumer, cstat = r[4].upper(), r[5]
            if consumer not in ("INTERNAL", "CROSS-TEAM", "EXTERNAL"):
                errors.append(f"{rel}: {aid} Consumer '{r[4]}' must be INTERNAL, CROSS-TEAM or EXTERNAL")
            if consumer in ("CROSS-TEAM", "EXTERNAL") and not cstat.lower().startswith(("full", "done", "existing")):
                errors.append(f"{rel}: {aid} is {consumer}; its contract must be Full at Stage 3 (found '{cstat}')")
        notes = set(re.findall(r"^###\s+(\S+-API-\d{3}):", text, re.M))
        for aid in sorted(set(inv) - notes):
            errors.append(f"{rel}: {aid} has no Endpoint Notes block")
        for aid in sorted(notes - set(inv)):
            errors.append(f"{rel}: Endpoint Notes block {aid} is not in the inventory")
        evts = [r[0] for r in (rows_by_title(text, "Events") or []) if r and not is_na(r[0])]
        for e in sorted({x for x in evts if evts.count(x) > 1}):
            errors.append(f"{rel}: duplicate event ID {e}")
        for e in evts:
            if not re.fullmatch(r"[A-Z][A-Z0-9]*-EVT-\d{3}", e):
                errors.append(f"{rel}: '{e}' is not a valid event ID (<CODE>-EVT-###)")
        for r in rows_by_title(text, "SR-Specific Error Codes") or []:
            if not r or len(r) < 4 or r[0].lower().startswith("pending") or is_na(r[0]):
                continue
            for a in [x.strip() for x in r[2].split(";") if x.strip()]:
                if a not in inv:
                    errors.append(f"{rel}: error code {r[0]} cites {a}, which is not in the inventory")
            m = re.match(r"^(\S+-SR-\d{2}-\d{3})-(ER\d+)$", r[3])
            if not m:
                errors.append(f"{rel}: error code {r[0]} Source '{r[3]}' must be <SR ID>-ER#")
                continue
            ids = sr_local_ids(root, m.group(1))
            if ids is None:
                errors.append(f"{rel}: error code {r[0]} cites {m.group(1)}, which has no SR file")
            elif m.group(2) not in ids:
                errors.append(f"{rel}: error code {r[0]} cites {r[3]}, which is not defined in that SR")
        cpath = conv.get("Contract file", "")
        cfmt = conv.get("Contract format", "").upper()
        if not cpath or is_na(cpath):
            errors.append(f"{rel}: API Conventions has no Contract file")
        elif not (root / cpath).is_file():
            errors.append(f"{rel}: contract file not found at {cpath}")
        elif "OPENAPI" in cfmt:
            ctext = (root / cpath).read_text(encoding="utf-8")
            ops = set(re.findall(r"""["']?operationId["']?\s*:\s*["']?([A-Za-z0-9_-]+)""", ctext))
            for aid in sorted(set(inv) - ops):
                errors.append(f"{cpath}: no operation with operationId {aid}")
            for op in sorted(ops - set(inv)):
                errors.append(f"{cpath}: operationId {op} is not in the API.md inventory")
        else:
            warnings.append(f"{rel}: contract format '{cfmt or '?'}' - operation IDs not checked automatically; reviewer must confirm")
    # UI/UX specifics
    f = ddir / "UI-UX.md"
    if f.is_file():
        rel = f.relative_to(root)
        text = f.read_text(encoding="utf-8")
        screens = {r[0]: r for r in (rows_by_title(text, "Screen Inventory") or []) if r and re.search(r"-SCR-\d{2}$", r[0])}
        for sid, r in screens.items():
            wf = r[3] if len(r) > 3 else ""
            status = r[4] if len(r) > 4 else ""
            designed = status.lower().startswith(("done", "required at stage 3"))
            if wf.lower().startswith("pending"):
                if designed:
                    errors.append(f"{rel}: {sid} detailed design is '{status}' but its wireframe is still pending")
            elif not is_na(wf) and not (root / wf).is_file():
                errors.append(f"{rel}: wireframe for {sid} not found at {wf}")
        for r in rows_by_title(text, "User Journeys") or []:
            if not r or is_na(r[0]) or len(r) < 3:
                continue
            uc = r[1]
            if uc not in reg or id_type(uc) != "UC":
                errors.append(f"{rel}: journey {r[0]} cites {uc}, which is not a registered use case")
            elif reg[uc]["Status"] == "Dropped":
                errors.append(f"{rel}: journey {r[0]} cites dropped use case {uc}")
            for scr in [x.strip() for x in r[2].split(">") if x.strip()]:
                if scr not in screens:
                    errors.append(f"{rel}: journey {r[0]} uses {scr}, which is not in the Screen Inventory")
        for r in rows_by_title(text, "Messages and UX Copy") or []:
            if not r or len(r) < 3 or is_na(r[0]) or r[0].lower().startswith("pending"):
                continue
            src = r[2]
            if r[1] not in screens:
                errors.append(f"{rel}: message {r[0]} is on {r[1]}, which is not in the Screen Inventory")
            if src.upper() == "GENERAL" or src.lower().startswith("pending"):
                continue
            m = re.match(r"^(\S+-SR-\d{2}-\d{3})-((?:B|ER)\d+)$", src)
            if not m:
                errors.append(f"{rel}: message {r[0]} Source '{src}' must be <SR ID>-ER#, <SR ID>-B# or GENERAL")
                continue
            ids = sr_local_ids(root, m.group(1))
            if ids is None:
                errors.append(f"{rel}: message {r[0]} cites {m.group(1)}, which has no SR file")
            elif m.group(2) not in ids:
                errors.append(f"{rel}: message {r[0]} cites {src}, which is not defined in that SR")


# ---------------------------------------------------------------- traceability
DESIGN_ID = re.compile(r"\b[A-Z][A-Z0-9]*-(CMP|INT|SCR|JRN|API|EVT|ENT)-\d+\b")
GEN_START, GEN_END = "<!-- GENERATED:START -->", "<!-- GENERATED:END -->"
KINDS = ["CMP", "INT", "ADR", "SCR", "JRN", "API", "EVT", "ENT"]


def natkey(x):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", x)]


def design_ids(cell):
    return [m.group(0) for m in DESIGN_ID.finditer(cell or "")]


def build_trace(root, reg):
    """Return (generated region text, gaps list) computed from all sources."""
    ddir = root / DESIGN_DIR
    docs = {n: (ddir / f).read_text(encoding="utf-8") if (ddir / f).is_file() else None
            for n, f in (("ARCHITECTURE", "ARCHITECTURE.md"), ("UI-UX", "UI-UX.md"), ("API", "API.md"), ("DB", "DB.md"))}
    inv, dstatus = {}, {}
    def add_inv(doc, title, artifact, status_col=None):
        if not docs[doc]:
            return
        for r in rows_by_title(docs[doc], title) or []:
            if not r or is_na(r[0]):
                continue
            for x in design_ids(r[0]):
                inv[x] = artifact
                if status_col is not None and len(r) > status_col:
                    dstatus[x] = r[status_col]
    add_inv("ARCHITECTURE", "Components", "ARCHITECTURE", 4)
    add_inv("ARCHITECTURE", "External Integrations", "ARCHITECTURE", 5)
    add_inv("UI-UX", "Screen Inventory", "UI-UX", 4)
    add_inv("UI-UX", "User Journeys", "UI-UX")
    add_inv("API", "Endpoint Inventory", "API", 5)
    add_inv("API", "Events", "API", 7)
    add_inv("DB", "Entity Inventory", "DB", 6)
    links = defaultdict(lambda: defaultdict(set))
    for doc in docs.values():
        if not doc:
            continue
        for r in rows_by_title(doc, "SR Coverage") or []:
            if not r or is_na(r[0]):
                continue
            for cell in r[1:]:
                for x in design_ids(cell):
                    links[r[0]][DESIGN_ID.match(x).group(1)].add(x)
    adrs = {i: a for i, a in read_adrs(root).items()
            if not a["Status"].upper().startswith(("REJECTED", "SUPERSEDED"))}
    for i, a in adrs.items():
        inv[i] = "ADR"
        for sid in ANY_ID.findall(a["Related SRs"]):
            links[sid]["ADR"].add(i)

    live = lambda i: i in reg and reg[i]["Status"] != "Dropped"
    epics = sorted([i for i in reg if id_type(i) == "CRS" and live(i)], key=natkey)
    srs = sorted([i for i in reg if id_type(i) == "SR" and live(i)], key=natkey)
    sr_info = {}
    cited = defaultdict(set)
    for sid in srs:
        f = root / SRS_DIR / f"{sid}.md"
        text = f.read_text(encoding="utf-8") if f.is_file() else ""
        acs = [r for r in section_rows(text, 10) if r and re.fullmatch(re.escape(sid) + r"-AC\d{2}", r[0])] if text else []
        for x in ANY_ID.findall(field(text, "Source") or ""):
            cited[x].add(sid)
        sr_info[sid] = len(acs)

    gaps, req_rows = [], []
    for eid in epics:
        f = root / CRS_DIR / f"{eid}.md"
        if not f.is_file():
            continue
        ucs, steps, iss, qes = parse_epic(f)
        items = [(x, "FLOW" if re.search(r"-[AE]\d+$", x) else "STEP") for x in steps if live(x.rsplit("-", 1)[0])]
        items += [(x, "IS") for x in iss if live(x)] + [(x, "QE") for x in qes if live(x)]
        for x, t in sorted(items, key=lambda it: natkey(it[0])):
            by = sorted(cited.get(x, set()), key=natkey)
            req_rows.append(f"| {eid} | {x} | {t} | {'; '.join(by) if by else 'NONE'} |")
            if not by:
                gaps.append((x, "No SR covers it"))
        if not any(reg[s]["Parent"] == eid for s in srs):
            gaps.append((eid, "CRS has no SR"))

    fwd_rows, dd_total, dd_done, with_design = [], 0, 0, 0
    for sid in srs:
        L = links.get(sid, {})
        cols = ["; ".join(sorted(L.get(k, set()), key=natkey)) or "N/A" for k in KINDS]
        linked = [x for k in ("SCR", "API", "ENT", "EVT") for x in L.get(k, set())]
        if linked:
            dd_total += 1
            pending = any(dstatus.get(x, "").lower().startswith(("pending", "stub", "change - phase 3")) for x in linked)
            dd = "Pending - Phase 3" if pending else "Done"
            dd_done += not pending
        else:
            dd = "N/A - none needed"
        if any(L.get(k) for k in KINDS):
            with_design += 1
        else:
            gaps.append((sid, "No design item linked"))
        if sr_info[sid] == 0:
            gaps.append((sid, "No acceptance criteria"))
        fwd_rows.append(f"| {reg[sid]['Parent']} | {sid} | {reg[sid]['Status']} | {sr_info[sid]} | " + " | ".join(cols)
                        + f" | {dd} | Pending - Phase 3 | Pending - Phase 4 |")

    rev = defaultdict(set)
    for sid in srs:
        for k, xs in links.get(sid, {}).items():
            for x in xs:
                rev[x].add(sid)
    back_rows, traced, as_is, as_is_kept = [], 0, 0, 0
    for x in sorted(inv, key=natkey):
        by = sorted(rev.get(x, set()), key=natkey)
        old = is_existing(dstatus.get(x, "")) or is_change(dstatus.get(x, ""))
        as_is += old
        if old and not by:
            as_is_kept += 1
            back_rows.append(f"| {x} | {inv[x]} | NONE - existing, not changed |")
            continue
        traced += bool(by)
        back_rows.append(f"| {x} | {inv[x]} | {'; '.join(by) if by else 'NONE'} |")
        if not by:
            gaps.append((x, "Not linked to any SR"))

    def pct(c, t):
        return f"| {c} | {t} | {round(100 * c / t)}% |" if t else f"| {c} | {t} | N/A |"
    covered_items = sum(1 for r in req_rows if not r.endswith("| NONE |"))
    epics_with = sum(1 for e in epics if any(reg[s]["Parent"] == e for s in srs))
    summary = [
        "| Source items covered by at least one SR " + pct(covered_items, len(req_rows)),
        "| CRSs with at least one SR " + pct(epics_with, len(epics)),
        "| SRs with acceptance criteria " + pct(sum(1 for s in srs if sr_info[s]), len(srs)),
        "| SRs linked to at least one design item " + pct(with_design, len(srs)),
        "| SRs with detailed design done (where needed) " + pct(dd_done, dd_total),
        "| Design items tracing to an SR " + pct(traced, len(inv) - as_is_kept),
    ]
    if as_is:
        summary.append("| Existing design items not changed by any SR " + pct(as_is_kept, as_is))
    gap_rows = [f"| {i} | {m} |" for i, m in gaps] or ["| N/A - no gaps | N/A |"]
    na_row = lambda n: "| " + " | ".join(["N/A - none"] + ["N/A"] * (n - 1)) + " |"
    out = [GEN_START,
           "## 2. Requirement Coverage",
           "<!-- Every live use case step and flow, other in-scope item and quality expectation, and the SRs whose Source cites it. -->",
           "| CRS ID | Source item | Type | Covered by SRs |", "|---------|-------------|------|----------------|",
           *(req_rows or [na_row(4)]), "",
           "## 3. Forward Traceability",
           "<!-- One row per non-dropped SR. Branch / PR and test cases are filled from Git and test reports in later phases. -->",
           "| CRS ID | SR ID | SR status | AC count | Components | Integrations | Decisions | Screens | Journeys | APIs | Events | Entities | Detailed design | Branch / PR | Test cases |",
           "|---------|-------|-----------|----------|------------|--------------|-----------|---------|----------|------|--------|----------|-----------------|-------------|------------|",
           *(fwd_rows or [na_row(15)]), "",
           "## 4. Backward Traceability",
           "<!-- Every design item in the design inventories and every ADR, and the SRs it serves. -->",
           "| Design item | Design artifact | SRs |", "|-------------|-----------------|-----|",
           *(back_rows or [na_row(3)]), "",
           "## 5. Coverage Summary",
           "| Measure | Covered | Total | Percent |", "|---------|---------|-------|---------|",
           *summary, "",
           "## 6. Gaps",
           "| Item | Missing link |", "|------|--------------|",
           *gap_rows,
           GEN_END]
    return "\n".join(out), gaps


def trace_region(text):
    a, b = text.find(GEN_START), text.find(GEN_END)
    return text[a:b + len(GEN_END)] if a != -1 and b != -1 else None


def gap_actions(text):
    return {r[0]: r for r in (rows_by_title(text, "Gap Actions") or []) if r and not is_na(r[0])}


def cmd_trace(args, root, reg_path):
    code, rows, _ = read_registry(reg_path)
    reg = {r["ID"]: r for r in rows}
    region, gaps = build_trace(root, reg)
    path = root / TRACE_PATH
    if args.check:
        errs = trace_check(root, reg, region, gaps)
        print(("PASS" if not errs else "FAIL") + f" traceability matrix {TRACE_PATH}")
        for e in errs:
            print(f"  - {e}")
        return 0 if not errs else 1
    if not args.write:
        print(region)
        return 0
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        old = trace_region(text)
        if old is None:
            sys.exit(f"ERROR: {TRACE_PATH} has no GENERATED markers; restore them from TPL-TRACE")
        text = text.replace(old, region, 1)
    else:
        tpl = template_file("phase-1/TPL-TRACE.md").read_text(encoding="utf-8")
        title = re.search(r"^# ID Registry: (.*) \((" + C + r")\)\s*$", reg_path.read_text(encoding="utf-8"), re.M)
        pname = title.group(1) if title else "Project"
        me = whoami(args, root) or "id_registry.py"
        team = read_team(root) or {}
        who = f"{me} ({team[me.lower()].title()})" if me.lower() in team else me
        import datetime
        today = datetime.date.today().isoformat()
        text = tpl.replace(trace_region(tpl), region, 1)
        for a, b in (("{{PROJECT_NAME}} ({{CODE}})", f"{pname} ({code})"), ("{{PROJECT_NAME}}", pname),
                     ("| Version | {{X.Y}} |", "| Version | 0.1 |"), ("| Status | {{DRAFT / IN REVIEW / APPROVED}} |", "| Status | DRAFT |"),
                     ("| Prepared by | {{NAME (ROLE)}} |", f"| Prepared by | {who} |"), ("| Date | {{YYYY-MM-DD}} |", f"| Date | {today} |")):
            text = text.replace(a, b, 1)
        text = re.sub(r"^\| \{\{X\.Y\}\} \|.*$", f"| 0.1 | {today} | Initial generation | {who} | N/A - initial |", text, count=1, flags=re.M)
        text = re.sub(r"^\| \{\{ITEM or N/A - no gaps\}\} \|.*$", "| N/A - no gaps | N/A | N/A | N/A | N/A |", text, count=1, flags=re.M)
        path.parent.mkdir(parents=True, exist_ok=True)
    # add a Gap Actions row for every new gap
    acts = gap_actions(text)
    new = [i for i, _ in gaps if i not in acts]
    if new:
        lines = text.splitlines()
        hdr = next(n for n, l in enumerate(lines) if l.strip().startswith("| Item | Action | Owner |"))
        end = hdr + 2
        while end < len(lines) and lines[end].strip().startswith("|"):
            end += 1
        body = [l for l in lines[hdr + 2:end] if not cells(l)[0].upper().startswith("N/A")]
        body += [f"| {i} | To be decided | Unassigned | N/A - not set | OPEN |" for i in new]
        lines[hdr + 2:end] = body
        text = "\n".join(lines) + "\n"
    path.write_text(text, encoding="utf-8")
    print(f"Wrote {TRACE_PATH}: {len(gaps)} gap(s), {len(new)} new gap action row(s)")
    return 0


def trace_check(root, reg, region, gaps):
    errs = []
    path = root / TRACE_PATH
    if not path.is_file():
        return [f"{TRACE_PATH} not found; run: id_registry.py trace --write"]
    text = path.read_text(encoding="utf-8")
    old = trace_region(text)
    if old is None:
        return [f"{TRACE_PATH} has no GENERATED markers"]
    if old.strip() != region.strip():
        errs.append("matrix is out of date with the requirement and design documents; run: id_registry.py trace --write, review and commit")
    acts = gap_actions(text)
    status = (field(text, "Status") or "").upper()
    for i, m in gaps:
        if i not in acts:
            errs.append(f"gap {i} ({m}) has no row in Gap Actions")
        elif len(acts[i]) >= 5 and acts[i][4].upper() == "OPEN" and status == "APPROVED":
            errs.append(f"matrix is APPROVED but gap {i} is still OPEN")
    gap_ids = {i for i, _ in gaps}
    for i, r in acts.items():
        if i not in gap_ids and len(r) >= 5 and r[4].upper() == "OPEN":
            errs.append(f"Gap Actions row {i} is OPEN but it is no longer a gap; mark it RESOLVED")
    return errs


# ---------------------------------------------------------------- progress


def working_days(start, end):
    """Weekdays after start up to and including end."""
    import datetime
    n, d = 0, start
    while d < end:
        d += datetime.timedelta(days=1)
        n += d.weekday() < 5
    return n


def parse_date(v):
    import datetime
    try:
        return datetime.date.fromisoformat(v.strip()[:10])
    except ValueError:
        return None


def stage_no(text):
    m = re.search(r"stage\s*(\d+)", text or "", re.I)
    return m.group(1) if m else None


def build_progress(root, reg, today):
    state_f, audit_f = root / STATE_PATH, root / AUDIT_PATH
    state = state_f.read_text(encoding="utf-8") if state_f.is_file() else ""
    audit = audit_f.read_text(encoding="utf-8") if audit_f.is_file() else ""
    m = re.search(r"progress thresholds[^|\n]*?red\D*(\d+)[^|\n]*?amber\D*(\d+)", state, re.I)
    red, amber = (int(m.group(1)), int(m.group(2))) if m else (5, 2)

    log = [r for r in (rows_by_title(audit, "Log") or []) if len(r) >= 7 and parse_date(r[1])]
    stages, latest = {}, {}
    for r in log:
        date, stage, ev, art, who, ref = parse_date(r[1]), r[2], r[3].lower(), r[4], r[5], r[6]
        st = stages.setdefault(stage, {"start": date, "approved": None, "approver": "N/A", "ref": "N/A", "last": ""})
        st["last"] = ev
        if ev.startswith("approved"):
            st["approved"], st["approver"], st["ref"] = date, who, (ref if not is_na(ref) else "N/A")
        key = re.sub(r"\s+v\d+(\.\d+)*$", "", art.strip())
        latest[key] = (ev, date, stage)
    def stage_status(ev):
        if ev.startswith(("approved", "stage closed", "baselined", "owners confirmed")):
            return "APPROVED"
        if ev.startswith(("submitted", "revised")):
            return "IN REVIEW"
        if ev.startswith(("rejected", "comments received")):
            return "CHANGES REQUESTED"
        return "IN PROGRESS"
    stage_rows = [f"| {k} | {stage_status(v['last'])} | {v['start']} | {v['approved'] or 'N/A'} | {v['approver'] if v['approved'] else 'N/A'} | {v['ref'] if v['approved'] else 'N/A'} |"
                  for k, v in stages.items()]

    cur_stage = field(state, "Current stage") or "N/A"
    waiting_on = field(state, "Waiting on") or "N/A"
    waits = []
    for art, (ev, date, stage) in latest.items():
        if ev.startswith(("submitted", "revised")):
            days = working_days(date, today)
            same = stage_no(cur_stage) is not None and stage_no(cur_stage) == stage_no(stage)
            who = waiting_on if same and not is_na(waiting_on) else "Reviewer (see review record)"
            waits.append((days, f"| {art} | {stage} | {date} | {days} | {who} |"))
    waits.sort(key=lambda w: -w[0])
    oldest = waits[0][0] if waits else 0

    live = lambda i: reg[i]["Status"] != "Dropped"
    epics = sorted([i for i in reg if id_type(i) == "CRS" and live(i)], key=natkey)
    srs = [i for i in reg if id_type(i) == "SR"]
    epic_rows, tot_live, tot_appr = [], 0, 0
    for e in epics:
        mine = [reg[s]["Status"] for s in srs if reg[s]["Parent"] == e]
        c = lambda pred: sum(1 for x in mine if pred(x))
        live_n = c(lambda x: x != "Dropped"); appr = c(lambda x: x == "Approved")
        tot_live += live_n; tot_appr += appr
        pct = f"{round(100 * appr / live_n)}%" if live_n else "N/A"
        epic_rows.append(f"| {e} | {reg[e].get('CRS Owner', 'N/A')} | {live_n} | {c(lambda x: x == 'Draft')} | {c(lambda x: x == 'In review')} | "
                         f"{appr} | {c(lambda x: x.startswith('Changed'))} | {c(lambda x: x == 'Dropped')} | {pct} |")

    items, overdue = [], 0
    for r in rows_by_title(state, "Open Items") or []:
        if not r or len(r) < 5 or is_na(r[0]):
            continue
        due = parse_date(r[4])
        od = "YES" if due and due < today else "NO"
        overdue += od == "YES"
        items.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {od} |")

    change_reqs, open_change_reqs = [], 0
    cdir = root / CR_DIR
    for f in sorted(cdir.glob("*.md"), key=lambda x: natkey(x.stem)) if cdir.is_dir() else []:
        t = f.read_text(encoding="utf-8")
        st = (field(t, "Status") or "N/A")
        open_change_reqs += st.upper() in ("RAISED", "UNDER REVIEW", "APPROVED")
        aff = "; ".join(r[0] for r in (rows_by_title(t, "Affected Items") or []) if r and not is_na(r[0])) or "N/A"
        change_reqs.append(f"| {field(t, 'CR ID') or f.stem} | {field(t, 'Title') or 'N/A'} | {st} | {field(t, 'Date raised') or 'N/A'} | {aff} |")

    tf = root / TRACE_PATH
    gaps = None
    if tf.is_file():
        gaps = sum(1 for r in gap_actions(tf.read_text(encoding="utf-8")).values() if len(r) >= 5 and r[4].upper() == "OPEN")

    reasons_red, reasons_amber = [], []
    if oldest > red: reasons_red.append(f"approval waiting {oldest} working days (> {red})")
    if overdue: reasons_red.append(f"{overdue} overdue open item(s)")
    if not reasons_red:
        if oldest > amber: reasons_amber.append(f"approval waiting {oldest} working days (> {amber})")
        if gaps: reasons_amber.append(f"{gaps} open traceability gap(s)")
    suggested = "RED" if reasons_red else "AMBER" if reasons_amber else "GREEN"
    reason = "; ".join(reasons_red or reasons_amber) or "No rule triggered"
    appr_pct = f"{tot_appr} of {tot_live} ({round(100 * tot_appr / tot_live)}%)" if tot_live else "0 of 0"
    na = lambda n: "| " + " | ".join(["N/A - none"] + ["N/A"] * (n - 1)) + " |"
    out = [GEN_START,
           "## 3. Snapshot", "| Field | Value |", "|-------|-------|",
           f"| As of | {today} |", f"| Current phase | {field(state, 'Current phase') or 'N/A'} |",
           f"| Current stage | {cur_stage} |", f"| Stage status | {field(state, 'Stage status') or 'N/A'} |",
           f"| Suggested status | {suggested} |", f"| Suggestion reason | {reason} |", "",
           "## 4. Indicators", "| Indicator | Value | Threshold |", "|-----------|-------|-----------|",
           f"| Oldest wait for review or approval (working days) | {oldest} | Red > {red}; Amber > {amber} |",
           f"| Items waiting for review or approval | {len(waits)} | N/A |",
           f"| Open traceability gaps | {gaps if gaps is not None else 'N/A - matrix not generated'} | Amber > 0 |",
           f"| Overdue open items | {overdue} | Red > 0 |",
           f"| Open change requests | {open_change_reqs} | N/A |",
           f"| SRs approved | {appr_pct} | N/A |", "",
           "## 5. Stage Progress",
           "| Phase / Stage | Status | Started | Last approved | Approver | Reference |",
           "|---------------|--------|---------|---------------|----------|-----------|",
           *(stage_rows or [na(6)]), "",
           "## 6. Waiting for Review or Approval",
           "| Artifact | Phase / Stage | Submitted on | Working days waiting | Waiting on |",
           "|----------|---------------|--------------|----------------------|------------|",
           *([w[1] for w in waits] or ["| N/A - nothing waiting | N/A | N/A | N/A | N/A |"]), "",
           "## 7. Requirement Progress by CRS",
           "| CRS ID | CRS owner | Total SRs | Draft | In review | Approved | Changed | Dropped | Percent approved |",
           "|---------|------------|-----------|-------|-----------|----------|---------|---------|------------------|",
           *(epic_rows or [na(9)]), "",
           "## 8. Open Items",
           "<!-- Reported from AIDLC-STATE.md section 6; change them there. -->",
           "| Item ID | Type | Description | Owner | Due | Overdue |",
           "|---------|------|-------------|-------|-----|---------|",
           *(items or [na(6)]), "",
           "## 9. Change Requests",
           "<!-- Reported from docs/specs/change-requests/; change them there. -->",
           "| CR ID | Title | Status | Raised on | Affected IDs |",
           "|-------|-------|--------|-----------|--------------|",
           *(change_reqs or [na(5)]),
           GEN_END]
    return "\n".join(out)


def cmd_progress(args, root, reg_path):
    import datetime
    code, rows, _ = read_registry(reg_path)
    reg = {r["ID"]: r for r in rows}
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
    region = build_progress(root, reg, today)
    if not args.write:
        print(region)
        return 0
    path = root / PROGRESS_PATH
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        old = trace_region(text)
        if old is None:
            sys.exit(f"ERROR: {PROGRESS_PATH} has no GENERATED markers; restore them from TPL-PROGRESS")
        text = text.replace(old, region, 1)
    else:
        tpl = template_file("phase-1/TPL-PROGRESS.md").read_text(encoding="utf-8")
        title = re.search(r"^# ID Registry: (.*) \((" + C + r")\)\s*$", reg_path.read_text(encoding="utf-8"), re.M)
        pname = title.group(1) if title else "Project"
        me = whoami(args, root) or "id_registry.py"
        team = read_team(root) or {}
        who = f"{me} ({team[me.lower()].title()})" if me.lower() in team else me
        text = tpl.replace(trace_region(tpl), region, 1)
        for a, b in (("{{PROJECT_NAME}} ({{CODE}})", f"{pname} ({code})"), ("{{PROJECT_NAME}}", pname),
                     ("| Prepared by | {{NAME (ROLE)}} |", f"| Prepared by | {who} |"),
                     ("| Status | {{GREEN / AMBER / RED / NOT YET CONFIRMED}} |", "| Status | NOT YET CONFIRMED |"),
                     ("| Reason | {{ONE_LINE_REASON}} |", "| Reason | N/A - awaiting Project Leader |"),
                     ("| Confirmed by | {{NAME (ROLE)}} |", "| Confirmed by | N/A - not confirmed |"),
                     ("| Confirmed on | {{YYYY-MM-DD}} |", "| Confirmed on | N/A - not confirmed |")):
            text = text.replace(a, b, 1)
        text = re.sub(r"^\| \{\{YYYY-MM-DD\}\} \| \{\{GREEN.*$", f"| {today} | NOT YET CONFIRMED | Initial generation | {who} |",
                      text, count=1, flags=re.M)
        path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    sug = re.search(r"\| Suggested status \| (\w+) \|", region).group(1)
    print(f"Wrote {PROGRESS_PATH}: suggested status {sug}. The Project Leader confirms it in section 2 and adds a Status History row.")
    return 0


# ---------------------------------------------------------------- input coverage


def subsection_rows(text, number):
    """Data rows of tables under '### <number> ...' up to the next heading."""
    rows, inside, hdr = [], False, False
    for line in text.splitlines():
        t = line.strip()
        if re.match(r"^#{1,6}\s", t):
            inside = bool(re.match(r"^###\s+" + re.escape(number) + r"\s", t))
            hdr = False
            continue
        if inside and t.startswith("|"):
            if not hdr:
                hdr = True
                continue
            c = cells(t)
            if not set("".join(c)) <= set("-: "):
                rows.append(c)
    return rows


def numbered(rows):
    return {r[0] for r in rows if len(r) >= 2 and r[0].isdigit() and not is_na(r[1])}


def check_input_coverage(root, reg, errors, warnings):
    state_f = root / STATE_PATH
    state = state_f.read_text(encoding="utf-8") if state_f.is_file() else ""
    report_only = re.search(r"input coverage\s*:\s*report only", state, re.I)
    f = root / INCOV_PATH
    epics_live = [i for i, r in reg.items() if id_type(i) == "CRS" and r["Status"] != "Dropped"]
    submitted = any(reg[i]["Status"] in ("In review", "Approved") or reg[i]["Status"].startswith("Changed") for i in epics_live)
    if not f.is_file():
        if report_only:
            warnings.append(f"{INCOV_PATH} not used (Tailoring: input coverage report only); the review record must report coverage")
        elif epics_live:
            (errors if submitted else warnings).append(f"{INCOV_PATH} not found; create it from TPL-INCOV (Stage 1 step 6)")
        return
    rel = INCOV_PATH
    text = f.read_text(encoding="utf-8")
    sources = {}
    for r in rows_by_title(text, "Input Sources") or []:
        if not r or len(r) < 2 or is_na(r[0]):
            continue
        if not re.fullmatch(r"IN\d{2}", r[0]):
            errors.append(f"{rel}: source ID '{r[0]}' must be IN##")
        if r[0] in sources:
            errors.append(f"{rel}: duplicate source ID {r[0]}")
        sources[r[0]] = r[1]
        loc = r[1]
        if not loc.upper().startswith("RESTRICTED:") and not (root / loc).is_file():
            errors.append(f"{rel}: source {r[0]} file not found at {loc}")
    # CRS targets
    targets = {}
    for e in epics_live:
        ef = root / CRS_DIR / f"{e}.md"
        if not ef.is_file():
            continue
        et = ef.read_text(encoding="utf-8")
        ucs, steps, iss, qes = parse_epic(ef)
        targets[e] = {"ids": {e} | ucs | steps | iss | qes,
                      "SC": numbered(rows_by_title(et, "Success Criteria") or []),
                      "RULE": numbered(rows_by_title(et, "Business Rules") or []),
                      "OOS": numbered(subsection_rows(et, "5.3"))}
    all_ids = set().union(*(t["ids"] for t in targets.values())) if targets else set()
    total = mapped = oos_only = unmapped = 0
    seen = set()
    for r in rows_by_title(text, "Requirement Statements") or []:
        if not r or len(r) < 5 or is_na(r[0]):
            continue
        sid, lands = r[0], r[3]
        total += 1
        m = re.fullmatch(r"(IN\d{2})-S\d{3}", sid)
        if not m:
            errors.append(f"{rel}: statement ID '{sid}' must be IN##-S###")
        elif m.group(1) not in sources:
            errors.append(f"{rel}: statement {sid} cites unknown source {m.group(1)}")
        if sid in seen:
            errors.append(f"{rel}: duplicate statement ID {sid}")
        seen.add(sid)
        parts = [x.strip() for x in lands.split(";") if x.strip()]
        if any(x.upper() == "UNMAPPED" for x in parts):
            unmapped += 1
            continue
        has_item = has_oos = False
        for x in parts:
            k = re.fullmatch(r"(\S+-CRS-\d{2})\s+(SC|RULE|OOS)\s+(\d+)", x, re.I)
            if k:
                e, kind, n = k.group(1), k.group(2).upper(), k.group(3)
                if e not in targets:
                    errors.append(f"{rel}: {sid} lands in {x}, but {e} is not a live CRS with a file")
                elif n not in targets[e][kind]:
                    errors.append(f"{rel}: {sid} lands in {x}, but {e} has no {kind} row {n}")
                elif kind == "OOS":
                    has_oos = True
                else:
                    has_item = True
            elif x in all_ids:
                has_item = True
            else:
                errors.append(f"{rel}: {sid} lands in '{x}', which is not an existing CRS, use case, step/flow, IS, QE, SC, RULE or OOS")
        if has_item:
            mapped += 1
        elif has_oos:
            oos_only += 1
    if unmapped:
        (errors if submitted else warnings).append(f"{rel}: {unmapped} requirement statement(s) UNMAPPED; resolve before submitting Stage 1 for review")
    summ = {r[0]: r[1] for r in (rows_by_title(text, "Coverage Summary") or []) if len(r) >= 2}
    for label, val in (("Requirement statements", total), ("Mapped to CRS items", mapped),
                       ("Out of scope only", oos_only), ("Unmapped", unmapped)):
        if summ.get(label) != str(val):
            errors.append(f"{rel}: Coverage Summary '{label}' is {summ.get(label)!r}, computed {val}")
    if not sources:
        errors.append(f"{rel}: no input sources listed")


# ---------------------------------------------------------------- Phase 2: phases and capacity
SKILLS = {"FRONTEND", "MOBILE", "BACKEND", "DATA", "INTEGRATION", "DEVOPS", "TESTING", "AI-ML", "UX-DESIGN", "SECURITY"}
DAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


def merged_all(root):
    """{(phase, stage): date} of every verified 'Merged to dev' event in the audit log."""
    f = root / AUDIT_PATH
    out = {}
    ok = verified_exits(root)[0]
    if not f.is_file():
        return out
    for r in rows_by_title(f.read_text(encoding="utf-8"), "Log") or []:
        if len(r) < 4 or not r[3].lower().startswith("merged to dev"):
            continue
        m = re.match(r"\s*(\d+)", r[2]); n = stage_no(r[2]); d = parse_date(r[1])
        if m and n and d and (m.group(1), n) in ok:
            out[(m.group(1), n)] = d
    return out


def phase_gate(root, phase, stage):
    """Errors if work for <phase> stage <stage> may not start yet (phase >= 2)."""
    merged, errs = merged_all(root), list(phase0_errors(root))
    if phase >= 2:
        for k in range(1, 5):
            if ("1", str(k)) not in merged:
                errs.append(f"Phase 1 Stage {k} baseline is not merged to dev; Phase {phase} cannot start")
    for k in range(1, stage):
        if (str(phase), str(k)) not in merged:
            errs.append(f"Phase {phase} Stage {k} baseline is not merged to dev (no 'Merged to dev' event for "
                        f"{phase} / Stage {k}); Phase {phase} Stage {stage} cannot start")
    return errs


def parse_workdays(v):
    v = v.upper().replace(" ", "")
    m = re.fullmatch(r"([A-Z]{3})-([A-Z]{3})", v)
    if m and m.group(1) in DAYS and m.group(2) in DAYS:
        a, b = DAYS.index(m.group(1)), DAYS.index(m.group(2))
        return set(range(a, b + 1)) if a <= b else None
    parts = [x for x in re.split(r"[;,]", v) if x]
    return {DAYS.index(x) for x in parts} if parts and all(x in DAYS for x in parts) else None


def build_capacity(root, text):
    """Validate TEAM-CAPACITY.md and return (generated region, errors)."""
    import datetime
    errs = []
    rel = TEAM_PATH
    st = {r[0]: r[1] for r in (rows_by_title(text, "Cycle Settings") or []) if len(r) >= 2}
    def num(key, cast, lo, hi):
        try:
            v = cast(st.get(key, "").strip())
        except ValueError:
            errs.append(f"{rel}: '{key}' must be a number (found {st.get(key)!r})"); return None
        if not (lo <= v <= hi):
            errs.append(f"{rel}: '{key}' must be between {lo} and {hi} (found {v})"); return None
        return v
    weeks = num("Cycle length (weeks)", int, 2, 4)
    hours = num("Hours per day", float, 1, 12)
    focus = num("Focus factor", float, 0.1, 1.0)
    reserve = num("Integration reserve (%)", float, 10, 15)
    start, horizon = parse_date(st.get("Cycle 1 start", "")), parse_date(st.get("Planning horizon end", ""))
    wd = parse_workdays(st.get("Working days", ""))
    if not start: errs.append(f"{rel}: 'Cycle 1 start' must be a date YYYY-MM-DD")
    if not horizon: errs.append(f"{rel}: 'Planning horizon end' must be a date YYYY-MM-DD")
    if wd is None: errs.append(f"{rel}: 'Working days' must be like MON-FRI, MON-SAT or MON; TUE; ...")
    if start and horizon and horizon <= start: errs.append(f"{rel}: planning horizon end must be after cycle 1 start")
    if start and wd is not None and start.weekday() not in wd: errs.append(f"{rel}: cycle 1 start {start} is not a working day")
    team = read_team(root) or {}
    members, emails = {}, {}
    for r in rows_by_title(text, "Team Members") or []:
        if not r or len(r) < 5 or is_na(r[0]):
            continue
        name = r[0]
        if team and name.lower() not in team:
            errs.append(f"{rel}: member '{name}' is not in the Team table of {STATE_PATH}")
        sk = [x.strip().upper() for x in r[1].split(";") if x.strip()]
        bad = [x for x in sk if x not in SKILLS]
        if not sk or bad:
            errs.append(f"{rel}: {name} skills {bad or '(none)'} not in {sorted(SKILLS)}")
        try:
            alloc = int(r[2].strip().rstrip("%"))
            if not 1 <= alloc <= 100: raise ValueError
        except ValueError:
            errs.append(f"{rel}: {name} allocation '{r[2]}' must be 1-100"); alloc = 0
        af = parse_date(r[3]); at = horizon if is_na(r[4]) else parse_date(r[4])
        if not af or not at:
            errs.append(f"{rel}: {name} availability dates must be YYYY-MM-DD (or N/A - end of horizon)")
        elif at < af:
            errs.append(f"{rel}: {name} available to is before available from")
        if name in members:
            errs.append(f"{rel}: {name} listed twice")
        email = r[5].strip().lower() if len(r) >= 6 else ""
        if not re.match(r"^[^@\s|]+@[^@\s|]+$", email):
            errs.append(f"{rel}: {name} needs an Email (the address in their git config user.email), found '{email or 'nothing'}'")
        elif email in emails:
            errs.append(f"{rel}: email {email} is used by both {emails[email]} and {name}")
        else:
            emails[email] = name
        members[name] = (alloc, af, at)
    if not members:
        errs.append(f"{rel}: no team members listed")
    hol = set()
    for r in rows_by_title(text, "Holidays") or []:
        if not r or is_na(r[0]):
            continue
        d = parse_date(r[0])
        if not d: errs.append(f"{rel}: holiday date '{r[0]}' must be YYYY-MM-DD")
        else: hol.add(d)
    leave = defaultdict(set)
    for r in rows_by_title(text, "Planned Leave") or []:
        if not r or len(r) < 3 or is_na(r[0]):
            continue
        if r[0] not in members:
            errs.append(f"{rel}: leave for '{r[0]}', who is not in Team Members"); continue
        a, b = parse_date(r[1]), parse_date(r[2])
        if not a or not b or b < a:
            errs.append(f"{rel}: leave dates for {r[0]} are invalid"); continue
        _, af, at = members[r[0]]
        if af and at and (a < af or b > at):
            errs.append(f"{rel}: leave for {r[0]} ({a} to {b}) is outside their availability")
        d = a
        while d <= b:
            leave[r[0]].add(d); d += datetime.timedelta(days=1)
    if errs or None in (weeks, hours, focus, reserve):
        return None, errs
    summ, detail, n, cs = [], [], 1, start
    while cs <= horizon:
        ce = min(cs + datetime.timedelta(days=7 * weeks - 1), horizon)
        days = [cs + datetime.timedelta(days=i) for i in range((ce - cs).days + 1)]
        work = [d for d in days if d.weekday() in wd and d not in hol]
        total = 0.0
        for name, (alloc, af, at) in members.items():
            avail = [d for d in work if af <= d <= at and d not in leave[name]]
            h = round(len(avail) * hours * alloc / 100 * focus, 1)
            total += h
            detail.append(f"| {n} | {name} | {len(avail)} | {h:.1f} |")
        res = round(total * reserve / 100, 1)
        summ.append(f"| {n} | {cs} | {ce} | {total:.1f} | {res:.1f} | {total - res:.1f} |")
        n += 1; cs = ce + datetime.timedelta(days=1)
    region = "\n".join([GEN_START, "## 6. Capacity per Cycle",
        "| Cycle | Start | End | Team SR hours | Integration reserve | Plannable hours |",
        "|-------|-------|-----|---------------|---------------------|-----------------|", *summ, "",
        "## 7. Capacity per Person",
        "| Cycle | Person | Working days available | SR hours |",
        "|-------|--------|------------------------|----------|", *detail, GEN_END])
    return region, errs


def check_capacity(root, errors, warnings, required):
    f = root / TEAM_PATH
    if not f.is_file():
        (errors if required else warnings).append(f"{TEAM_PATH} not found; create it from TPL-TEAM (Phase 2 Stage 1)")
        return
    text = f.read_text(encoding="utf-8")
    region, errs = build_capacity(root, text)
    errors.extend(errs)
    old = trace_region(text)
    if region and (old is None or old.strip() != region.strip()):
        errors.append(f"{TEAM_PATH}: capacity sections are out of date; run: id_registry.py capacity --write")


def cmd_capacity(args, root, reg_path):
    f = root / TEAM_PATH
    if not f.is_file():
        sys.exit(f"ERROR: {TEAM_PATH} not found; create it from templates/phase-2/TPL-TEAM.md first")
    text = f.read_text(encoding="utf-8")
    region, errs = build_capacity(root, text)
    if errs:
        print(f"FAIL {TEAM_PATH}")
        for e in errs:
            print(f"  - {e}")
        return 1
    if args.check:
        old = trace_region(text)
        ok = old is not None and old.strip() == region.strip()
        print(("PASS" if ok else "FAIL") + f" {TEAM_PATH}" + ("" if ok else "\n  - capacity sections are out of date; run: id_registry.py capacity --write"))
        return 0 if ok else 1
    if not args.write:
        print(region); return 0
    old = trace_region(text)
    if old is None:
        sys.exit(f"ERROR: {TEAM_PATH} has no GENERATED markers; restore them from TPL-TEAM")
    f.write_text(text.replace(old, region, 1), encoding="utf-8")
    plan = [l for l in region.splitlines() if re.match(r"^\| \d+ \| \d{4}-", l)]
    print(f"Wrote {TEAM_PATH}: {len(plan)} cycle(s)")
    return 0


# ---------------------------------------------------------------- Phase 2: sizing
DEFAULT_BANDS = {"LOW": 3.0, "MEDIUM": 6.0, "HIGH": 16.0}


def gen_regions(text):
    """All (start, end) spans of GENERATED regions, in order."""
    spans, pos = [], 0
    while True:
        a = text.find(GEN_START, pos)
        if a == -1:
            return spans
        b = text.find(GEN_END, a)
        if b == -1:
            return spans
        spans.append((a, b + len(GEN_END)))
        pos = b + len(GEN_END)


def replace_regions(text, regions):
    spans = gen_regions(text)
    if len(spans) != len(regions):
        return None
    for (a, b), new in reversed(list(zip(spans, regions))):
        text = text[:a] + new + text[b:]
    return text


def sizing_settings(root):
    """(bands, limit hours, total plannable hours or None)."""
    state = (root / STATE_PATH).read_text(encoding="utf-8") if (root / STATE_PATH).is_file() else ""
    bands = dict(DEFAULT_BANDS)
    m = re.search(r"sizing bands[^|\n]*?low\D*([\d.]+)[^|\n]*?medium\D*([\d.]+)[^|\n]*?high\D*([\d.]+)", state, re.I)
    if m:
        bands = {"LOW": float(m.group(1)), "MEDIUM": float(m.group(2)), "HIGH": float(m.group(3))}
    hours, plannable = 8.0, None
    tf = root / TEAM_PATH
    if tf.is_file():
        tt = tf.read_text(encoding="utf-8")
        st = {r[0]: r[1] for r in (rows_by_title(tt, "Cycle Settings") or []) if len(r) >= 2}
        try:
            hours = float(st.get("Hours per day", "8"))
        except ValueError:
            pass
        rows = rows_by_title(tt, "Capacity per Cycle") or []
        try:
            plannable = round(sum(float(r[5]) for r in rows if len(r) >= 6 and r[0].isdigit()), 1)
        except ValueError:
            plannable = None
    return bands, 3 * hours, plannable


def derive_skills(root, reg, srs):
    """{sid: (definite set, suggested set)} from design links, per the skill derivation rules."""
    ddir = root / DESIGN_DIR
    docs = {n: (ddir / f).read_text(encoding="utf-8") if (ddir / f).is_file() else ""
            for n, f in (("A", "ARCHITECTURE.md"), ("U", "UI-UX.md"), ("P", "API.md"), ("D", "DB.md"))}
    links = defaultdict(lambda: defaultdict(set))
    for doc in docs.values():
        for r in rows_by_title(doc, "SR Coverage") or []:
            if r and not is_na(r[0]):
                for cell in r[1:]:
                    for x in design_ids(cell):
                        links[r[0]][DESIGN_ID.match(x).group(1)].add(x)
    ent_first = {}
    for r in rows_by_title(docs["D"], "Entity Inventory") or []:
        if len(r) >= 7:
            m = re.search(r"\((\S+-SR-\d{2}-\d{3})\)", r[6])
            if m:
                ent_first[r[0]] = m.group(1)
    users = defaultdict(list)
    for sid in sorted(srs, key=natkey):
        for k in ("INT", "EVT"):
            for x in links[sid].get(k, ()):
                users[x].append(sid)
    plat = ""
    for r in rows_by_title(docs["U"], "Design Standards") or []:
        if len(r) >= 2 and r[0].lower().startswith("supported platforms"):
            plat = r[1].lower()
    mobile = any(w in plat for w in ("mobile", "android", "ios", "tablet"))
    web = any(w in plat for w in ("web", "browser", "desktop")) or not mobile
    out = {}
    for sid in srs:
        L, defin, sugg = links.get(sid, {}), set(), set()
        if L.get("SCR"):
            if web: defin.add("FRONTEND")
            if mobile: defin.add("MOBILE")
        if L.get("CMP") or L.get("API"):
            defin.add("BACKEND")
        for e in L.get("ENT", ()):
            (defin if ent_first.get(e) == sid else sugg).add("DATA")
        for x in list(L.get("INT", ())) + list(L.get("EVT", ())):
            (defin if users[x] and users[x][0] == sid else sugg).add("INTEGRATION")
        f = root / SRS_DIR / f"{sid}.md"
        cat = (field(f.read_text(encoding="utf-8"), "Category") or "").upper() if f.is_file() else ""
        if cat in ("PERFORMANCE", "SCALABILITY"): defin.add("TESTING")
        if cat == "RELIABILITY": defin.add("DEVOPS")
        if cat == "SECURITY": defin.add("SECURITY")
        out[sid] = (defin, sugg - defin)
    return out


def build_sizing(root, reg, text):
    """Return ([region2, region6to8], errors, warnings, oversize list)."""
    errs, warns = [], []
    bands, limit, plannable = sizing_settings(root)
    srs = sorted([i for i, r in reg.items() if id_type(i) == "SR" and r["Status"] == "Approved"], key=natkey)
    approved = set(srs)
    def rows(title):
        return [r for r in (rows_by_title(text, title) or []) if r and not is_na(r[0])]
    cx_over, eff_over, sk_adj = {}, {}, {}
    for r in rows("Complexity Review"):
        if r[0] not in approved: errs.append(f"{SIZE_PATH}: Complexity Review cites {r[0]}, which is not an approved SR"); continue
        if len(r) < 2 or r[1].upper() not in bands: errs.append(f"{SIZE_PATH}: {r[0]} new complexity must be LOW, MEDIUM or HIGH"); continue
        cx_over[r[0]] = r[1].upper()
    for r in rows("Effort Overrides"):
        if r[0] not in approved: errs.append(f"{SIZE_PATH}: Effort Overrides cites {r[0]}, which is not an approved SR"); continue
        try:
            h = float(r[1])
            if not 0 < h <= limit: raise ValueError
            eff_over[r[0]] = h
        except (ValueError, IndexError):
            errs.append(f"{SIZE_PATH}: {r[0]} override must be hours above 0 and at most the {limit:g} h limit")
    for r in rows("Skill Adjustments"):
        if r[0] not in approved: errs.append(f"{SIZE_PATH}: Skill Adjustments cites {r[0]}, which is not an approved SR"); continue
        add = {x.strip().upper() for x in r[1].split(";") if x.strip() and not is_na(x)} if len(r) > 1 else set()
        rem = {x.strip().upper() for x in r[2].split(";") if x.strip() and not is_na(x)} if len(r) > 2 else set()
        bad = (add | rem) - SKILLS
        if bad: errs.append(f"{SIZE_PATH}: {r[0]} skill adjustment uses unknown skills {sorted(bad)}")
        sk_adj[r[0]] = (add & SKILLS, rem & SKILLS)
    derived = derive_skills(root, reg, srs)
    lines, oversize = [], []
    tot_epic, total = defaultdict(float), 0.0
    for sid in srs:
        f = root / SRS_DIR / f"{sid}.md"
        t = f.read_text(encoding="utf-8") if f.is_file() else ""
        base_cx = (field(t, "Complexity") or "").upper()
        cx = cx_over.get(sid, base_cx)
        if cx not in bands:
            errs.append(f"{SIZE_PATH}: {sid} has no valid Complexity (found {base_cx!r}); fix the SR or add a Complexity Review row")
            continue
        h = eff_over.get(sid, bands[cx]); src = "OVERRIDE" if sid in eff_over else "BAND"
        defin, sugg = derived.get(sid, (set(), set()))
        add, rem = sk_adj.get(sid, (set(), set()))
        req = (defin | add) - rem
        sugg = sugg - req - rem
        over = h > limit
        if over: oversize.append((sid, h))
        epic = reg[sid]["Parent"]
        tot_epic[epic] += h; total += h
        lines.append(f"| {sid} | {epic} | {cx} | {h:g} | {src} | {'; '.join(sorted(req)) or 'N/A - none'} | "
                     f"{'; '.join(x + '?' for x in sorted(sugg)) or 'N/A'} | {'YES' if over else 'NO'} |")
        if not req: warns.append(f"{SIZE_PATH}: {sid} has no required skills; add them in Skill Adjustments")
    summ = [f"| Approved SRs sized | {len(lines)} |", f"| Total effort (h) | {total:g} |"]
    summ += [f"| Effort for {e} (h) | {tot_epic[e]:g} |" for e in sorted(tot_epic, key=natkey)]
    if plannable is None:
        summ.append("| Plannable capacity to horizon (h) | N/A - TEAM-CAPACITY not generated |")
    else:
        pct = f"{round(100 * total / plannable)}%" if plannable else "N/A"
        summ.append(f"| Plannable capacity to horizon (h) | {plannable:g} |")
        summ.append(f"| Effort as share of capacity | {pct} |")
        if total > plannable:
            warns.append(f"{SIZE_PATH}: total effort {total:g} h exceeds plannable capacity {plannable:g} h; "
                         f"the PM should decide on scope, team or horizon and record it")
    bands_rows = [f"| {k} | {v:g} |" for k, v in bands.items()]
    r2 = "\n".join([GEN_START, "## 2. Bands in Use", "| Complexity | Planning hours |", "|------------|----------------|", *bands_rows, GEN_END])
    over_rows = [f"| {s} | {h:g} | {limit:g} |" for s, h in oversize] or ["| N/A - none | N/A | N/A |"]
    r6 = "\n".join([GEN_START, "## 6. Effort per SR",
        "| SR ID | CRS ID | Planning complexity | Effort (h) | Effort source | Required skills | Suggested skills | Over limit |",
        "|-------|---------|---------------------|------------|---------------|-----------------|------------------|------------|",
        *(lines or ["| N/A - none | N/A | N/A | N/A | N/A | N/A | N/A | N/A |"]), "",
        "## 7. Effort Summary", "| Measure | Value |", "|---------|-------|", *summ, "",
        "## 8. Oversize SRs",
        "<!-- SRs over the 3-day limit. Each must be split by change request before this document can be approved. -->",
        "| SR ID | Effort (h) | Limit (h) |", "|-------|------------|-----------|", *over_rows, GEN_END])
    return [r2, r6], errs, warns, oversize


def check_sizing(root, reg, errors, warnings, required):
    f = root / SIZE_PATH
    if not f.is_file():
        (errors if required else warnings).append(f"{SIZE_PATH} not found; create it from TPL-SIZE (Phase 2 Stage 2)")
        return
    text = f.read_text(encoding="utf-8")
    regions, errs, warns, oversize = build_sizing(root, reg, text)
    errors.extend(errs); warnings.extend(warns)
    spans = gen_regions(text)
    if len(spans) != 2 or [text[a:b].strip() for a, b in spans] != [r.strip() for r in regions]:
        errors.append(f"{SIZE_PATH}: generated sections are out of date; run: id_registry.py size --write")
    status = (field(text, "Status") or "").upper()
    for sid, h in oversize:
        msg = f"{SIZE_PATH}: {sid} is {h:g} h, over the 3-day limit; split it by change request"
        (errors if status in ("IN REVIEW", "APPROVED") else warnings).append(msg)


def cmd_size(args, root, reg_path):
    code, rows, _ = read_registry(reg_path)
    reg = {r["ID"]: r for r in rows}
    f = root / SIZE_PATH
    if not f.is_file():
        sys.exit(f"ERROR: {SIZE_PATH} not found; create it from templates/phase-2/TPL-SIZE.md first")
    text = f.read_text(encoding="utf-8")
    if args.check:
        errors, warnings = [], []
        check_sizing(root, reg, errors, warnings, True)
        print(("PASS" if not errors else "FAIL") + f" {SIZE_PATH}")
        for e in errors: print(f"  - {e}")
        for w in warnings: print(f"  ! {w}")
        return 0 if not errors else 1
    regions, errs, warns, oversize = build_sizing(root, reg, text)
    if not args.write:
        print("\n\n".join(regions)); return 0
    new = replace_regions(text, regions)
    if new is None:
        sys.exit(f"ERROR: {SIZE_PATH} must have exactly two GENERATED regions (sections 2 and 6-8); restore them from TPL-SIZE")
    f.write_text(new, encoding="utf-8")
    sized = sum(1 for l in regions[1].splitlines() if re.match(r"^\| \S+-SR-", l))
    print(f"Wrote {SIZE_PATH}: {sized} SR(s) sized, {len(oversize)} oversize")
    for e in errs: print(f"  - {e}")
    for w in warns: print(f"  ! {w}")
    return 0


# ---------------------------------------------------------------- Phase 0: project initiation and codebase baseline
CODE_EXCLUDE = ["docs/", "tools/aidlc/", ".aidlc/", ".aidlc.json", ".gitattributes", ".gitignore"]
LANG = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
        ".ts": "TypeScript", ".tsx": "TypeScript", ".java": "Java", ".kt": "Kotlin", ".kts": "Kotlin", ".cs": "C#",
        ".vb": "Visual Basic", ".fs": "F#", ".go": "Go", ".rb": "Ruby", ".php": "PHP", ".swift": "Swift",
        ".m": "Objective-C", ".c": "C", ".h": "C/C++", ".cpp": "C++", ".cc": "C++", ".hpp": "C/C++", ".rs": "Rust",
        ".scala": "Scala", ".dart": "Dart", ".sql": "SQL", ".html": "HTML", ".htm": "HTML", ".cshtml": "HTML",
        ".css": "CSS", ".scss": "CSS", ".less": "CSS", ".vue": "Vue", ".svelte": "Svelte", ".sh": "Shell",
        ".ps1": "PowerShell", ".bat": "Batch", ".xml": "XML", ".json": "JSON", ".yaml": "YAML", ".yml": "YAML",
        ".md": "Markdown", ".gradle": "Gradle", ".tf": "Terraform", ".proto": "Protobuf", ".graphql": "GraphQL"}


def own_dir():
    return Path(__file__).resolve().parent


def skill_base():
    """Folder holding templates/ and review/: tools/aidlc/ itself, or the skill folder above scripts/."""
    return own_dir() if (own_dir() / "templates").is_dir() else own_dir().parent


def template_ok(path):
    """(ok, one-line result) from check_template.py."""
    if not path.is_file():
        return False, "file not found"
    r = subprocess.run([sys.executable, str(own_dir() / "check_template.py"), "--artifact", str(path),
                        "--templates", str(skill_base() / "templates")], capture_output=True, text=True)
    lines = [l.strip(" -") for l in r.stdout.splitlines() if l.strip()]
    if r.returncode == 0:
        return True, "PASS"
    return False, (lines[1] if len(lines) > 1 else (lines[0] if lines else "check failed"))


def cell(v):
    return str(v).replace("|", "/").replace("\n", " ").strip() or "N/A"


def state_identity(root):
    """(project name, code) from the AIDLC-STATE.md title."""
    f = root / STATE_PATH
    m = re.search(r"^# AIDLC State: (.*) \((" + C + r")\)\s*$", f.read_text(encoding="utf-8"), re.M) if f.is_file() else None
    return (m.group(1), m.group(2)) if m else ("Project", "CODE")


def repo_name(root):
    rc, out = run_git(root, "remote", "get-url", "origin")
    url = out.strip() if rc == 0 and out.strip() else root.name
    return re.sub(r"//[^/@]*@", "//", url)  # never keep credentials from the remote URL


def load_config(root):
    import json
    f = root / CONFIG_PATH
    if not f.is_file():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        return {"_invalid": True}


def region_rows(region):
    return [cells(l) for l in region.splitlines()[4:] if l.strip().startswith("|")]


def fill_header(text, root, who, today):
    pname, code = state_identity(root)
    pt = project_type(root) or "SCRATCH"
    for a, b in (("{{PROJECT_NAME}} ({{CODE}})", f"{pname} ({code})"), ("{{PROJECT_NAME}}", pname),
                 ("{{SCRATCH / LEGACY}}", pt), ("{{REPOSITORY_NAME_OR_URL}}", repo_name(root)),
                 ("| Version | {{X.Y}} |", "| Version | 0.1 |"),
                 ("| Status | {{DRAFT / IN REVIEW / APPROVED}} |", "| Status | DRAFT |"),
                 ("| Prepared by | {{NAME (ROLE)}} |", f"| Prepared by | {who} |"),
                 ("| Date | {{YYYY-MM-DD}} |", f"| Date | {today} |")):
        text = text.replace(a, b)
    text = re.sub(r"^\| \{\{X\.Y\}\} \|.*$", f"| 0.1 | {today} | Initial generation | {who} | N/A - initial |",
                  text, count=1, flags=re.M)
    return text


def preparer(args, root):
    me = whoami(args, root) or "id_registry.py"
    team = read_team(root) or {}
    return f"{me} ({team[me.lower()].title()})" if me.lower() in team else me


def code_paths(root, sha):
    rc, out = run_git(root, "ls-tree", "-r", "--name-only", sha)
    return [f for f in out.splitlines() if f and not any(f == x or f.startswith(x) for x in CODE_EXCLUDE)] if rc == 0 else []


def default_baseline_commit(root):
    excl = [f":(exclude){x.rstrip('/')}" for x in CODE_EXCLUDE]
    rc, out = run_git(root, "log", "-1", "--format=%h", "HEAD", "--", ".", *excl)
    return out.strip() if rc == 0 and out.strip() else None


def baseline_facts_region(root, sha):
    """(region text, errors) for TPL-BASELINE section 2, computed at the baseline commit."""
    rc, out = run_git(root, "log", "-1", "--format=%h|%cs", sha)
    if rc != 0 or "|" not in out:
        return None, [f"baseline commit '{sha}' not found"]
    short, date = out.strip().split("|")
    files = code_paths(root, short)
    sys.path.insert(0, str(own_dir()))
    import sr as SR
    globs = SR.cfg(root)["test_globs"]
    tests = [f for f in files if SR.matches(f, globs)]
    commits = run_git(root, "rev-list", "--count", short)[1].strip()
    first = run_git(root, "log", "--reverse", "--format=%cs", short)[1].splitlines()
    authors = {a.strip().lower() for a in run_git(root, "log", "--format=%ae", short)[1].splitlines() if a.strip()}
    langs = defaultdict(int)
    for f in files:
        langs[LANG.get(Path(f).suffix.lower(), "Other")] += 1
    facts = [("Baseline commit", f"{short} ({date})"), ("Tracked files (excluding docs/ and tools/aidlc/)", len(files)),
             ("Test files (test_globs)", len(tests)), ("Commits up to the baseline commit", commits),
             ("First commit", first[0] if first else "N/A - none"), ("Distinct commit authors", len(authors))]
    lrows = sorted(langs.items(), key=lambda kv: (-kv[1], kv[0]))
    return "\n".join([GEN_START, "## 2. Repository Facts", "| Fact | Value |", "|------|-------|",
                      *[f"| {a} | {cell(b)} |" for a, b in facts], "",
                      "| Language | Files |", "|----------|-------|",
                      *([f"| {a} | {b} |" for a, b in lrows] or ["| N/A - no files | 0 |"]), GEN_END]), []


def baseline_coverage_region(root, report):
    """(region text, {measure: pct or None}, errors) for TPL-BASELINE section 7.1."""
    head = [GEN_START, "### 7.1 Test Coverage", "| Measure | Covered | Total | Percent |", "|---------|---------|-------|---------|"]
    if report is None:
        return "\n".join(head + [f"| {m} | N/A - no coverage report | N/A | N/A - not measured |"
                                 for m in ("LINE", "BRANCH", "FUNCTION")] + [GEN_END]), {}, []
    if not Path(report).is_file():
        return None, {}, [f"coverage report {report} not found"]
    sys.path.insert(0, str(own_dir()))
    import sr as SR
    pct, cnt = SR.overall_coverage(root, SR.read_coverage(report))
    rows = []
    for m in ("line", "branch", "function"):
        c, t = cnt[m]
        rows.append(f"| {m.upper()} | {c} | {t} | {pct[m] if pct[m] is not None else 'N/A - no ' + m + ' data'} |")
    return "\n".join(head + rows + [GEN_END]), pct, []


def baseline_pcts(region):
    out = {}
    for r in region_rows(region.replace("### 7.1", "## 7.1")):
        if len(r) >= 4 and r[0].lower() in ("line", "branch", "function"):
            try:
                out[r[0].lower()] = float(r[3])
            except ValueError:
                out[r[0].lower()] = None
    return out


def baseline_record_errors(root, recompute, report=None):
    """Errors for docs/specs/design/CODEBASE-BASELINE.md (TPL-BASELINE) and the coverage baseline in .aidlc.json.
    recompute (Stage 2 still open): generated sections, module paths and an exact coverage_baseline match.
    Afterwards the record is frozen: only its structure is checked, and coverage_baseline may only be raised."""
    path = root / BASELINE_PATH
    if not path.is_file():
        return [f"{BASELINE_PATH} not found; run: id_registry.py baseline --write"]
    errs = []
    ok, msg = template_ok(path)
    if not ok:
        errs.append(f"{BASELINE_PATH}: template check failed: {msg}")
    text = path.read_text(encoding="utf-8")
    spans = gen_regions(text)
    if len(spans) != 2:
        return errs + [f"{BASELINE_PATH}: expected 2 GENERATED regions (sections 2 and 7.1); restore them from TPL-BASELINE"]
    facts, cov = (text[a:b] for a, b in spans)
    m = re.search(r"\| Baseline commit \| ([0-9a-f]{7,40}) ", facts)
    if not m:
        errs.append(f"{BASELINE_PATH}: section 2 has no baseline commit; run: id_registry.py baseline --write")
    elif recompute:
        region, e = baseline_facts_region(root, m.group(1))
        errs += [f"{BASELINE_PATH}: {x}" for x in e]
        if region and region.strip() != facts.strip():
            errs.append(f"{BASELINE_PATH}: section 2 is out of date or was edited by hand; run: id_registry.py baseline --write")
    if report:
        region, _, e = baseline_coverage_region(root, report)
        errs += e
        if region and region.strip() != cov.strip():
            errs.append(f"{BASELINE_PATH}: section 7.1 does not match {report}; run: id_registry.py baseline --write --coverage-report {report}")
    mods = [r for r in (rows_by_title(text, "Modules") or []) if r]
    seen = set()
    for r in mods:
        if not re.fullmatch(r"MOD-\d{2}", r[0]):
            errs.append(f"{BASELINE_PATH}: module ID '{r[0]}' must be MOD-##")
        elif r[0] in seen:
            errs.append(f"{BASELINE_PATH}: duplicate module ID {r[0]}")
        seen.add(r[0])
        if recompute and len(r) > 2 and not is_na(r[2]) and not (root / r[2].strip().strip("`")).exists():
            errs.append(f"{BASELINE_PATH}: {r[0]} repository path '{r[2]}' does not exist")
    for r in rows_by_title(text, "Open Questions") or []:
        if len(r) >= 4 and r[3].strip().upper() == "OPEN":
            errs.append(f"{BASELINE_PATH}: question {r[0]} is OPEN; the baseline cannot be approved")
    pcts = baseline_pcts(cov)
    cfg = load_config(root)
    if cfg.get("_invalid"):
        errs.append(f"{CONFIG_PATH} is not valid JSON")
    base = cfg.get("coverage_baseline")
    if base is None:
        errs.append(f"{CONFIG_PATH} has no coverage_baseline; set it from {BASELINE_PATH} section 7.1 "
                    '(e.g. "coverage_baseline": {"line": 61.2, "branch": 40.0, "function": 55.0})')
    elif not isinstance(base, dict):
        errs.append(f"{CONFIG_PATH}: coverage_baseline must be an object with line, branch and function")
    else:
        for k in ("line", "branch", "function"):
            want = pcts.get(k) if pcts.get(k) is not None else 0.0
            try:
                got = float(base.get(k, -1))
            except (TypeError, ValueError):
                got = -1
            if recompute and abs(got - want) > 1e-9:
                errs.append(f"{CONFIG_PATH}: coverage_baseline.{k} is {base.get(k)} but {BASELINE_PATH} 7.1 says "
                            f"{want:g} (use 0 when it was not measured)")
            elif not recompute and got < want - 1e-9:
                errs.append(f"{CONFIG_PATH}: coverage_baseline.{k} is {base.get(k)}, below the codebase baseline "
                            f"{want:g} ({BASELINE_PATH} 7.1); it may be raised, never lowered without a change request")
    return errs


def cmd_baseline(args, root):
    path = root / BASELINE_PATH
    if args.check:
        errs = baseline_record_errors(root, ("0", "2") not in verified_exits(root)[0], args.coverage_report)
        if project_type(root) != "LEGACY":
            errs.insert(0, f"Project type is {project_type(root) or 'not set'}; the codebase baseline is for legacy projects only")
        print(("PASS" if not errs else "FAIL") + f" codebase baseline {BASELINE_PATH}")
        for e in errs:
            print(f"  - {e}")
        return 0 if not errs else 1
    text = path.read_text(encoding="utf-8") if path.is_file() else None
    sha = args.commit
    if not sha and text:
        m = re.search(r"\| Baseline commit \| ([0-9a-f]{7,40}) ", text)
        sha = m.group(1) if m else None
    sha = sha or default_baseline_commit(root)
    if not sha:
        sys.exit("ERROR: no commit with code found; pass --commit <sha>")
    facts, errs = baseline_facts_region(root, sha)
    if errs:
        sys.exit("ERROR: " + "; ".join(errs))
    cov, pcts, errs = baseline_coverage_region(root, args.coverage_report)
    if errs:
        sys.exit("ERROR: " + "; ".join(errs))
    if text is not None and args.coverage_report is None:
        old = gen_regions(text)
        if len(old) == 2:
            cov = text[old[1][0]:old[1][1]]
    if not args.write:
        print(facts + "\n\n" + cov)
        return 0
    import datetime
    if text is None:
        if project_type(root) != "LEGACY":
            sys.exit(f"ERROR: Project type is {project_type(root) or 'not set'}; the codebase baseline is for legacy projects only")
        text = template_file("phase-0/TPL-BASELINE.md").read_text(encoding="utf-8")
        text = fill_header(text, root, preparer(args, root), datetime.date.today().isoformat())
        path.parent.mkdir(parents=True, exist_ok=True)
    new = replace_regions(text, [facts, cov])
    if new is None:
        sys.exit(f"ERROR: {BASELINE_PATH} must have exactly 2 GENERATED regions; restore them from TPL-BASELINE")
    path.write_text(new, encoding="utf-8")
    print(f"Wrote {BASELINE_PATH} (baseline commit {sha})")
    p = baseline_pcts(cov)
    print("Set in .aidlc.json: \"coverage_baseline\": {" + ", ".join(
        f'"{k}": {p.get(k) if p.get(k) is not None else 0}' for k in ("line", "branch", "function")) + "}")
    return 0


def initiation_errors(root):
    """Phase 0 Stage 1 (project initiation): docs/ structure, state and audit files, team roles, project type."""
    errs = []
    miss = [d for d in ("plan", "review", "specs", "test") if not (root / "docs" / d).is_dir()]
    if miss:
        errs.append("docs/ is missing the folder(s): " + ", ".join(miss) + " (Phase 0 step 1.2)")
    for rel in (STATE_PATH, AUDIT_PATH):
        ok, msg = template_ok(root / rel)
        if not ok:
            errs.append(f"{rel}: {msg}" + (" (Phase 0 step 1.1)" if msg == "file not found" else ""))
    roles = list((read_team(root) or {}).values())
    need = [r.title() for r in ("PROJECT LEADER", "TECH LEADER") if not any(r in x for x in roles)]
    if need and (root / STATE_PATH).is_file():
        errs.append(f"The Team table in {STATE_PATH} names no " + " and no ".join(need))
    pt = project_type(root)
    if (root / STATE_PATH).is_file() and pt not in ("SCRATCH", "LEGACY"):
        errs.append(f"Project type in {STATE_PATH} must be SCRATCH or LEGACY (found '{pt or 'nothing'}')")
    return errs


def phase0_record_errors(root, recompute):
    """Phase 0 records: project initiation (only while recomputing, i.e. on Phase 0 pull requests),
    and the codebase baseline for legacy projects. Generated sections are recomputed only while
    their stage is still open."""
    ok = verified_exits(root)[0]
    errs = initiation_errors(root) if recompute else []
    pt = project_type(root)
    if pt == "LEGACY" and ((root / BASELINE_PATH).is_file() or ("0", "2") in ok):
        errs += baseline_record_errors(root, recompute and ("0", "2") not in ok)
    elif pt == "SCRATCH" and (root / BASELINE_PATH).is_file():
        errs.append(f"{BASELINE_PATH} exists but Project type is SCRATCH")
    return errs


def current_position(root):
    """(phase, stage, problems) from AIDLC-STATE.md section 1. Phase 0 and a missing state file give (0, 1).
    The stage is the first number in 'Current stage' (Phase 1 and 2); Phase 3 ('Cycle <nn>') has no stage."""
    f = root / STATE_PATH
    if not f.is_file():
        return 0, 1, []
    vals = {r[0].strip().lower(): r[1].strip() for r in
            rows_by_title(f.read_text(encoding="utf-8"), "Current Position") or [] if len(r) >= 2}
    probs = []
    m = re.match(r"\s*(\d+)", vals.get("current phase", ""))
    if not m:
        probs.append(f"'Current phase' in {STATE_PATH} does not start with a phase number "
                     f"(found '{vals.get('current phase', '')}'); assuming Phase 0")
        return 0, 1, probs
    phase = int(m.group(1))
    stage = 1
    if phase in (1, 2):
        n = re.search(r"\d+", vals.get("current stage", ""))
        if n:
            stage = int(n.group(0))
        else:
            probs.append(f"'Current stage' in {STATE_PATH} has no stage number "
                         f"(found '{vals.get('current stage', '')}'); assuming Stage 1")
    return phase, stage, probs


def cmd_position(args, root):
    phase, stage, probs = current_position(root)
    for p in probs:
        print(f"ERROR: {p}", file=sys.stderr)
    print(f"{phase} {stage}")
    return 1 if probs else 0


def cmd_phase0(args, root):
    """Checks for pull requests before the ID registry exists (Phase 0)."""
    _, errs, warns = verified_exits(root)
    errs += phase0_record_errors(root, recompute=True)
    print(("PASS" if not errs else "FAIL") + " Phase 0 checks")
    for e in errs:
        print(f"  - {e}")
    for w in warns:
        print(f"  ! {w}")
    return 0 if not errs else 1


def cmd_check(args, root, reg_path):
    errors, warnings = [], []
    p2_stage = None
    if args.phase >= 2:
        p2_stage, args.stage = args.stage, 4
    code, rows, _ = read_registry(reg_path)
    team = read_team(root)
    if team is None:
        warnings.append("AIDLC-STATE.md not found; CRS owners not checked against the team")
    if not rows:
        print(f"FAIL {reg_path}\n  - no rows found in the Issued IDs table (columns must be: {' | '.join(COLS)})")
        return 1
    reg = {}
    # --- registry integrity ---
    for r in rows:
        i, ln = r["ID"], r["_line"]
        if i in reg:
            errors.append(f"Registry line {ln}: duplicate ID {i} (first on line {reg[i]['_line']})")
            continue
        reg[i] = r
        t = id_type(i)
        if t is None:
            errors.append(f"Registry line {ln}: '{i}' is not a valid ID format")
            continue
        if code and PAT[t].match(i).group(1) != code:
            errors.append(f"Registry line {ln}: {i} does not use project code {code}")
        if r["Type"] != t:
            errors.append(f"Registry line {ln}: {i} has Type '{r['Type']}', expected {t}")
        if not STATUS.match(r["Status"]):
            errors.append(f"Registry line {ln}: {i} has invalid Status '{r['Status']}'")
        if not re.match(r"^v\d+\.\d+$", r["Current version"]):
            errors.append(f"Registry line {ln}: {i} has invalid Current version '{r['Current version']}' (use vX.Y)")
        for col in COLS:
            if not r.get(col):
                errors.append(f"Registry line {ln}: {i} has an empty '{col}' cell")
    for i, r in reg.items():
        t, ln = id_type(i), r["_line"]
        if t is None:
            continue
        if t == "CRS":
            if not r["Parent"].startswith("N/A"):
                errors.append(f"Registry line {ln}: CRS {i} must have Parent 'N/A - top level'")
        else:
            ep_num = PAT[t].match(i).group(2)
            p = r["Parent"]
            if p not in reg or id_type(p) != "CRS":
                errors.append(f"Registry line {ln}: {i} parent '{p}' is not a registered CRS")
            elif PAT["CRS"].match(p).group(2) != ep_num:
                errors.append(f"Registry line {ln}: {i} carries CRS number {ep_num} but parent is {p}")
        own = r.get("CRS Owner", "")
        if t == "CRS":
            if own.startswith("N/A") or not own:
                if r["Status"] != "Dropped":
                    errors.append(f"Registry line {ln}: CRS {i} has no owner; the Project Leader sets it when issuing the CRS")
            elif team is not None and own.lower() not in team:
                errors.append(f"Registry line {ln}: CRS {i} owner '{own}' is not in the Team table of docs/AIDLC-STATE.md")
        elif t is not None and own != "N/A - CRS owner":
            errors.append(f"Registry line {ln}: {i} CRS Owner must be 'N/A - CRS owner' (set on CRSs only)")
        if not r["Related IDs"].startswith("N/A"):
            for part in [x.strip() for x in r["Related IDs"].split(";")]:
                m = RELATED.match(part)
                if not m:
                    errors.append(f"Registry line {ln}: {i} Related IDs '{part}' must be 'Split from|Merged into|Replaces|Replaced by <ID>'")
                elif m.group(2) not in reg:
                    errors.append(f"Registry line {ln}: {i} relates to unknown ID {m.group(2)}")

    live = {i for i, r in reg.items() if r["Status"] != "Dropped"}
    epics_dir, srs_dir = root / CRS_DIR, root / SRS_DIR
    ptype = project_type(root)

    # --- CRSs vs registry ---
    declared = {}
    for f in sorted(epics_dir.glob("*.md")) if epics_dir.is_dir() else []:
        eid = f.stem
        if eid not in reg or id_type(eid) != "CRS":
            errors.append(f"{f.relative_to(root)}: CRS file not registered as a CRS")
            continue
        ucs, steps, iss, qes = parse_epic(f)
        declared[eid] = (ucs, steps, iss, qes)
        for kind, ids in (("UC", ucs), ("IS", iss), ("QE", qes)):
            for x in ids:
                if x not in reg:
                    errors.append(f"{f.relative_to(root)}: {x} is used in the CRS but not registered")
                elif reg[x]["Parent"] != eid:
                    errors.append(f"{f.relative_to(root)}: {x} is registered under {reg[x]['Parent']}, not {eid}")
            for x, r in reg.items():
                if id_type(x) == kind and r["Parent"] == eid and x not in ids and r["Status"] != "Dropped":
                    errors.append(f"{f.relative_to(root)}: {x} is registered but missing from the CRS (mark it Dropped if removed)")
        if not (ucs - {x for x in ucs if x not in live}) and not (iss & live):
            errors.append(f"{f.relative_to(root)}: CRS has no use case and no other in-scope item")
        if not (qes & live):
            pass  # QE is optional (N/A - none allowed)
        if eid in reg and reg[eid]["Current version"] != "":
            ver = field(f.read_text(encoding="utf-8"), "Version")
            if ver and f"v{ver.lstrip('v')}" != reg[eid]["Current version"]:
                errors.append(f"{f.relative_to(root)}: document Version {ver} differs from registry {reg[eid]['Current version']}")
    for i in live:
        if id_type(i) == "CRS" and i not in declared:
            errors.append(f"Registry: CRS {i} has no file docs/specs/crs/{i}.md")

    # --- SRs (stage 2+) ---
    if args.stage >= 2:
        cited = defaultdict(set)
        sr_files = {f.stem: f for f in srs_dir.glob("*.md")} if srs_dir.is_dir() else {}
        all_steps = set().union(*(v[1] for v in declared.values())) if declared else set()
        for sid, f in sorted(sr_files.items()):
            rel = f.relative_to(root)
            if sid not in reg or id_type(sid) != "SR":
                errors.append(f"{rel}: SR file not registered as an SR")
                continue
            text = f.read_text(encoding="utf-8")
            parent = field(text, "Parent CRS")
            if parent != reg[sid]["Parent"]:
                errors.append(f"{rel}: Parent CRS '{parent}' differs from registry '{reg[sid]['Parent']}'")
            ver = field(text, "Version")
            if ver and f"v{ver.lstrip('v')}" != reg[sid]["Current version"]:
                errors.append(f"{rel}: document Version {ver} differs from registry {reg[sid]['Current version']}")
            src = field(text, "Source") or ""
            ids = ANY_ID.findall(src)
            if not ids:
                errors.append(f"{rel}: Source cites no UC step/flow, IS or QE ID")
            sr_content_checks(text, sid, rel, set(ids), reg[sid]["Status"], errors, warnings)
            check_change_type(text, rel, ptype, errors)
            for x in ids:
                ok = (x in all_steps) if STEP.match(x) else (x in reg and id_type(x) in ("IS", "QE"))
                if not ok:
                    errors.append(f"{rel}: Source cites {x}, which does not exist (or is not a step/flow, IS or QE)")
                elif x not in all_steps and reg[x]["Parent"] != reg[sid]["Parent"]:
                    warnings.append(f"{rel}: Source cites {x} from another CRS")
                if reg[sid]["Status"] != "Dropped":
                    cited[x].add(sid)
        for i in live:
            if id_type(i) == "SR" and i not in sr_files:
                errors.append(f"Registry: SR {i} has no file docs/specs/srs/{i}.md")
        # coverage
        for eid, (ucs, steps, iss, qes) in declared.items():
            if eid not in live:
                continue
            if not any(r["Parent"] == eid and id_type(i) == "SR" and i in live for i, r in reg.items()):
                errors.append(f"Coverage: CRS {eid} has no SR")
            for x in sorted(steps):
                uc = x.rsplit("-", 1)[0]
                if uc in live and not cited.get(x):
                    errors.append(f"Coverage: {x} is not covered by any SR")
            for x in sorted((iss | qes) & live):
                if not cited.get(x):
                    errors.append(f"Coverage: {x} is not covered by any SR")

    check_input_coverage(root, reg, errors, warnings)
    errors.extend(phase0_record_errors(root, recompute=False))
    _, verr, vwarn = verified_exits(root)
    errors.extend(verr); warnings.extend(vwarn)
    errors.extend(baseline_gate(root, max(args.stage, 1)) if p2_stage is None else [])

    if args.stage >= 3:
        check_design(root, reg, errors, warnings)
        adrs = check_adrs(root, reg, code, errors, warnings)
        if not adrs:
            warnings.append("Stage 3+: no ADR files found in docs/specs/design/adr/")

    if args.stage >= 4:
        region, tgaps = build_trace(root, reg)
        for e in trace_check(root, reg, region, tgaps):
            errors.append(f"Traceability: {e}")
        pf = root / PROGRESS_PATH
        if not pf.is_file():
            warnings.append(f"{PROGRESS_PATH} not generated yet; run: id_registry.py progress --write")
        else:
            import datetime
            m = re.search(r"\| As of \| (\d{4}-\d{2}-\d{2}) \|", pf.read_text(encoding="utf-8"))
            if m and (datetime.date.today() - datetime.date.fromisoformat(m.group(1))).days > 7:
                warnings.append(f"{PROGRESS_PATH} is more than 7 days old; regenerate it before the next status review")

    if p2_stage:
        errors.extend(phase_gate(root, args.phase, p2_stage))
        check_capacity(root, errors, warnings, required=p2_stage >= 2)
        if p2_stage >= 2:
            check_sizing(root, reg, errors, warnings, required=p2_stage >= 3)
        if p2_stage >= 3:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import planner
            planner.check_plan(root, reg, errors, warnings, required=True)

    counts = defaultdict(int)
    for i in reg:
        counts[(id_type(i) or "?", reg[i]["Status"] == "Dropped")] += 1
    summary = ", ".join(f"{t} {counts[(t, False)]}" + (f" (+{counts[(t, True)]} dropped)" if counts[(t, True)] else "")
                        for t in ("CRS", "UC", "IS", "QE", "SR") if counts[(t, False)] or counts[(t, True)])
    status = "PASS" if not errors else "FAIL"
    label = f"phase {args.phase} stage {p2_stage}" if p2_stage else f"stage {args.stage}"
    print(f"{status} ID registry and trace-back check ({label}) - {summary}")
    for e in errors:
        print(f"  - {e}")
    for w in warnings:
        print(f"  ! {w}")
    return 0 if not errors else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="Repository root (default: current directory)")
    ap.add_argument("--registry", help="Registry path (default: <root>/" + REGISTRY_PATH + ")")
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("next")
    n.add_argument("--type", required=True, choices=list(PAT) + ["ADR"])
    n.add_argument("--crs", dest="epic", metavar="NN", help="CRS number, e.g. 03 (required except for CRS)")
    n.add_argument("--code", help="Project code (default: read from registry title)")
    n.add_argument("--as", dest="as_", help="Your name as in AIDLC-STATE.md Team table (default: git config user.name)")
    o = sub.add_parser("owners", help="CRS-to-owner table with workload counts (Stage 1 approval trigger)")
    o.add_argument("--all", dest="approved_only", action="store_false",
                   help="Include CRSs that are not yet Approved")
    a = sub.add_parser("adrs", help="List architecture decisions from docs/specs/design/adr/")
    a.add_argument("--accepted", dest="accepted_only", action="store_true", help="Only ACCEPTED decisions")
    t = sub.add_parser("trace", help="Generate the traceability matrix (sections 2-6) from all sources")
    t.add_argument("--write", action="store_true", help=f"Create or update {TRACE_PATH}")
    t.add_argument("--check", action="store_true", help="Fail if the committed matrix is out of date or gaps lack actions")
    t.add_argument("--as", dest="as_", help="Your name (used as 'Prepared by' when creating the file)")
    g = sub.add_parser("progress", help="Generate the progress tracker (sections 3-9)")
    g.add_argument("--write", action="store_true", help=f"Create or update {PROGRESS_PATH}")
    g.add_argument("--today", help=argparse.SUPPRESS)
    g.add_argument("--as", dest="as_", help="Your name (used as 'Prepared by' when creating the file)")
    c = sub.add_parser("check")
    c.add_argument("--stage", type=int, default=2, choices=[1, 2, 3, 4])
    c.add_argument("--phase", type=int, default=1, choices=[1, 2],
                   help="1 (default): --stage is the Phase 1 stage. 2: --stage is the Phase 2 stage; all Phase 1 checks also run.")
    pl = sub.add_parser("plan", help="Generate the master plan (Phase 2 Stage 3); see scripts/planner.py")
    pl.add_argument("--write", action="store_true", help="Update the generated sections of docs/plan/MASTER-PLAN.md")
    pl.add_argument("--check", action="store_true", help="Fail on BLOCKING plan issues or out-of-date sections")
    pl.add_argument("--baseline", action="store_true", help="Freeze the APPROVED plan as docs/plan/baseline/MASTER-PLAN-v<version>.json")
    z = sub.add_parser("size", help="Generate effort and required skills per approved SR (Phase 2 Stage 2)")
    z.add_argument("--write", action="store_true", help=f"Update the generated sections of {SIZE_PATH}")
    z.add_argument("--check", action="store_true", help="Fail if sizing is out of date or invalid")
    k = sub.add_parser("capacity", help="Validate TEAM-CAPACITY.md and generate capacity per cycle (Phase 2 Stage 1)")
    k.add_argument("--write", action="store_true", help=f"Update sections 6-7 of {TEAM_PATH}")
    k.add_argument("--check", action="store_true", help="Fail if the capacity sections are out of date or settings are invalid")
    bl = sub.add_parser("baseline", help="Phase 0 Stage 2 (legacy): codebase baseline facts and coverage")
    bl.add_argument("--write", action="store_true", help=f"Create {BASELINE_PATH} or update sections 2 and 7.1")
    bl.add_argument("--check", action="store_true", help="Fail if the baseline is out of date, invalid or disagrees with .aidlc.json")
    bl.add_argument("--coverage-report", help="LCOV or Cobertura report from the unit tests at the baseline commit")
    bl.add_argument("--commit", help="Baseline commit (default: the one already recorded, else the last commit that changed code)")
    bl.add_argument("--as", dest="as_", help="Your name (used as 'Prepared by' when creating the file)")
    sub.add_parser("phase0", help="Phase 0 pull request checks (used by run_checks.sh before the ID registry exists)")
    sub.add_parser("position", help="Print '<phase> <stage>' from docs/AIDLC-STATE.md section 1 (used by run_checks.sh)")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    if args.cmd == "position":
        return cmd_position(args, root)
    if args.cmd == "baseline":
        return cmd_baseline(args, root)
    if args.cmd == "phase0":
        return cmd_phase0(args, root)
    reg_path = Path(args.registry) if args.registry else root / REGISTRY_PATH
    if not reg_path.is_file():
        print(f"ERROR: registry not found: {reg_path}")
        return 2
    if args.cmd == "next":
        return cmd_next(args, root, reg_path)
    if args.cmd == "owners":
        return cmd_owners(args, root, reg_path)
    if args.cmd == "adrs":
        return cmd_adrs(args, root, reg_path)
    if args.cmd == "trace":
        return cmd_trace(args, root, reg_path)
    if args.cmd == "progress":
        return cmd_progress(args, root, reg_path)
    if args.cmd == "capacity":
        return cmd_capacity(args, root, reg_path)
    if args.cmd == "size":
        return cmd_size(args, root, reg_path)
    if args.cmd == "plan":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import planner
        return planner.cmd_plan(args, root, reg_path)
    return cmd_check(args, root, reg_path)


if __name__ == "__main__":
    sys.exit(main())
