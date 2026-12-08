#!/usr/bin/env python3
"""AIDLC testing skill - helper scripts. Standard library only.

  test_tools.py strategy --init      create docs/test/TEST-STRATEGY.md from its template (draft)
  test_tools.py strategy --check     template + content rules (tools in the tech stack, org defaults kept, ...)
  test_tools.py strategy --status    is the strategy approved (gate T.1) and merged to dev?
  test_tools.py cases <SR ID> --init     create docs/test/cases/<SR ID>.md with coverage and skeleton cases
  test_tools.py cases <SR ID> --write    regenerate the coverage sections
  test_tools.py cases <SR ID> --check    coverage, categories, case rules, freshness, cases-before-code
  test_tools.py automate <SR ID> --suggest [--all]   suggest AUTOMATE / MANUAL / BOTH with reason codes
  test_tools.py automate <SR ID> --confirm           the SR's developer confirms the decisions
  test_tools.py scripts --sync-config           write tests/e2e/aidlc.config.json from the baselined strategy
  test_tools.py scripts --init WEB|API|DESKTOP   copy the ready-made helpers (Playwright / pytest / FlaUI)
  test_tools.py scripts <SR ID> --check          every AUTOMATE/BOTH case has its script; no stale or unsafe scripts
  test_tools.py run --new --scope <SR IDs> --purpose <P> --env <E>   start a test run (RUN.md with manual run sheet)
  test_tools.py run <RUN ID> --import <SYSTEM> --evidence-base <URL>  import result file + evidence manifest
  test_tools.py run <RUN ID> --write | --check                        regenerate / validate the run record
  test_tools.py run --hash <file>                                     SHA-256 of an evidence file (manual evidence)
  test_tools.py defect --draft <RUN ID> <TC ID>          draft a defect from a PRODUCT DEFECT in a run's triage
  test_tools.py defect <DEF ID> --confirm | --notified --channel C --target T --ref R | --fixed --fix F
                       | --close --run <RUN ID> | --reject --reason "..." | --check
  test_tools.py defect --register                        regenerate docs/test/DEFECT-REGISTER.md
  test_tools.py report sr <SR ID>                       generate docs/test/reports/<SR ID>-REPORT.md
  test_tools.py report summary --new [--scope <SR IDs>] start a test summary report (gate T.2: PL -> Client)
  test_tools.py report summary <REPORT ID> --write | --check | --status
  test_tools.py data <SR ID> --init      create docs/test/data/<SR ID>/ (DATA.md + a skeleton data set) and link the cases
  test_tools.py data <SR ID> --write     regenerate the field coverage section
  test_tools.py data <SR ID> --check     files parse, every case's data exists, field values covered, synthetic-only scan

Reuses the AIDLC workflow scripts (tools/aidlc/ in a project; ../../aidlc-workflow/scripts in the skill folders).
Exit code 0 = OK, 1 = problems found, 2 = usage error.
"""
import argparse
import shutil
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
for cand in (HERE.parent / "aidlc", HERE.parent.parent / "aidlc-workflow" / "scripts"):
    if (cand / "id_registry.py").is_file():
        sys.path.insert(0, str(cand))
        WORKFLOW = cand
        break
else:
    sys.exit("ERROR: AIDLC workflow scripts not found (expected tools/aidlc/ next to tools/aidlc-test/)")
import id_registry as R  # noqa: E402
import sr as S           # noqa: E402  (workflow Phase 3 helper: brief, fingerprint, Git helpers)

TEST_DIR = "docs/test"
STRATEGY_PATH = f"{TEST_DIR}/TEST-STRATEGY.md"
TEMPLATES = HERE / "templates" if (HERE / "templates").is_dir() else HERE.parent / "templates"
SYSTEM_TYPES = {"WEB", "API", "DESKTOP", "MOBILE", "DATABASE", "BATCH"}
LEVELS = ["SR FUNCTIONAL", "INTEGRATION", "END-TO-END", "REGRESSION", "PERFORMANCE", "SECURITY", "ACCESSIBILITY",
          "USER ACCEPTANCE"]
REASONS = {"A-REGRESSION", "A-DATA-DRIVEN", "A-API", "A-STABLE-UI", "A-CRITICAL", "M-VISUAL", "M-EXPLORATORY",
           "M-ONE-OFF", "M-NO-SANDBOX", "M-HARDWARE", "M-CAPTCHA-OTP", "M-UNSTABLE-UI"}
SEVERITIES = ["BLOCKER", "CRITICAL", "MAJOR", "MINOR"]
# criterion -> (kind, org default); 'min%' targets may only go up, 'max' counts may only go down
EXIT_DEFAULTS = {
    "Planned test cases executed": ("min%", 100.0),
    "Test cases of MUST SRs passed": ("min%", 100.0),
    "All test cases passed": ("min%", 95.0),
    "Acceptance criteria covered by at least one test case": ("min%", 100.0),
    "Open BLOCKER defects": ("max", 0),
    "Open CRITICAL defects": ("max", 0),
    "Open MAJOR defects": ("text", "Only with written acceptance by the Client"),
}
LABEL = re.compile(r"^\s*T\s*/\s*(.+?)\s*$", re.I)


def load_gates():
    """Merge this skill's gates into the workflow's gate model."""
    G = R.load_gates()
    own = json.loads((HERE / "gates.json").read_text(encoding="utf-8"))
    G["gates"].update(own["gates"])
    return G


def tables(text, heading_rx):
    """List of tables (each a list of row dicts) directly under the heading matching heading_rx."""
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
            out.append([])
            continue
        if set("".join(c)) <= set("-: "):
            continue
        out[-1].append(dict(zip(hdr, c)))
    return out


def rows(text, heading_rx, idx=0):
    t = tables(text, heading_rx)
    return t[idx] if len(t) > idx else []


def kv(text, heading_rx, idx=0):
    out = {}
    for tb in tables(text, heading_rx):
        if tb and "Field" in tb[0]:
            out.update({r["Field"]: r.get("Value", "") for r in tb})
    return out


def report(errors, warnings, ok=None):
    for e in errors:
        print(f"  ERROR   {e}")
    for w in warnings:
        print(f"  WARNING {w}")
    if not errors and ok:
        print(ok)
    return 1 if errors else 0


def template_check(path):
    r = subprocess.run([sys.executable, str(WORKFLOW / "check_template.py"), "--artifact", str(path),
                        "--templates", str(TEMPLATES)], capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def no_reason(v):
    return (v or "").strip().upper() in ("", "N/A", "N/A - NONE", "N/A - REASON")


def num(v):
    m = re.search(r"(\d+(?:\.\d+)?)", v or "")
    return float(m.group(1)) if m else None


# ------------------------------------------------------------------ strategy
def strategy_init(root):
    f = root / STRATEGY_PATH
    if f.is_file():
        return report([f"{STRATEGY_PATH} already exists; edit it (a new version after approval)"], [])
    st = (root / R.STATE_PATH).read_text(encoding="utf-8") if (root / R.STATE_PATH).is_file() else ""
    m = re.search(r"^# AIDLC State:\s*(.*?)\s*\(([A-Z][A-Z0-9]*)\)\s*$", st, re.M)
    name, code = (m.group(1), m.group(2)) if m else ("{{PROJECT_NAME}}", "{{CODE}}")
    t = (TEMPLATES / "TPL-TEST-STRATEGY.md").read_text(encoding="utf-8")
    who = subprocess.run(["git", "-C", str(root), "config", "user.name"], capture_output=True, text=True).stdout.strip()
    role = (R.read_team(root) or {}).get(who.lower(), "ROLE") if who else "ROLE"
    for k, v in {"PROJECT_NAME": name, "CODE": code, "X.Y": "0.1", "DRAFT / IN REVIEW / APPROVED": "DRAFT",
                 "YYYY-MM-DD": str(datetime.date.today()), "CHANGE": "Initial draft",
                 "NAME (ROLE)": f"{who or '{{NAME}}'} ({role})", "N/A - test strategy": "N/A - test strategy"}.items():
        t = t.replace("{{" + k + "}}", v)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(t, encoding="utf-8")
    print(f"Wrote {STRATEGY_PATH} (draft). Fill every {{{{...}}}}, then: test_tools.py strategy --check")
    return 0


def strategy_check(root):
    f = root / STRATEGY_PATH
    if not f.is_file():
        return report([f"{STRATEGY_PATH} not found; create it with: test_tools.py strategy --init"], [])
    t = f.read_text(encoding="utf-8")
    errs, warns = [], []
    ok, msg = template_check(f)
    if not ok:
        errs.append(msg)
    # readiness: design baseline merged
    if ("1", "3") not in R.merged_all(root):
        errs.append("Phase 1 Stage 3 (design) is not merged to dev; the test strategy depends on the approved architecture")
    # 2 test levels
    lv = {r.get("Test level"): r for r in rows(t, r"^##\s+2\.")}
    for L in LEVELS:
        r = lv.get(L)
        if r is None:
            errs.append(f"section 2: test level '{L}' is missing")
            continue
        v = r.get("In scope", "").upper()
        if L == "SR FUNCTIONAL" and v != "YES":
            errs.append("section 2: SR FUNCTIONAL must be YES")
        elif v not in ("YES", "NO", "LATER"):
            errs.append(f"section 2: {L} 'In scope' must be YES, NO or LATER")
        elif v in ("NO", "LATER") and no_reason(r.get("Notes")):
            errs.append(f"section 2: {L} is {v}; give the reason in Notes")
    # 3 systems and tools
    arch_f = root / R.DESIGN_DIR / "ARCHITECTURE.md"
    arch = arch_f.read_text(encoding="utf-8") if arch_f.is_file() else ""
    stack = {r.get("Technology", "").strip().lower(): r.get("Version", "") for r in rows(arch, r"^##\s+8\.")}
    comps = {r.get("Component ID") for r in rows(arch, r"^##\s+4\.")}
    sys_rows = rows(t, r"^##\s+3\.")
    if not sys_rows:
        errs.append("section 3: at least one system type with its automation tool is required")
    seen = set()
    for r in sys_rows:
        st_, tool = r.get("System type", "").upper(), r.get("Automation tool", "")
        if st_ not in SYSTEM_TYPES:
            errs.append(f"section 3: system type '{st_}' must be one of {', '.join(sorted(SYSTEM_TYPES))}")
        if st_ in seen:
            errs.append(f"section 3: system type {st_} listed twice")
        seen.add(st_)
        for c in [x.strip() for x in r.get("Components", "").split(";") if x.strip()]:
            if c not in comps:
                errs.append(f"section 3: component {c} is not in ARCHITECTURE.md section 4")
        if tool and tool.strip().lower() not in stack and not any(tool.strip().lower() in k for k in stack):
            errs.append(f"section 3: tool '{tool}' is not in ARCHITECTURE.md section 8 (technology stack); "
                        "add it through an architecture change first")
        if not r.get("Result file") or R.is_na(r.get("Result file", "N/A")):
            errs.append(f"section 3: {st_} needs a result file path (JUnit XML or equivalent) so results are computed")
    # 7 evidence
    ev = {r.get("Evidence type"): r for r in rows(t, r"^##\s+7\.", 0)}
    for e_type in ("SCREENSHOT", "VIDEO", "API REQUEST AND RESPONSE", "APPLICATION LOG", "NETWORK CAPTURE"):
        r = ev.get(e_type)
        if r is None:
            errs.append(f"section 7: evidence type {e_type} is missing"); continue
        cap = r.get("Capture", "").upper()
        if cap not in ("ALWAYS", "ON FAILURE", "NEVER"):
            errs.append(f"section 7: {e_type} capture must be ALWAYS, ON FAILURE or NEVER")
        if cap == "NEVER" and no_reason(r.get("Notes")):
            errs.append(f"section 7: {e_type} is NEVER captured; give the reason in Notes")
    if ev.get("SCREENSHOT", {}).get("Capture", "").upper() == "NEVER":
        errs.append("section 7: screenshots cannot be NEVER (at least ON FAILURE)")
    if ("WEB" in seen or "DESKTOP" in seen or "MOBILE" in seen) and ev.get("SCREENSHOT", {}).get("Capture", "").upper() not in ("ALWAYS", "ON FAILURE"):
        errs.append("section 7: UI systems need screenshots ALWAYS or ON FAILURE")
    if "API" in seen and ev.get("API REQUEST AND RESPONSE", {}).get("Capture", "").upper() == "NEVER":
        errs.append("section 7: API systems need API request and response evidence (ALWAYS or ON FAILURE)")
    pol = kv(t, r"^##\s+7\.")
    if "SHA-256" not in pol.get("Checksum", ""):
        errs.append("section 7: the Checksum row must stay 'SHA-256 ...' (org default)")
    # 8 reason codes
    codes = {r.get("Reason code"): r for r in rows(t, r"^##\s+8\.")}
    for c in REASONS:
        if c not in codes:
            errs.append(f"section 8: org reason code {c} was removed")
    for c, r in codes.items():
        if c not in REASONS and not re.match(r"^P-[A-Z0-9-]+$", c or ""):
            errs.append(f"section 8: project reason code '{c}' must start with P-")
        if r.get("Points to", "").upper() not in ("AUTOMATE", "MANUAL"):
            errs.append(f"section 8: {c} must point to AUTOMATE or MANUAL")
    # 9 severities
    sev = [r.get("Severity") for r in rows(t, r"^##\s+9\.", 0)]
    if sev != SEVERITIES:
        errs.append(f"section 9: severities must be exactly {' / '.join(SEVERITIES)} (org default)")
    dm = kv(t, r"^##\s+9\.")
    if not dm.get("Notify when", "").startswith("After the defect is confirmed"):
        errs.append("section 9: 'Notify when' must stay 'After the defect is confirmed by a person; never automatically'")
    # 10 exit criteria: never weaker than org defaults
    ex = {r.get("Criterion"): r.get("Target", "") for r in rows(t, r"^##\s+10\.")}
    for crit, (kind, dflt) in EXIT_DEFAULTS.items():
        if crit not in ex:
            errs.append(f"section 10: org exit criterion '{crit}' was removed"); continue
        v = ex[crit]
        if kind == "min%" and (num(v) is None or num(v) < dflt):
            errs.append(f"section 10: '{crit}' target {v} is weaker than the org default {dflt:g}%")
        if kind == "max" and (num(v) is None or num(v) > dflt):
            errs.append(f"section 10: '{crit}' target {v} is weaker than the org default {dflt}")
        if kind == "text" and v.strip() != dflt:
            warns.append(f"section 10: '{crit}' changed from the org default; make sure it is stricter")
    return report(errs, warns, f"{STRATEGY_PATH}: OK")


def verified_events(root, area, gate_id="T.1", path=None):
    """(approved review ID, merged sha, errors) for AUDIT rows with Phase / Stage 'T / <area>'."""
    path = path or STRATEGY_PATH
    G, team = load_gates(), R.read_team(root)
    R._GATES = G
    approved, merged, errs = None, None, []
    for r in R.audit_log(root):
        m = LABEL.match(r[2])
        if not m or m.group(1).lower() != area.lower():
            continue
        ev, where = r[3].lower(), f"{R.AUDIT_PATH} entry {r[0]}"
        if ev.startswith("approved"):
            rid = re.search(r"\b[A-Z][A-Z0-9]*-RV-\d{3}\b", r[6])
            if not rid:
                errs.append(f"{where}: 'Approved' must cite the review record ID"); continue
            gate, e = R.verify_review(root, rid.group(0), team)
            if e:
                errs += [f"{where}: {x}" for x in e]
            elif gate != gate_id:
                errs.append(f"{where}: review {rid.group(0)} is for gate {gate}, not {gate_id}")
            else:
                approved, merged = rid.group(0), None   # a new approval needs its own merge
        elif ev.startswith("merged to dev"):
            e, w = R.verify_merge(root, r[6])
            if e or w:
                errs += [f"{where}: {x}" for x in e + w]
            elif not approved:
                errs.append(f"{where}: merged without a verified approval before it")
            else:
                sha = re.search(r"\b([0-9a-f]{7,40})\b", r[6]).group(1)
                rc, _ = R.run_git(root, "cat-file", "-e", f"{sha}:{path}")
                if rc != 0:
                    errs.append(f"{where}: commit {sha} does not contain {path}")
                else:
                    merged = sha
    return approved, merged, errs


def strategy_status(root):
    approved, merged, errs = verified_events(root, "Strategy")
    f = root / STRATEGY_PATH
    if not f.is_file():
        return report(errs + [f"{STRATEGY_PATH} not found"], [])
    if not (approved and merged):
        return report(errs + ["test strategy is not baselined yet: it needs a review record for gate T.1 (approved by "
                              "the Project Leader), an 'Approved' row and a 'Merged to dev' row in AUDIT.md with "
                              "Phase / Stage 'T / Strategy'"], [])
    rc, base = R.run_git(root, "show", f"{merged}:{STRATEGY_PATH}")
    warns = []
    if base != f.read_text(encoding="utf-8"):
        warns.append(f"{STRATEGY_PATH} changed since its baseline ({merged}); the change needs a new version "
                     "approved by the Project Leader before test cases use it")
    ver = R.field(base, "Version") or "?"
    return report(errs, warns, f"Test strategy v{ver} baselined: approved {approved}, merged {merged}")


# ------------------------------------------------------------------ SR test cases
CASES_DIR = f"{TEST_DIR}/cases"
CATEGORIES = ["POSITIVE", "NEGATIVE", "BOUNDARY", "EXCEPTION", "AUTHORISATION", "NON-FUNCTIONAL"]
AC_TO_CAT = {"POSITIVE": {"POSITIVE"}, "NEGATIVE": {"NEGATIVE", "EXCEPTION", "AUTHORISATION"},
             "BOUNDARY": {"BOUNDARY"}}
PRIO = {"MUST": "HIGH", "SHOULD": "MEDIUM", "COULD": "LOW"}


def baselined_strategy(root):
    """(version, sha, text) of the baselined test strategy, or None."""
    approved, merged, _ = verified_events(root, "Strategy")
    if not (approved and merged):
        return None
    rc, txt = R.run_git(root, "show", f"{merged}:{STRATEGY_PATH}")
    return (R.field(txt, "Version") or "?", merged, txt) if rc == 0 else None


def sr_text(root, sid):
    f = root / R.SRS_DIR / f"{sid}.md"
    return f.read_text(encoding="utf-8") if f.is_file() else None


def coverage_items(root, sid):
    """([(item, kind, text)], {ac: type}, sr summary)."""
    st = sr_text(root, sid)
    summ = {r[0]: r[1] for r in R.section_rows(st, 1) if len(r) >= 2}
    items, ac_type = [], {}
    for r in R.section_rows(st, 10):
        if len(r) >= 3 and r[0].startswith(sid + "-AC"):
            items.append((r[0], "AC", f"{r[2]}: given {r[3]} when {r[4]} then {r[5]}" if len(r) >= 6 else r[1]))
            ac_type[r[0]] = r[2].upper()
    for n, kind in ((6, "BEHAVIOUR"), (7, "ERROR"), (9, "VALIDATION")):
        for r in R.section_rows(st, n):
            if r and re.match(r"^(B|ER|VR)\d+$", r[0]):
                items.append((r[0], kind, r[1] if n != 7 else f"{r[1]} -> {r[2]}"))
    _, _, brief_err = None, None, None
    epic = root / R.CRS_DIR / f"{summ.get('Parent CRS', '')}.md"
    et = epic.read_text(encoding="utf-8") if epic.is_file() else ""
    for s in [x.strip() for x in summ.get("Source", "").split(";") if x.strip() and not R.is_na(x)]:
        txt = "N/A - see the CRS"
        m = re.match(r"^(.*-UC\d{2})-([SAE]\d+)$", s)
        if m:
            body = S.heading_text(et, rf"^####\s+{re.escape(m.group(1))}:")
            for _, hdr, rws in S.all_tables(body):
                for r in rws:
                    if r.get("Step") == m.group(2):
                        txt = r.get("Action", txt)
                    elif r.get("Flow ID", "").split(" ")[0] == m.group(2):
                        txt = f"if {r.get('Condition')} then {r.get('Result')}"
        items.append((s, "SOURCE STEP", txt))
    for r in R.section_rows(st, 8):
        if len(r) >= 5 and not R.is_na(r[0]) and r[1].upper() in ("IN", "IN-OUT") and not R.is_na(r[4]):
            items.append((f"DATA:{r[0]}", "DATA FIELD", f"{r[2]}, required {r[3]}, {r[4]} (valid {r[5] if len(r) > 5 else '?'}, "
                                                          f"invalid {r[6] if len(r) > 6 else '?'})"))
    return items, ac_type, summ


def required_categories(items, summ):
    """{category: (required bool, reason if not required)}."""
    nf = summ.get("Type", "").upper().startswith("NON")
    kinds = {k for _, k, _ in items}
    has_exc = "ERROR" in kinds or any(i.split("-")[-1].startswith("E") for i, k, _ in items if k == "SOURCE STEP")
    out = {}
    for c in CATEGORIES:
        if nf:
            out[c] = (c == "NON-FUNCTIONAL", "N/A - non-functional SR" if c != "NON-FUNCTIONAL" else "")
        elif c == "NON-FUNCTIONAL":
            out[c] = (False, "N/A - functional SR")
        elif c == "BOUNDARY":
            out[c] = (any(k == "DATA FIELD" for _, k, _ in items), "N/A - no input data with constraints")
        elif c == "EXCEPTION":
            out[c] = (has_exc, "N/A - no error or exception flow in the SR")
        else:
            out[c] = (True, "")
    return out


def parse_cases(text):
    """[{id, title, f: {field: value}, steps: [row dicts], line}] from section 4."""
    out, cur = [], None
    sec = text[text.find("## 4. Test Cases"):text.find("## 5. Category Exemptions")] if "## 4. Test Cases" in text else ""
    for line in sec.splitlines():
        m = re.match(r"^###\s+(\S+):\s*(.*)$", line.strip())
        if m:
            cur = {"id": m.group(1), "title": m.group(2), "f": {}, "steps": []}
            out.append(cur)
            continue
        if cur is None or not line.strip().startswith("|"):
            continue
        c = R.cells(line)
        if set("".join(c)) <= set("-: ") or c[0] in ("Field", "Step"):
            continue
        if len(c) == 2:
            cur["f"][c[0]] = c[1]
        elif len(c) >= 4:
            cur["steps"].append({"Step": c[0], "Action": c[1], "Expected result": c[2], "Evidence": c[3]})
    return out


def split_ids(v):
    return [x.strip() for x in (v or "").split(";") if x.strip() and not R.is_na(x.strip())]


def exec_decision(v):
    """(AUTOMATE / MANUAL / BOTH / PENDING / INVALID, [codes]) from an Execution value."""
    v = (v or "").strip()
    if v.startswith("PENDING"):
        return "PENDING", []
    m = re.match(r"^(AUTOMATE|MANUAL|BOTH)\s*\(([^)]*)\)\s*$", v)
    if not m:
        return "INVALID", []
    return m.group(1), [c.strip() for c in m.group(2).split(";") if c.strip()]


def decisions_hash(cases):
    s = "|".join(f"{c['id']}={c['f'].get('Execution', '')}" for c in cases if c["f"].get("Status", "").upper() == "ACTIVE")
    return hashlib.sha256(s.encode()).hexdigest()[:8]


def cases_region(root, sid, text):
    items, ac_type, summ = coverage_items(root, sid)
    active = [c for c in parse_cases(text) if c["f"].get("Status", "").upper() == "ACTIVE"]
    by_item = {i: [c["id"] for c in active if i in split_ids(c["f"].get("Covers"))] for i, _, _ in items}
    cov = S.table(["Item", "Kind", "Source text", "Covered by"],
                  [[i, k, (tx or "").replace("|", "/")[:160], "; ".join(by_item[i]) or "NOT COVERED"] for i, k, tx in items])
    req = required_categories(items, summ)
    ex = {r.get("Category", "").upper(): r.get("Reason", "") for r in rows(text, r"^##\s+5\.") if not R.is_na(r.get("Category", "N/A"))}
    crow = []
    for c in CATEGORIES:
        ids = [x["id"] for x in active if x["f"].get("Category", "").upper() == c]
        need, why = req[c]
        if ids:
            status = "COVERED"
        elif not need:
            status = why
        elif c in ex:
            status = f"N/A - exempted: {ex[c]}"
        else:
            status = "NOT COVERED"
        crow.append([c, "YES" if need else "NO", "; ".join(ids) or "N/A", status])
    split = []
    for e in ("AUTOMATE", "MANUAL", "BOTH", "PENDING"):
        ids = [x["id"] for x in active if exec_decision(x["f"].get("Execution", ""))[0] == e]
        split.append([e, "; ".join(ids) or "N/A", len(ids)])
    return S.gen("## 2. Coverage\n" + cov + "\n\n## 3. Category Coverage\n" + S.table(
        ["Category", "Required", "Test cases", "Status"], crow) + "\n\n" + S.table(["Execution", "Test cases", "Count"], split))


def cases_init(root, sid):
    f = root / CASES_DIR / f"{sid}.md"
    if f.is_file():
        return report([f"{f.relative_to(root)} already exists"], [])
    code, reg = S.registry(root)
    if sid not in reg:
        return report([f"{sid} is not in the ID registry"], [])
    base = baselined_strategy(root)
    errs = []
    if not base:
        errs.append("the test strategy is not baselined (test_tools.py strategy --status)")
    if not (reg[sid]["Status"] == "Approved" or reg[sid]["Status"].startswith("Changed")):
        errs.append(f"{sid} is not approved (registry status {reg[sid]['Status']})")
    _, fp, berrs = S.build_brief(root, sid)
    errs += berrs
    if errs:
        return report(errs, [])
    items, ac_type, summ = coverage_items(root, sid)
    systems = [r.get("System type", "").upper() for r in rows(base[2], r"^##\s+3\.")]
    ids, _ = S.sr_design(root, sid)
    sys_guess = next((s for s in ("WEB", "MOBILE", "DESKTOP") if s in systems), None) if any("-SCR-" in i for i in ids) else None
    sys_guess = sys_guess or ("API" if "API" in systems and any("-API-" in i for i in ids) else None)
    mp = (root / "docs/plan/MASTER-PLAN.md")
    eff = {}
    if mp.is_file():
        mpt = mp.read_text(encoding="utf-8")
        for r in R.rows_by_title(mpt, "Schedule") or []:
            if len(r) >= 3:
                eff[r[0]] = r[2].upper()
        for r in R.rows_by_title(mpt, "Effective Priorities") or []:
            if len(r) >= 5:
                eff[r[0]] = r[4].upper()
    prio = PRIO.get(eff.get(sid, ""), "{{HIGH / MEDIUM / LOW}}")
    st = sr_text(root, sid)
    acs = {r[0]: r for r in R.section_rows(st, 10) if r and r[0].startswith(sid + "-AC")}
    impl_src = {r[0]: r[2] for r in R.section_rows(st, 6) if len(r) >= 3 and re.match(r"^B\d+$", r[0])}
    src_steps = [i for i, k, _ in items if k == "SOURCE STEP"]
    flows = [s for s in src_steps if re.search(r"-[AE]\d+$", s)]
    plans = []
    for ac, r in acs.items():
        cov = [ac] + split_ids(r[1])
        typ = ac_type.get(ac)
        cat = "BOUNDARY" if typ == "BOUNDARY" else "POSITIVE" if typ != "NEGATIVE" else \
            ("EXCEPTION" if any(x.startswith("ER") for x in cov) else "NEGATIVE")
        cov += [impl_src[b] for b in cov if b in impl_src and impl_src[b] in src_steps and impl_src[b] not in cov]
        if cat == "EXCEPTION":
            cov += [f for f in flows if f not in cov]
        then = r[5] if len(r) > 5 else ""
        plans.append((f"{ac.split('-')[-1]} - {then[:70]}".strip(" -"), cat, cov))
    covered = {x for _, _, c in plans for x in c}
    for i, k, tx in items:
        if k == "VALIDATION" and not any(i in c and cat == "NEGATIVE" for _, cat, c in plans):
            plans.append((f"Rule {i} violated: {tx[:60]}", "NEGATIVE", [i]))
        elif k == "ERROR" and i not in covered:
            plans.append((f"Error {i}: {tx[:60]}", "EXCEPTION", [i] + [f for f in flows if f not in covered]))
        elif k == "DATA FIELD":
            plans.append((f"Boundaries and invalid values of {i[5:]}", "BOUNDARY", [i]))
    covered = {x for _, _, c in plans for x in c}
    for s in src_steps:
        if s not in covered:
            plans.append((f"Use case step {s.split('-')[-1]}", "POSITIVE" if not re.search(r"-[AE]\d+$", s) else "EXCEPTION", [s]))
    if not summ.get("Type", "").upper().startswith("NON"):
        plans.append(("Access by an unauthenticated or wrong user", "AUTHORISATION",
                      [next(iter(impl_src), next(iter(acs), "{{ITEM_IDS}}"))]))
    plans = [(ti, ca, "; ".join(dict.fromkeys(co))) for ti, ca, co in plans]
    blocks = []
    for n, (title, cat, cov) in enumerate(plans, 1):
        tc = f"{sid}-TC{n:02d}"
        blocks.append("\n".join([
            f"### {tc}: {title}", "| Field | Value |", "|-------|-------|", f"| Category | {cat} |", f"| Covers | {cov} |",
            f"| System type | {sys_guess or '{{' + ' / '.join(systems) + '}}'} |", f"| Priority | {prio} |",
            "| Preconditions | {{STATE_BEFORE_THE_TEST or N/A - none}} |", "| Test data | PENDING - Part 3 |",
            "| Execution | PENDING - Part 4 |", "| Status | ACTIVE |", "",
            "| Step | Action | Expected result | Evidence |", "|------|--------|-----------------|----------|",
            "| 1 | {{ACTION_WITH_VALUES}} | {{EXPECTED_RESULT [SOURCE_ID]}} | {{REQUIRED / OPTIONAL}} |"]))
    tpl = (TEMPLATES / "TPL-TESTCASES.md").read_text(encoding="utf-8")
    who = subprocess.run(["git", "-C", str(root), "config", "user.name"], capture_output=True, text=True).stdout.strip()
    role = (R.read_team(root) or {}).get(who.lower(), "ROLE") if who else "ROLE"
    vals = {"SR_ID": sid, "SR_TITLE": reg[sid]["Title"], "FINGERPRINT of the approved SR and design slice": fp,
            "TEST-STRATEGY vX.Y": f"TEST-STRATEGY v{base[0]}", "DRAFT / READY FOR REVIEW / REVIEWED": "DRAFT",
            "NAME (ROLE)": f"{who or '{{NAME}}'} ({role})", "NAMES (ROLES) or N/A - not reviewed yet": "N/A - not reviewed yet",
            "NAME (DEVELOPER) - YYYY-MM-DD or N/A - not confirmed yet": "N/A - not confirmed yet",
            "YYYY-MM-DD": str(datetime.date.today()), "CHANGE": "Initial draft", "CR_ID or N/A - test cases": "N/A - test cases"}
    for k, v in vals.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    tpl = tpl.replace("| SR version | {{X.Y}} |", f"| SR version | {summ.get('Version', reg[sid]['Current version'])} |")
    tpl = tpl.replace("{{X.Y}}", "0.1")
    a_, b_ = tpl.index("<!-- repeat -->"), tpl.index("<!-- /repeat -->") + len("<!-- /repeat -->")
    tpl = tpl[:a_] + "\n\n".join(blocks) + tpl[b_:]
    tpl = S.set_rows(tpl, r"^##\s+5\.", [["N/A - none", "N/A"]])
    tpl = S.set_rows(tpl, r"^##\s+6\.", [["1", "N/A - none", "N/A", "N/A", "N/A"]])
    tpl = R.replace_regions(tpl, [cases_region(root, sid, tpl)])
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(tpl, encoding="utf-8")
    print(f"Wrote {f.relative_to(root)} with {len(blocks)} skeleton test cases from {len(items)} coverage items. "
          "Draft the steps with the AI from the brief (never from the code), add cases for more coverage, then --write and --check.")
    return 0


def cases_before_code(root, sid):
    """Same-developer safeguard: on the SR's feature branch, the test cases must be committed before any code."""
    br = S.current_branch(root)
    if S.branch_sr(br) != sid:
        return [], []
    d = S.dev_ref(root)
    base = S.git(root, "merge-base", d, "HEAD") if d else None
    if not base:
        return [], ["cannot find where the branch left dev; cases-before-code not checked"]
    revs = (S.git(root, "rev-list", "--reverse", "--no-merges", f"{base}..HEAD") or "").split()
    rel = f"{CASES_DIR}/{sid}.md"
    first_case = first_code = None
    for i, c in enumerate(revs):
        files = (S.git(root, "show", "--name-only", "--format=", c) or "").splitlines()
        if first_case is None and rel in files:
            first_case = i
        if first_code is None and any(f and not f.startswith(("docs/", ".aidlc", "tools/aidlc")) for f in files):
            first_code = i
    if first_code is not None and (first_case is None or first_case > first_code):
        return [f"code was committed ({revs[first_code][:7]}) before the test cases {rel}: test cases must be written "
                "from the approved SR and committed before the first code change"], []
    return [], []


def cases_check(root, sid, write=False):
    f = root / CASES_DIR / f"{sid}.md"
    if not f.is_file():
        return report([f"{CASES_DIR}/{sid}.md not found; create it with: test_tools.py cases {sid} --init"], [])
    text = f.read_text(encoding="utf-8")
    region = cases_region(root, sid, text)
    if write:
        new = R.replace_regions(text, [region])
        if new is None:
            return report([f"{f.relative_to(root)}: GENERATED markers missing or altered"], [])
        f.write_text(new, encoding="utf-8")
        text = new
        print(f"Updated sections 2-3 of {f.relative_to(root)}")
    errs, warns = [], []
    ok, msg = template_check(f)
    if not ok:
        errs.append(msg)
    spans = R.gen_regions(text)
    if not spans or text[spans[0][0]:spans[0][1]] != region:
        errs.append("sections 2-3 are out of date; run: test_tools.py cases " + sid + " --write")
    base = baselined_strategy(root)
    if not base:
        errs.append("the test strategy is not baselined")
    _, fp, berrs = S.build_brief(root, sid)
    errs += berrs
    dc = {r.get("Field"): r.get("Value") for r in rows(text, r"^##\s+1\.")}
    if fp and dc.get("Source fingerprint") != fp:
        errs.append(f"the SR or its design changed since these cases were written (fingerprint {dc.get('Source fingerprint')} "
                    f"-> {fp}); review the cases against the change, then update the fingerprint and version")
    if base and dc.get("Test strategy") != f"TEST-STRATEGY v{base[0]}":
        warns.append(f"cases refer to {dc.get('Test strategy')}; the baselined strategy is v{base[0]}")
    items, ac_type, summ = coverage_items(root, sid)
    known = {i for i, _, _ in items}
    systems = {r.get("System type", "").upper() for r in rows(base[2], r"^##\s+3\.")} if base else set()
    cases = parse_cases(text)
    seen, nums = set(), []
    for c in cases:
        cid, F = c["id"], c["f"]
        m = re.match(rf"^{re.escape(sid)}-TC(\d{{2,}})$", cid)
        if not m:
            errs.append(f"test case ID '{cid}' must be {sid}-TC##"); continue
        if cid in seen:
            errs.append(f"{cid} is used twice")
        seen.add(cid); nums.append(int(m.group(1)))
        cat = F.get("Category", "").upper()
        if cat not in CATEGORIES:
            errs.append(f"{cid}: category '{cat}' must be one of {', '.join(CATEGORIES)}")
        cov = split_ids(F.get("Covers"))
        if not cov:
            errs.append(f"{cid}: Covers is empty")
        for i in cov:
            if i not in known:
                errs.append(f"{cid}: covers '{i}', which is not an item of {sid} (section 2)")
        for i in cov:
            if ac_type.get(i) and cat in CATEGORIES and cat not in AC_TO_CAT.get(ac_type[i], {cat}) | {"BOUNDARY"} \
                    and ac_type[i] != "POSITIVE":
                warns.append(f"{cid}: covers {ac_type[i]} criterion {i} but is a {cat} case")
        if systems and F.get("System type", "").upper() not in systems:
            errs.append(f"{cid}: system type '{F.get('System type')}' is not in the test strategy (section 3)")
        td = F.get("Test data", "")
        if not R.is_na(td) and "{{" not in td and not td.startswith("PENDING - Part 3"):
            for x in split_ids(td):
                if not re.match(rf"^{re.escape(sid)}-TD\d{{2}}$", x):
                    errs.append(f"{cid}: test data '{x}' must be {sid}-TD##")
        dec, codes = exec_decision(F.get("Execution", ""))
        if dec == "INVALID":
            errs.append(f"{cid}: Execution must be 'PENDING - Part 4' or e.g. 'AUTOMATE (A-API; A-CRITICAL)'")
        elif dec != "PENDING" and F.get("Status", "").upper() == "ACTIVE":
            points = {c: r.get("Points to", "").upper() for c, r in strategy_codes(base[2]).items()} if base else {}
            unknown = [c for c in codes if c not in points]
            if unknown:
                errs.append(f"{cid}: reason code(s) {', '.join(unknown)} are not in TEST-STRATEGY section 8")
            kinds = {points.get(c) for c in codes if c in points}
            need = {"AUTOMATE": {"AUTOMATE"}, "MANUAL": {"MANUAL"}, "BOTH": {"AUTOMATE", "MANUAL"}}[dec]
            if not need <= kinds:
                errs.append(f"{cid}: {dec} needs at least one reason code pointing to "
                            + " and one to ".join(sorted(need)))
        if F.get("Status", "").upper() not in ("ACTIVE", "RETIRED"):
            errs.append(f"{cid}: Status must be ACTIVE or RETIRED")
        if not c["steps"]:
            errs.append(f"{cid}: has no steps")
        for s in c["steps"]:
            er = s.get("Expected result", "")
            if "{{" in er or "{{" in s.get("Action", ""):
                continue  # placeholders reported by the template check
            if not re.search(r"\[[^\]]+\]", er):
                errs.append(f"{cid} step {s.get('Step')}: the expected result must cite its source in brackets, e.g. [B1]")
            if R.VAGUE.search(re.sub(r"\[[^\]]*\]", "", er)) and not re.search(r"\d", re.sub(r"\[[^\]]*\]", "", er)):
                warns.append(f"{cid} step {s.get('Step')}: vague expected result '{er[:60]}'; use a concrete value")
            if s.get("Evidence", "").upper() not in ("REQUIRED", "OPTIONAL"):
                errs.append(f"{cid} step {s.get('Step')}: Evidence must be REQUIRED or OPTIONAL")
    if nums and sorted(nums) != list(range(1, max(nums) + 1)):
        warns.append("test case numbers have gaps; IDs are permanent, so retire cases instead of deleting them")
    for r in [x for x in region.splitlines() if "NOT COVERED" in x]:
        errs.append("not covered: " + R.cells(r)[0] + " (" + (R.cells(r)[1] if len(R.cells(r)) > 1 else "") + ")")
    q = [r for r in rows(text, r"^##\s+6\.") if r.get("Status", "").upper() == "OPEN"]
    if q and dc.get("Status", "").upper() != "DRAFT":
        errs.append(f"{len(q)} open question(s): the test cases cannot be {dc.get('Status')} until they are answered")
    if dc.get("Status", "").upper() != "DRAFT":
        pend = [c["id"] for c in cases if c["f"].get("Status", "").upper() == "ACTIVE"
                and exec_decision(c["f"].get("Execution", ""))[0] == "PENDING"]
        if pend:
            errs.append(f"automate-or-manual not decided for {', '.join(pend)} (Part 4: test_tools.py automate {sid} --suggest)")
        conf = dc.get("Automation decision confirmed by", "")
        mconf = re.match(r"^(.+?) \(DEVELOPER\) - (\d{4}-\d{2}-\d{2}) - ([0-9a-f]{8})$", conf or "")
        if not mconf:
            errs.append(f"the automate-or-manual decisions are not confirmed by the developer (test_tools.py automate {sid} --confirm)")
        elif mconf.group(1).lower() != R.strip_role(dc.get("Prepared by", "")).lower():
            errs.append("the automate-or-manual decisions must be confirmed by the SR's developer (Prepared by)")
        elif mconf.group(3) != decisions_hash(cases):
            errs.append(f"Execution values changed after they were confirmed; re-confirm (test_tools.py automate {sid} --confirm)")
    if dc.get("Status", "").upper() == "REVIEWED":
        team = R.read_team(root) or {}
        author = R.strip_role(dc.get("Prepared by", "")).lower()
        names = [R.strip_role(x).strip() for x in re.split(r"[;,]", dc.get("Reviewed by", "")) if x.strip() and not R.is_na(x)]
        if not any(team.get(n.lower()) == "TECH LEADER" for n in names):
            errs.append("Status REVIEWED needs the Tech Leader (as named in the Team table) in 'Reviewed by'")
        if not any(n.lower() != author and n.lower() in team and team.get(n.lower()) != "TECH LEADER" for n in names) \
                and not any(n.lower() != author and team.get(n.lower()) == "TECH LEADER" for n in names[1:]):
            errs.append("Status REVIEWED needs a peer reviewer other than the author in 'Reviewed by'")
        if any(n.lower() not in team for n in names):
            errs.append("'Reviewed by' names must match the Team table of docs/AIDLC-STATE.md")
    e, w = cases_before_code(root, sid)
    errs += e; warns += w
    return report(errs, warns, f"{CASES_DIR}/{sid}.md: OK ({len([c for c in cases if c['f'].get('Status','').upper()=='ACTIVE'])} active test cases)")


# ------------------------------------------------------------------ automate or manual
HARD_MANUAL = {"M-VISUAL": r"\b(look|layout|colou?r|font|align|visual|appearance|readab)", "M-CAPTCHA-OTP": r"\b(captcha|otp|one[- ]time)",
               "M-HARDWARE": r"\b(print|scan|barcode|camera|device|usb|bluetooth)"}


def strategy_codes(stext):
    return {r.get("Reason code"): r for r in rows(stext, r"^##\s+8\.")}


def suggest(root, sid, case, base_text, data_sets, ui_text):
    """(decision, [codes]) for one test case from fixed rules."""
    F = case["f"]
    sys_t = F.get("System type", "").upper()
    codes, manual = [], []
    blob = " ".join(s.get("Action", "") + " " + s.get("Expected result", "") for s in case["steps"]).lower()
    for code, rx in HARD_MANUAL.items():
        if re.search(rx, blob):
            manual.append(code)
    levels = {r.get("Test level"): r.get("In scope", "").upper() for r in rows(base_text, r"^##\s+2\.")}
    if levels.get("REGRESSION") == "YES":
        codes.append("A-REGRESSION")
    if sys_t in ("API", "DATABASE", "BATCH"):
        codes.append("A-API")
    if F.get("Priority", "").upper() == "HIGH":
        codes.append("A-CRITICAL")
    tds = split_ids(F.get("Test data"))
    if any(len(data_sets.get(x, {}).get("inputs", [])) >= 3 for x in tds):
        codes.append("A-DATA-DRIVEN")
    if sys_t in ("WEB", "MOBILE", "DESKTOP"):
        ids, _ = S.sr_design(root, sid)
        scr = [i for i in ids if "-SCR-" in i]
        rows_ = [r for r in rows(ui_text, r"^##\s+4\.") if r.get("Screen ID") in scr]
        pending = [r["Screen ID"] for r in rows_ if "pending" in r.get("Detailed design", "").lower()]
        test_ids = bool(re.search(r"test[ -]?id", S.heading_text(ui_text, r"^##\s+2\."), re.I))
        if pending:
            manual.append("M-UNSTABLE-UI")
        elif test_ids:
            codes.append("A-STABLE-UI")
    autos = [c for c in codes if c.startswith("A-")]
    if "M-UNSTABLE-UI" in manual and not [m for m in manual if m != "M-UNSTABLE-UI"]:
        return "MANUAL", manual
    if manual and autos:
        return ("BOTH" if "M-VISUAL" in manual else "MANUAL"), (autos + manual if "M-VISUAL" in manual else manual)
    if manual:
        return "MANUAL", manual
    if autos:
        return "AUTOMATE", autos
    return "MANUAL", ["M-ONE-OFF"]


def automate(root, sid, mode, all_=False):
    cf = root / CASES_DIR / f"{sid}.md"
    if not cf.is_file():
        return report([f"{CASES_DIR}/{sid}.md not found (Part 2)"], [])
    text = cf.read_text(encoding="utf-8")
    base = baselined_strategy(root)
    if not base:
        return report(["the test strategy is not baselined"], [])
    cases = parse_cases(text)
    if mode == "confirm":
        dc = {r.get("Field"): r.get("Value") for r in rows(text, r"^##\s+1\.")}
        who = subprocess.run(["git", "-C", str(root), "config", "user.name"], capture_output=True, text=True).stdout.strip()
        if who.lower() != R.strip_role(dc.get("Prepared by", "")).lower():
            return report([f"only the SR's developer ({R.strip_role(dc.get('Prepared by', ''))}) confirms the decisions; "
                           f"your git user.name is '{who}'"], [])
        if (R.read_team(root) or {}).get(who.lower()) != "DEVELOPER":
            return report([f"{who} is not a DEVELOPER in the Team table"], [])
        pend = [c["id"] for c in cases if c["f"].get("Status", "").upper() == "ACTIVE"
                and exec_decision(c["f"].get("Execution", ""))[0] in ("PENDING", "INVALID")]
        if pend:
            return report([f"decide first: {', '.join(pend)}"], [])
        stamp = f"{who} (DEVELOPER) - {datetime.date.today()} - {decisions_hash(cases)}"
        cf.write_text(S.set_field(text, "Automation decision confirmed by", stamp), encoding="utf-8")
        print(f"Confirmed: {stamp}")
        return cases_check(root, sid, write=True)
    ddir = root / DATA_DIR / sid
    data_sets = {}
    for f in ddir.glob(f"{sid}-TD*.*") if ddir.is_dir() else []:
        d, _ = load_data_set(f)
        if d:
            data_sets[f.stem] = d
    uif = root / R.DESIGN_DIR / "UI-UX.md"
    ui = uif.read_text(encoding="utf-8") if uif.is_file() else ""
    allowed = strategy_codes(base[2])
    out = []
    for c in cases:
        if c["f"].get("Status", "").upper() != "ACTIVE":
            continue
        cur = c["f"].get("Execution", "")
        if not all_ and not cur.startswith("PENDING"):
            out.append([c["id"], c["f"].get("Category"), c["f"].get("System type"), cur, "kept (already decided)"])
            continue
        dec, codes = suggest(root, sid, c, base[2], data_sets, ui)
        codes = [x for x in codes if x in allowed]
        val = f"{dec} ({'; '.join(codes)})"
        blk_start = text.index(f"### {c['id']}:")
        blk_end = text.find("\n### ", blk_start + 4)
        blk_end = len(text) if blk_end == -1 else blk_end
        blk = re.sub(r"^\| Execution \|.*\|$", f"| Execution | {val} |", text[blk_start:blk_end], count=1, flags=re.M)
        text = text[:blk_start] + blk + text[blk_end:]
        out.append([c["id"], c["f"].get("Category"), c["f"].get("System type"), val, "suggested"])
    text = S.set_field(text, "Automation decision confirmed by", "N/A - not confirmed yet")
    cf.write_text(text, encoding="utf-8")
    print(S.table(["Test case", "Category", "System", "Execution", "Note"], out))
    print(f"\nReview each suggestion with the reason codes (TEST-STRATEGY section 8); change any you disagree with in "
          f"{CASES_DIR}/{sid}.md, then confirm as the SR's developer: test_tools.py automate {sid} --confirm")
    return cases_check(root, sid, write=True)


# ------------------------------------------------------------------ automation scripts
ASSETS = HERE / "assets" if (HERE / "assets").is_dir() else HERE.parent / "assets"
READY = {  # system type -> (tool keyword in the strategy, asset folder, files to copy (src -> dest), script extensions)
    "WEB": ("playwright", "playwright", {"playwright.config.ts": "playwright.config.ts", "support/aidlc.ts": "support/aidlc.ts",
                                         "support/aidlc-reporter.ts": "support/aidlc-reporter.ts",
                                         "example.spec.ts.txt": "example.spec.ts.txt"}, (".ts", ".js")),
    "API": ("pytest", "pytest", {"conftest.py": "conftest.py", "support/aidlc_pytest.py": "support/aidlc_pytest.py",
                                 "example_test.py.txt": "example_test.py.txt"}, (".py",)),
    "DESKTOP": ("flaui", "flaui", {"Aidlc.DesktopTests.csproj": "Aidlc.DesktopTests.csproj",
                                   "Support/AidlcSupport.cs": "Support/AidlcSupport.cs",
                                   "OrderDetailsTests.cs.txt": "OrderDetailsTests.cs.txt"}, (".cs",)),
}
EXT_ANY = (".ts", ".js", ".py", ".cs", ".java", ".kt", ".rb", ".robot", ".feature", ".swift")
MASK_KEYS = ["password", "token", "secret", "authorization", "api_key", "apikey", "cookie"]
SYS_DIR = {"WEB": "web", "API": "api", "DESKTOP": "desktop", "MOBILE": "mobile", "DATABASE": "database", "BATCH": "batch"}


def automation_folder(stext):
    v = kv(stext, r"^##\s+4\.").get("Folder", "tests/e2e/")
    m = re.match(r"^([\w./-]+)", v.strip())
    return (m.group(1) if m else "tests/e2e/").rstrip("/") + "/"


def sync_config(root):
    base = baselined_strategy(root)
    if not base:
        return report(["the test strategy is not baselined (test_tools.py strategy --status)"], [])
    st = base[2]
    pol = {r.get("Evidence type"): r.get("Capture", "").upper() for r in rows(st, r"^##\s+7\.", 0)}
    cfg = {"_comment": f"Generated from TEST-STRATEGY v{base[0]} (baseline {base[1]}) by test_tools.py scripts --sync-config. "
                       "Do not edit; change the strategy instead.",
           "strategyVersion": base[0],
           "evidence": {"screenshot": pol.get("SCREENSHOT", "ON FAILURE"), "video": pol.get("VIDEO", "NEVER"),
                        "api": pol.get("API REQUEST AND RESPONSE", "ON FAILURE"), "log": pol.get("APPLICATION LOG", "ON FAILURE"),
                        "network": pol.get("NETWORK CAPTURE", "NEVER")},
           "dataDir": DATA_DIR, "resultsDir": "test-results", "maskKeys": MASK_KEYS,
           "systems": {r.get("System type", "").upper(): {"tool": r.get("Automation tool"), "command": r.get("Run command"),
                                                         "result": r.get("Result file")} for r in rows(st, r"^##\s+3\.")}}
    folder = root / automation_folder(st)
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / "aidlc.config.json"
    out.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(root)} from TEST-STRATEGY v{base[0]}")
    return 0


def scripts_init(root, system):
    system = system.upper()
    base = baselined_strategy(root)
    if not base:
        return report(["the test strategy is not baselined"], [])
    row = next((r for r in rows(base[2], r"^##\s+3\.") if r.get("System type", "").upper() == system), None)
    if row is None:
        return report([f"system type {system} is not in TEST-STRATEGY section 3"], [])
    if system not in READY or READY[system][0] not in row.get("Automation tool", "").lower():
        return report([f"no ready-made helpers for {row.get('Automation tool')} ({system}); follow the conventions in "
                       "parts/05-automation-scripts.md (same outputs: JUnit result file, evidence files, evidence manifest)"], [])
    _, src, files, _ = READY[system]
    dest = root / automation_folder(base[2]) / SYS_DIR[system]
    done, kept = [], []
    for s, d in files.items():
        target = dest / d
        if target.exists():
            kept.append(str(target.relative_to(root)))
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ASSETS / src / s, target)
        done.append(str(target.relative_to(root)))
    if not (root / automation_folder(base[2]) / "aidlc.config.json").is_file():
        sync_config(root)
    for x in done:
        print(f"  created {x}")
    for x in kept:
        print(f"  kept    {x} (already exists)")
    return 0


def script_index(root, folder):
    """{TC ID: [files]} for every test case ID found in automation files under folder."""
    idx = {}
    for f in folder.rglob("*") if folder.is_dir() else []:
        rel = f.relative_to(folder)
        if not f.is_file() or f.suffix not in EXT_ANY or any(p in ("node_modules", "bin", "obj") for p in rel.parts) \
                or f.name in ("aidlc.ts", "aidlc-reporter.ts", "aidlc_pytest.py", "AidlcSupport.cs", "conftest.py",
                              "playwright.config.ts"):
            continue
        txt = f.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"[A-Z][A-Z0-9]*[-_]SR[-_]\d{2}[-_]\d{3}[-_]TC\d{2,}", txt):
            idx.setdefault(m.group(0).replace("_", "-"), set()).add(f)
    return idx


def scripts_check(root, sid):
    base = baselined_strategy(root)
    if not base:
        return report(["the test strategy is not baselined"], [])
    cf = root / CASES_DIR / f"{sid}.md"
    if not cf.is_file():
        return report([f"{CASES_DIR}/{sid}.md not found"], [])
    folder = root / automation_folder(base[2])
    errs, warns = [], []
    if not (folder / "aidlc.config.json").is_file():
        errs.append(f"{folder.relative_to(root)}/aidlc.config.json missing; run: test_tools.py scripts --sync-config")
    else:
        cfgv = json.loads((folder / "aidlc.config.json").read_text(encoding="utf-8")).get("strategyVersion")
        if cfgv != base[0]:
            errs.append(f"aidlc.config.json is from strategy v{cfgv}, baseline is v{base[0]}; run: test_tools.py scripts --sync-config")
    cases = {c["id"]: c for c in parse_cases(cf.read_text(encoding="utf-8"))}
    idx = script_index(root, folder)
    for cid, c in cases.items():
        F = c["f"]
        dec, _ = exec_decision(F.get("Execution", ""))
        active = F.get("Status", "").upper() == "ACTIVE"
        files = idx.get(cid, set())
        sysdir = folder / SYS_DIR.get(F.get("System type", "").upper(), "?")
        if active and dec in ("AUTOMATE", "BOTH"):
            in_sys = [f for f in files if sysdir in f.parents]
            if not in_sys:
                errs.append(f"{cid} is {dec} but has no script under {sysdir.relative_to(root)}/ "
                            f"(test name must contain {cid} or {cid.replace('-', '_')})")
            for f in in_sys:
                txt = f.read_text(encoding="utf-8", errors="ignore")
                for td in split_ids(F.get("Test data")):
                    if td not in txt and not td.startswith("PENDING"):
                        warns.append(f"{cid}: {f.relative_to(root)} does not load its test data {td}")
        elif files and not active:
            errs.append(f"{cid} is RETIRED but still has a script: {', '.join(str(f.relative_to(root)) for f in files)}")
        elif files and dec == "MANUAL":
            warns.append(f"{cid} is MANUAL but has a script ({', '.join(str(f.relative_to(root)) for f in files)}); "
                         "change the decision to BOTH or AUTOMATE, or remove the script")
        elif files and dec == "PENDING":
            warns.append(f"{cid} has a script but its automate-or-manual decision is still PENDING (Part 4)")
    for tc, files in idx.items():
        if tc.startswith(sid + "-TC") and tc not in cases:
            errs.append(f"{tc} appears in {', '.join(str(f.relative_to(root)) for f in files)} but is not a test case of {sid}")
    # unsafe content in this SR's scripts
    mine = {f for tc, fs in idx.items() if tc.startswith(sid + "-TC") for f in fs}
    for f in mine:
        for n, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if re.search(r"(password|passwd|pwd|token|secret|api[_-]?key)\w*[\"']?\s*[:=]\s*[\"'][^\"'${}]{3,}[\"']", line, re.I):
                errs.append(f"{f.relative_to(root)}:{n}: hard-coded secret; load it from the data set (${{ENV_VAR}})")
            for em in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", line):
                if not SAFE_EMAIL.search(em):
                    errs.append(f"{f.relative_to(root)}:{n}: email '{em}' is not on a reserved test domain")
            if re.search(r"\b(sleep|waitForTimeout|Thread\.Sleep|time\.sleep)\s*\(\s*\d{3,}", line):
                warns.append(f"{f.relative_to(root)}:{n}: fixed wait; wait for a condition instead")
    auto = [c for c in cases.values() if c["f"].get("Status", "").upper() == "ACTIVE"
            and exec_decision(c["f"].get("Execution", ""))[0] in ("AUTOMATE", "BOTH")]
    return report(errs, warns, f"{sid}: OK - {len(auto)} automated case(s), each with its script")


# ------------------------------------------------------------------ execution (test runs)
RUNS_DIR = f"{TEST_DIR}/runs"
PURPOSES = ["SR TEST", "RE-TEST", "REGRESSION", "SMOKE"]
STEP_RESULTS = ("PASSED", "FAILED", "BLOCKED", "NOT RUN")
CLASSES = ["PRODUCT DEFECT", "SCRIPT PROBLEM", "ENVIRONMENT PROBLEM", "FLAKY", "DATA PROBLEM"]
SHA = re.compile(r"^[0-9a-f]{64}$")
ENV_RX = r"(ECONNREFUSED|connection refused|connect(ion)? (error|timed out)|net::ERR_|Name or service not known|503|502|" \
         r"timeout of \d+ms exceeded.*goto|browserType\.launch|could not start|AIDLC_DESKTOP_APP|is not set)"
SCRIPT_RX = r"(locator\.|getBy\w+\(|no control with AutomationId|strict mode violation|SyntaxError|TypeError|ReferenceError|" \
            r"ImportError|NameError|AttributeError|fixture '\w+' not found|must contain its test case ID)"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def next_run_id(root, code):
    best = 0
    refs = ["HEAD"] + ([S.dev_ref(root)] if S.dev_ref(root) else []) + \
        [l.strip() for l in (S.git(root, "branch", "-r", "--list", "origin/*") or "").splitlines() if l.strip()]
    for ref in refs:
        for line in (S.git(root, "ls-tree", "-d", "--name-only", f"{ref}:{RUNS_DIR}") or "").splitlines():
            m = re.match(rf"^{code}-TR-(\d{{3}})$", line.strip())
            if m:
                best = max(best, int(m.group(1)))
    d = root / RUNS_DIR
    for x in d.iterdir() if d.is_dir() else []:
        m = re.match(rf"^{code}-TR-(\d{{3}})$", x.name)
        if m:
            best = max(best, int(m.group(1)))
    return f"{code}-TR-{best + 1:03d}"


def run_new(root, scope, purpose, env, build=None):
    code, reg = S.registry(root)
    base = baselined_strategy(root)
    errs = []
    if not base:
        return report(["the test strategy is not baselined"], [])
    if purpose.upper() not in PURPOSES:
        errs.append(f"purpose must be one of {', '.join(PURPOSES)}")
    envs = [r.get("Environment") for r in rows(base[2], r"^##\s+5\.")]
    if env not in envs:
        errs.append(f"environment '{env}' is not in TEST-STRATEGY section 5 ({', '.join(envs)})")
    srs = split_ids(scope.replace(",", ";"))
    manual_blocks, cases_all = [], []
    for sid in srs:
        cf = root / CASES_DIR / f"{sid}.md"
        if not cf.is_file():
            errs.append(f"{sid}: no test cases ({CASES_DIR}/{sid}.md)"); continue
        ctext = cf.read_text(encoding="utf-8")
        if (R.field(ctext, "Status") or "").upper() == "DRAFT":
            errs.append(f"{sid}: test cases are still DRAFT (Parts 2-4 must be complete: READY FOR REVIEW or REVIEWED)")
        for c in parse_cases(ctext):
            if c["f"].get("Status", "").upper() != "ACTIVE":
                continue
            dec = exec_decision(c["f"].get("Execution", ""))[0]
            if dec in ("PENDING", "INVALID"):
                errs.append(f"{c['id']}: automate-or-manual not decided (Part 4)")
            cases_all.append(c["id"])
            if dec in ("MANUAL", "BOTH"):
                steps = [[s["Step"], s["Action"], s["Expected result"], "{{ACTUAL_RESULT}}",
                          "{{PASSED / FAILED / BLOCKED / NOT RUN / N/A - automated}}" if dec == "BOTH" else
                          "{{PASSED / FAILED / BLOCKED / NOT RUN}}",
                          "{{LINK}}" if s["Evidence"].upper() == "REQUIRED" else "N/A - not required",
                          "{{SHA256}}" if s["Evidence"].upper() == "REQUIRED" else "N/A - not required"] for s in c["steps"]]
                manual_blocks.append("\n".join([
                    f"### {c['id']}: {c['title']}", "| Field | Value |", "|-------|-------|", "| Tester | {{NAME (ROLE)}} |",
                    "| Date | {{YYYY-MM-DD}} |", f"| Test data | {c['f'].get('Test data', 'N/A - none')} |", "",
                    S.table(["Step", "Action", "Expected result", "Actual result", "Result", "Evidence link", "SHA-256"], steps)]))
    if errs:
        return report(errs, [])
    warns = []
    build = build or S.git(root, "rev-parse", "--short", "HEAD") or "{{BUILD}}"
    if S.git(root, "status", "--porcelain", "--untracked-files=no"):
        warns.append("the working tree has uncommitted changes: the build under test is not exactly the recorded commit")
    rid = next_run_id(root, code)
    d = root / RUNS_DIR / rid
    d.mkdir(parents=True)
    who = subprocess.run(["git", "-C", str(root), "config", "user.name"], capture_output=True, text=True).stdout.strip()
    role = (R.read_team(root) or {}).get(who.lower(), "ROLE") if who else "ROLE"
    tpl = (TEMPLATES / "TPL-TESTRUN.md").read_text(encoding="utf-8")
    for k, v in {"RUN_ID": rid, "CODE": code, "###": rid.split("-")[-1], "SR TEST / RE-TEST / REGRESSION / SMOKE": purpose.upper(),
                 "SR_IDS separated by \"; \"": "; ".join(srs), "COMMIT SHA / BUILD NO / IMAGE TAG": build,
                 "ENVIRONMENT from TEST-STRATEGY section 5": env, "TEST-STRATEGY vX.Y": f"TEST-STRATEGY v{base[0]}",
                 "NAME (ROLE)": f"{who} ({role})", "YYYY-MM-DD": str(datetime.date.today()),
                 "YYYY-MM-DD or N/A - run open": "N/A - run open", "OPEN / COMPLETE": "OPEN"}.items():
        tpl = tpl.replace("{{" + k + "}}", v, 1 if k in ("NAME (ROLE)", "YYYY-MM-DD") else -1)
    a_, b_ = tpl.index("<!-- repeat min=0 -->"), tpl.index("<!-- /repeat -->") + len("<!-- /repeat -->")
    tpl = tpl[:a_] + ("\n\n".join(manual_blocks) if manual_blocks else "N/A - no manual or BOTH cases in scope") + tpl[b_:]
    tpl = S.set_rows(tpl, r"^##\s+7\.", [["N/A - no failures", "N/A", "N/A", "N/A", "N/A", "N/A"]])
    tpl = S.set_rows(tpl, r"^##\s+8\.", [["1", "N/A - none"]])
    tpl = R.replace_regions(tpl, [run_region(root, d, tpl)])
    (d / "RUN.md").write_text(tpl, encoding="utf-8")
    report([], warns)
    print(f"Started {rid}: {len(cases_all)} case(s) in scope, {len(manual_blocks)} with manual steps. Run the automated suites, "
          f"then: run {rid} --import <SYSTEM> --evidence-base <URL>; record manual steps in section 6.")
    return 0


def parse_junit(path):
    """{test name: (result, message)} from a JUnit XML file."""
    import xml.etree.ElementTree as ET
    out = {}
    for tc in ET.parse(path).getroot().iter("testcase"):
        name = tc.get("name", "")
        fail = tc.find("failure")
        if fail is None:
            fail = tc.find("error")
        if fail is not None:
            full = re.sub(r"\x1b\[[0-9;]*m", "", (fail.get("message") or "") + "\n" + (fail.text or ""))
            lines = [l.strip() for l in full.splitlines() if l.strip()]
            first = lines[0] if lines else "failed"
            exp = next((l for l in lines if re.match(r"^(Expected|expected)( string| value)?:", l)), "")
            got = next((l for l in lines if re.match(r"^(Received|received|Actual|actual)( string| value)?:", l)), "")
            if not got:
                m = re.search(r"assert\s+(.+)$", full, re.M)
                got = f"Assertion: {m.group(1).strip()}" if m and "assert" in first.lower() else ""
            out[name] = ("FAILED", " - ".join(x for x in (first, exp, got) if x)[:300])
        elif tc.find("skipped") is not None:
            out[name] = ("SKIPPED", "skipped")
        else:
            out[name] = ("PASSED", "")
    return out


def automated_results(run_dir):
    """([(system, test, tc, result, attempts, message)], [evidence rows], errors)."""
    res, ev, errs = [], [], []
    rdir = run_dir / "results"
    for sysd in sorted(rdir.iterdir()) if rdir.is_dir() else []:
        meta = json.loads((sysd / "IMPORT.json").read_text(encoding="utf-8")) if (sysd / "IMPORT.json").is_file() else {}
        manifest = []
        if (sysd / "evidence-manifest.jsonl").is_file():
            manifest = [json.loads(l) for l in (sysd / "evidence-manifest.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        junit = parse_junit(sysd / "junit.xml") if (sysd / "junit.xml").is_file() else {}
        for name, (result, msg) in sorted(junit.items()):
            tc = tc_from_name(name)
            m = [e for e in manifest if e.get("test") == name or (e.get("tc") == tc and e.get("test", "").endswith(name))]
            attempts = max([e.get("retry", 0) for e in m] + [0]) + 1
            if result == "PASSED" and any(e.get("status") == "failed" for e in m):
                result, msg = "FLAKY", "failed, then passed on retry"
            res.append([sysd.name.upper(), name.replace("|", "/"), tc or "NO TEST CASE ID", result, attempts, msg.replace("|", "/") or "N/A"])
        base_url = meta.get("evidenceBase", "").rstrip("/")
        for e in manifest:
            rel = e.get("file", "").split(f"test-results/{sysd.name}/")[-1]
            ev.append([e.get("tc") or "N/A", e.get("type", "OTHER"), rel.split("/")[-1],
                       f"{base_url}/{rel}" if base_url else "N/A - no evidence base", e.get("sha256", "")])
    return res, ev, errs


def tc_from_name(name):
    m = re.search(r"[A-Z][A-Z0-9]*[-_]SR[-_]\d{2}[-_]\d{3}[-_]TC\d{2,}", name)
    return m.group(0).replace("_", "-") if m else None


def manual_results(text):
    """{tc: (result, [step rows])} from section 6."""
    out = {}
    sec = text[text.find("## 6. Manual Run Sheet"):text.find("## 7. Failure Triage")]
    cur = None
    for line in sec.splitlines():
        m = re.match(r"^###\s+(\S+):", line.strip())
        if m:
            cur = m.group(1); out[cur] = []
            continue
        if cur and line.strip().startswith("|"):
            c = R.cells(line)
            if len(c) == 7 and c[0] not in ("Step",) and not set("".join(c)) <= set("-: "):
                out[cur].append(dict(zip(["Step", "Action", "Expected result", "Actual result", "Result", "Evidence link", "SHA-256"], c)))
    agg = {}
    for tc, steps in out.items():
        rs = [s["Result"].upper() for s in steps if not s["Result"].upper().startswith("N/A")]
        if any("{{" in s["Result"] for s in steps) or not rs or "NOT RUN" in rs:
            r = "NOT RUN"
        elif "FAILED" in rs:
            r = "FAILED"
        elif "BLOCKED" in rs:
            r = "BLOCKED"
        else:
            r = "PASSED"
        agg[tc] = (r, steps)
    return agg


def run_scope_cases(root, text):
    scope = split_ids((R.field(text, "Scope") or "").replace(",", ";"))
    out = {}
    for sid in scope:
        cf = root / CASES_DIR / f"{sid}.md"
        if cf.is_file():
            for c in parse_cases(cf.read_text(encoding="utf-8")):
                if c["f"].get("Status", "").upper() == "ACTIVE":
                    out[c["id"]] = c
    return out


def case_results(root, run_dir, text):
    cases = run_scope_cases(root, text)
    auto, _, _ = automated_results(run_dir)
    man = manual_results(text)
    rows_ = []
    for cid, c in cases.items():
        dec = exec_decision(c["f"].get("Execution", ""))[0]
        ares = [r[3] for r in auto if r[2] == cid]
        a = ("FAILED" if "FAILED" in ares else "FLAKY" if "FLAKY" in ares else "PASSED" if ares and all(x == "PASSED" for x in ares)
             else "NOT RUN") if dec in ("AUTOMATE", "BOTH") else "N/A"
        m = man.get(cid, ("NOT RUN", []))[0] if dec in ("MANUAL", "BOTH") else "N/A"
        parts = [x for x in (a, m) if x != "N/A"]
        parts = ["PASSED" if x == "FLAKY" else x for x in parts]
        final = "FAILED" if "FAILED" in parts else "BLOCKED" if "BLOCKED" in parts else "NOT RUN" if "NOT RUN" in parts else "PASSED"
        rows_.append([cid, dec, a, m, final])
    return rows_


def run_region(root, run_dir, text):
    cr = case_results(root, run_dir, text)
    auto, ev, _ = automated_results(run_dir)
    n = len(cr)
    cnt = {k: sum(1 for r in cr if r[4] == k) for k in ("PASSED", "FAILED", "BLOCKED", "NOT RUN")}
    flaky = sum(1 for r in cr if r[2] == "FLAKY")
    executed = n - cnt["NOT RUN"]
    summary = S.table(["Measure", "Value"], [
        ["Planned test cases", n], ["Executed", executed], ["Passed", cnt["PASSED"]], ["Failed", cnt["FAILED"]],
        ["Blocked", cnt["BLOCKED"]], ["Not run", cnt["NOT RUN"]], ["Flaky (passed on retry)", flaky],
        ["Pass rate (passed / planned)", f"{round(100 * cnt['PASSED'] / n, 1) if n else 0}%"],
        ["Automated / manual / both", " / ".join(str(sum(1 for r in cr if r[1] == k)) for k in ("AUTOMATE", "MANUAL", "BOTH"))],
        ["Evidence files", len(ev)]])
    return S.gen("\n\n".join([
        "## 2. Summary\n" + summary,
        "## 3. Case Results\n" + S.table(["Test case", "Execution", "Automated", "Manual", "Result"],
                                        cr or [["N/A - no cases in scope", "N/A", "N/A", "N/A", "NOT RUN"]]),
        "## 4. Automated Results\n" + S.table(["System", "Test", "Test case", "Result", "Attempts", "Message"],
                                              auto or [["N/A - none imported", "N/A", "N/A", "N/A", "N/A", "N/A"]]),
        "## 5. Evidence\n" + S.table(["Test case", "Type", "File", "Link", "SHA-256"],
                                     ev or [["N/A - none", "N/A", "N/A", "N/A", "N/A"]])]))


def run_import(root, rid, system, junit=None, manifest=None, evidence_base=None):
    d = root / RUNS_DIR / rid
    if not (d / "RUN.md").is_file():
        return report([f"{RUNS_DIR}/{rid}/RUN.md not found"], [])
    text = (d / "RUN.md").read_text(encoding="utf-8")
    if (R.field(text, "Status") or "").upper() == "COMPLETE":
        return report([f"{rid} is COMPLETE; results cannot be imported any more - start a new run"], [])
    system = system.lower()
    junit = Path(junit or root / "test-results" / system / "junit.xml")
    manifest = Path(manifest or root / "test-results" / system / "evidence-manifest.jsonl")
    errs, warns = [], []
    if not junit.is_file():
        return report([f"result file {junit} not found"], [])
    if not evidence_base:
        errs.append("--evidence-base is required: the link prefix where this run's evidence files are uploaded "
                    "(TEST-STRATEGY section 7, link format)")
    build = R.field(text, "Build")
    head = S.git(root, "rev-parse", "--short", "HEAD")
    if head and build and not S.same_sha(head, build):
        errs.append(f"the run is for build {build} but the repository is at {head}; run the tests on the recorded build")
    dirty = [l.split(None, 1)[1] for l in (S.git(root, "status", "--porcelain", "--untracked-files=no") or "").splitlines()
             if len(l.split(None, 1)) == 2 and not l.split(None, 1)[1].startswith(RUNS_DIR)]
    if dirty:
        errs.append(f"uncommitted changes ({', '.join(dirty[:3])}{' ...' if len(dirty) > 3 else ''}): results must come from "
                    f"the committed build {build}; commit or discard them and re-run the tests")
    entries = []
    if manifest.is_file():
        for n, l in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
            if not l.strip():
                continue
            e = json.loads(l)
            f = root / e.get("file", "") if not Path(e.get("file", "")).is_absolute() else Path(e["file"])
            if not f.is_file():
                f = Path.cwd() / e.get("file", "")
            if f.is_file():
                if sha256_file(f) != e.get("sha256"):
                    errs.append(f"evidence {e.get('file')}: SHA-256 does not match the manifest (file changed after the run)")
            else:
                warns.append(f"evidence {e.get('file')} not found locally; its checksum could not be re-verified")
            if not SHA.match(e.get("sha256", "")):
                errs.append(f"manifest line {n}: invalid sha256")
            entries.append(e)
    else:
        warns.append(f"no evidence manifest at {manifest}")
    if errs:
        return report(errs, warns)
    out = d / "results" / system
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(junit, out / "junit.xml")
    (out / "evidence-manifest.jsonl").write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
    (out / "IMPORT.json").write_text(json.dumps({"system": system.upper(), "evidenceBase": evidence_base, "build": head,
                                                 "importedAt": datetime.datetime.now().isoformat(timespec="seconds"),
                                                 "junitSha256": sha256_file(out / "junit.xml")}, indent=2) + "\n", encoding="utf-8")
    report([], warns)
    print(f"Imported {system.upper()} results into {out.relative_to(root)} ({len(parse_junit(out / 'junit.xml'))} tests, "
          f"{len(entries)} evidence files). Upload test-results/{system}/evidence/ to {evidence_base}/evidence/ if CI has not.")
    return run_check(root, rid, write=True)


def suggest_class(failed_in, message, auto_result):
    if auto_result == "FLAKY":
        return "FLAKY"
    if failed_in == "MANUAL":
        return "PRODUCT DEFECT"
    if re.search(ENV_RX, message or "", re.I):
        return "ENVIRONMENT PROBLEM"
    if re.search(SCRIPT_RX, message or "", re.I) and not re.search(r"expect\(|assert|Expected", message or ""):
        return "SCRIPT PROBLEM"
    return "PRODUCT DEFECT"


def run_check(root, rid, write=False):
    d = root / RUNS_DIR / rid
    f = d / "RUN.md"
    if not f.is_file():
        return report([f"{RUNS_DIR}/{rid}/RUN.md not found"], [])
    text = f.read_text(encoding="utf-8")
    errs, warns = [], []
    status = (R.field(text, "Status") or "").upper()
    dref = S.dev_ref(root)
    committed = S.show(root, dref, f"{RUNS_DIR}/{rid}/RUN.md") if dref else None
    if committed and (R.field(committed, "Status") or "").upper() == "COMPLETE":
        if committed != text:
            return report([f"{rid} was COMPLETE on {dref} and must not change; re-test in a new run"], [])
        return report([], [], f"{rid}: COMPLETE and frozen on {dref}")
    region = run_region(root, d, text)
    if write and status != "COMPLETE":
        text = R.replace_regions(text, [region])
        # keep one triage row per failure: add missing rows with a suggestion, keep people's decisions
        auto, _, _ = automated_results(d)
        cr = case_results(root, d, text)
        tri = {r.get("Test case"): r for r in rows(text, r"^##\s+7\.") if not R.is_na(r.get("Test case", "N/A"))}
        new_rows = []
        for cid, dec, a, m, final in cr:
            if final in ("FAILED", "BLOCKED") or a == "FLAKY":
                failed_in = "BOTH" if a in ("FAILED", "FLAKY") and m in ("FAILED", "BLOCKED") else "AUTOMATED" if a in ("FAILED", "FLAKY") else "MANUAL"
                msg = next((r[5] for r in auto if r[2] == cid and r[3] in ("FAILED", "FLAKY")), "")
                sug = suggest_class(failed_in, msg, a)
                old = tri.get(cid)
                new_rows.append([cid, failed_in, sug, old.get("Classification") if old else "{{CLASSIFICATION}}",
                                 old.get("Defect ID") if old else ("PENDING - Part 7" if sug == "PRODUCT DEFECT" else "{{DEF_ID / N/A - reason}}"),
                                 old.get("Note") if old else (msg or "{{NOTE}}")])
        text = S.set_rows(text, r"^##\s+7\.", new_rows or [["N/A - no failures", "N/A", "N/A", "N/A", "N/A", "N/A"]])
        f.write_text(text, encoding="utf-8")
        region = run_region(root, d, text)
        print(f"Updated {f.relative_to(root)}")
    ok, msg = template_check(f)
    if not ok:
        lines = [l for l in msg.splitlines()[1:] if l.strip()]
        open_items = [l for l in lines if "unfilled placeholder" in l]
        others = [l for l in lines if "unfilled placeholder" not in l]
        if others or status == "COMPLETE":
            errs.append(msg)
        elif open_items:
            warns.append(f"{len(open_items)} entr{'y' if len(open_items) == 1 else 'ies'} still to record in sections 6-8 (run is OPEN)")
    spans = R.gen_regions(text)
    if not spans or text[spans[0][0]:spans[0][1]] != region:
        errs.append(f"sections 2-5 are out of date; run: run {rid} --write")
    team = R.read_team(root) or {}
    cases = run_scope_cases(root, text)
    for tc, (res, steps) in manual_results(text).items():
        c = cases.get(tc)
        if c is None:
            errs.append(f"section 6: {tc} is not an active case of the run's scope"); continue
        req = {s["Step"]: s["Evidence"].upper() == "REQUIRED" for s in c["steps"]}
        blk = text[text.find(f"### {tc}:"):]
        tester = R.strip_role(re.search(r"^\| Tester \| (.*?) \|", blk, re.M).group(1)) if re.search(r"^\| Tester \| (.*?) \|", blk, re.M) else ""
        if res != "NOT RUN" and tester.lower() not in team:
            errs.append(f"{tc}: Tester must be a person in the Team table")
        for s in steps:
            r_ = s["Result"].upper()
            if "{{" in s["Result"]:
                continue
            if not (r_ in STEP_RESULTS or r_.startswith("N/A -")):
                errs.append(f"{tc} step {s['Step']}: result '{s['Result']}' must be PASSED, FAILED, BLOCKED, NOT RUN or N/A - reason")
            if r_ in ("PASSED", "FAILED", "BLOCKED") and ("{{" in s["Actual result"] or R.is_na(s["Actual result"])):
                errs.append(f"{tc} step {s['Step']}: record the actual result")
            if r_ == "FAILED" or (req.get(s["Step"]) and r_ in ("PASSED", "FAILED")):
                if R.is_na(s["Evidence link"]) or "{{" in s["Evidence link"] or not SHA.match(s["SHA-256"]):
                    errs.append(f"{tc} step {s['Step']}: evidence link and SHA-256 are required (run --hash <file>)")
    tri_rows = [r for r in rows(text, r"^##\s+7\.") if not R.is_na(r.get("Test case", "N/A"))]
    for r in tri_rows:
        cl = r.get("Classification", "")
        if "{{" in cl or cl.upper() not in CLASSES:
            (errs if status == "COMPLETE" else warns).append(f"triage {r.get('Test case')}: classify the failure "
                                                             f"({' / '.join(CLASSES)}; suggested {r.get('Suggested')})")
        elif cl.upper() == "PRODUCT DEFECT":
            did = r.get("Defect ID", "")
            dfile = root / DEFECTS_DIR / f"{did}.md"
            if not re.match(r"^[A-Z][A-Z0-9]*-DEF-\d{3}$", did) or not dfile.is_file():
                (errs if status == "COMPLETE" else warns).append(f"triage {r.get('Test case')}: a PRODUCT DEFECT needs its defect "
                                                                 f"(defect --draft {rid} {r.get('Test case')})")
            elif (R.field(dfile.read_text(encoding="utf-8"), "Status") or "").upper() in ("DRAFT", "REJECTED"):
                (errs if status == "COMPLETE" else warns).append(f"triage {r.get('Test case')}: defect {did} is "
                                                                 f"{R.field(dfile.read_text(encoding='utf-8'), 'Status')}; it must be confirmed")
    if status == "COMPLETE":
        cr = case_results(root, d, text)
        nr = [r[0] for r in cr if r[4] == "NOT RUN"]
        if nr:
            errs.append(f"run is COMPLETE but not run: {', '.join(nr)}")
        if R.is_na(R.field(text, "Finished") or "N/A"):
            errs.append("a COMPLETE run needs its Finished date")
    return report(errs, warns, f"{rid}: OK ({status})")


# ------------------------------------------------------------------ defects
DEFECTS_DIR = f"{TEST_DIR}/defects"
REGISTER_PATH = f"{TEST_DIR}/DEFECT-REGISTER.md"
DEF_STATUS = ["DRAFT", "OPEN", "FIXED", "CLOSED", "REJECTED"]
SEV_SUGGEST = {"HIGH": "CRITICAL", "MEDIUM": "MAJOR", "LOW": "MINOR"}


def me_role(root):
    who = subprocess.run(["git", "-C", str(root), "config", "user.name"], capture_output=True, text=True).stdout.strip()
    return who, (R.read_team(root) or {}).get(who.lower(), "")


def next_def_id(root, code):
    best = 0
    refs = ["HEAD"] + ([S.dev_ref(root)] if S.dev_ref(root) else []) + \
        [l.strip() for l in (S.git(root, "branch", "-r", "--list", "origin/*") or "").splitlines() if l.strip()]
    for ref in refs:
        for line in (S.git(root, "ls-tree", "--name-only", f"{ref}:{DEFECTS_DIR}") or "").splitlines():
            m = re.match(rf"^{code}-DEF-(\d{{3}})\.md$", line.strip())
            if m:
                best = max(best, int(m.group(1)))
    d = root / DEFECTS_DIR
    for x in d.glob(f"{code}-DEF-*.md") if d.is_dir() else []:
        m = re.match(rf"^{code}-DEF-(\d{{3}})$", x.stem)
        if m:
            best = max(best, int(m.group(1)))
    return f"{code}-DEF-{best + 1:03d}"


def defect_path(root, did):
    return root / DEFECTS_DIR / f"{did}.md"


def add_history(text, event, who, note):
    rows_ = [[r.get("Date"), r.get("Event"), r.get("By"), r.get("Note")] for r in rows(text, r"^##\s+6\.") if "{{" not in r.get("Date", "")]
    rows_.append([str(datetime.date.today()), event, who, (note or "N/A").replace("|", "/")])
    return S.set_rows(text, r"^##\s+6\.", rows_)


def defect_draft(root, rid, tc):
    code, reg = S.registry(root)
    rd = root / RUNS_DIR / rid
    if not (rd / "RUN.md").is_file():
        return report([f"{RUNS_DIR}/{rid}/RUN.md not found"], [])
    rt = (rd / "RUN.md").read_text(encoding="utf-8")
    tri = {r.get("Test case"): r for r in rows(rt, r"^##\s+7\.")}
    row = tri.get(tc)
    if row is None or row.get("Classification", "").upper() != "PRODUCT DEFECT":
        return report([f"{tc} is not classified PRODUCT DEFECT in the triage of {rid}; classify it first (Part 6)"], [])
    if re.match(r"^[A-Z][A-Z0-9]*-DEF-\d{3}$", row.get("Defect ID", "")):
        return report([f"{tc} already has defect {row.get('Defect ID')} in {rid}"], [])
    cases = run_scope_cases(root, rt)
    c = cases.get(tc)
    if c is None:
        return report([f"{tc} is not an active case of {rid}'s scope"], [])
    sid = re.sub(r"-TC\d+$", "", tc)
    did = next_def_id(root, code)
    auto, ev, _ = automated_results(rd)
    msg = next((r[5] for r in auto if r[2] == tc and r[3] == "FAILED"), "")
    man = manual_results(rt).get(tc, ("N/A", []))[1]
    steps = []
    for s in c["steps"]:
        mrow = next((m for m in man if m["Step"] == s["Step"]), None)
        actual = mrow["Actual result"] if mrow and not R.is_na(mrow["Result"]) and mrow["Result"].upper() != "PASSED" else \
            (msg if msg else "{{ACTUAL}}")
        steps.append([s["Step"], s["Action"], s["Expected result"], actual or "{{ACTUAL}}"])
    evid = [[e[1], e[2], e[3], e[4]] for e in ev if e[0] == tc]
    for m in man:
        if m["Result"].upper() == "FAILED" and SHA.match(m.get("SHA-256", "")):
            evid.append(["SCREENSHOT", m["Evidence link"].split("/")[-1], m["Evidence link"], m["SHA-256"]])
    if not evid:
        return report([f"{tc} has no evidence in {rid}; a defect needs evidence (check the evidence policy and the import)"], [])
    who, role = me_role(root)
    dev = R.strip_role(R.field((root / CASES_DIR / f"{sid}.md").read_text(encoding="utf-8"), "Prepared by") or "{{NAME}}")
    ifile = root / "docs/impl" / f"{sid}.md"
    if ifile.is_file():
        dev = R.field(ifile.read_text(encoding="utf-8"), "Developer") or dev
    tpl = (TEMPLATES / "TPL-DEFECT.md").read_text(encoding="utf-8")
    vals = {"DEF_ID": did, "CODE": code, "###": did.split("-")[-1],
            "TITLE": f"{c['title']} fails ({tc})", "ONE_LINE_SUMMARY": f"{c['title']} fails ({tc})",
            "BLOCKER / CRITICAL / MAJOR / MINOR": SEV_SUGGEST.get(c["f"].get("Priority", "").upper(), "MAJOR"),
            "DRAFT / OPEN / FIXED / CLOSED / REJECTED": "DRAFT", "SR_ID": sid, "TC_ID": tc,
            "COVERS of the test case: AC, B#, ER#, VR# ...": c["f"].get("Covers", "N/A"),
            "WEB / API / DESKTOP / MOBILE / DATABASE / BATCH": c["f"].get("System type", "N/A"), "RUN_ID": rid,
            "COMMIT SHA / BUILD": R.field(rt, "Build") or "N/A", "ENVIRONMENT": R.field(rt, "Environment") or "N/A",
            "NAME (ROLE)": f"{who} ({role})", "YYYY-MM-DD": str(datetime.date.today()),
            "NAME (ROLE) - YYYY-MM-DD or N/A - not confirmed yet": "N/A - not confirmed yet",
            "NAME (DEVELOPER)": f"{dev} (DEVELOPER)", "COMMIT / PR or N/A - not fixed yet": "N/A - not fixed yet",
            "RUN_ID or N/A - not re-tested yet": "N/A - not re-tested yet",
            "NAME (DEVELOPER) - YYYY-MM-DD or N/A - not closed": "N/A - not closed"}
    for k, v in sorted(vals.items(), key=lambda kv: -len(kv[0])):
        tpl = tpl.replace("{{" + k + "}}", v)
    tpl = tpl.replace("{{DESCRIPTION}}", f"{{{{DESCRIPTION: what is wrong, citing the broken requirement ({c['f'].get('Covers')})}}}}"
                      + (f"\n\nAutomated failure: `{msg}`" if msg else ""))
    tpl = S.set_rows(tpl, r"^##\s+3\.", steps)
    tpl = S.set_rows(tpl, r"^##\s+4\.", evid)
    tpl = S.set_rows(tpl, r"^##\s+5\.", [["N/A - not sent yet", "N/A", "N/A", "N/A", "N/A"]])
    tpl = S.set_rows(tpl, r"^##\s+6\.", [[str(datetime.date.today()), "DRAFTED", f"{who} ({role})", f"From {rid} triage"]])
    f = defect_path(root, did)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(tpl, encoding="utf-8")
    rows_ = [[r.get("Test case"), r.get("Failed in"), r.get("Suggested"), r.get("Classification"),
              did if r.get("Test case") == tc else r.get("Defect ID"), r.get("Note")] for r in rows(rt, r"^##\s+7\.")]
    (rd / "RUN.md").write_text(S.set_rows(rt, r"^##\s+7\.", rows_), encoding="utf-8")
    print(f"Drafted {f.relative_to(root)} (severity suggested {vals['BLOCKER / CRITICAL / MAJOR / MINOR']}); linked it in {rid}. "
          f"Write the description with the AI, check the severity, then confirm: defect {did} --confirm")
    defect_register(root, quiet=True)
    return 0


def confirm_role_ok(root, stext, role, who=None, run_by=None):
    """Role check for confirming or rejecting a defect, per TEST-STRATEGY section 9 'Confirmed by'."""
    want = kv(stext, r"^##\s+9\.").get("Confirmed by", "")
    roles = ["CLIENT", "PROJECT MANAGER", "PROJECT LEADER", "TECH LEADER", "DEVELOPER"]
    allowed = [r for r in roles if r in want.upper()]
    ok = (role in allowed) if allowed else True
    if ok and "running the test" in want.lower() and run_by and who:
        ok = who.lower() == R.strip_role(run_by).lower()
    return ok, want


def defect_action(root, did, args):
    f = defect_path(root, did)
    if not f.is_file():
        return report([f"{DEFECTS_DIR}/{did}.md not found"], [])
    text = f.read_text(encoding="utf-8")
    status = (R.field(text, "Status") or "").upper()
    who, role = me_role(root)
    me = f"{who} ({role})"
    base = baselined_strategy(root)
    if args.confirm:
        if status != "DRAFT":
            return report([f"{did} is {status}; only a DRAFT is confirmed"], [])
        if "{{" in text.split("## 5. Notification")[0]:
            return report([f"{did}: fill the description and every placeholder in sections 1-4 before confirming"], [])
        rt_ = root / RUNS_DIR / (R.field(text, "Found in run") or "") / "RUN.md"
        run_by = R.field(rt_.read_text(encoding="utf-8"), "Run by") if rt_.is_file() else None
        ok, want = confirm_role_ok(root, base[2], role, who, run_by) if base else (False, "?")
        if not ok:
            return report([f"defects are confirmed by: {want} (TEST-STRATEGY section 9; run by {run_by}); "
                           f"you are {who} ({role or 'not in the Team table'})"], [])
        text = S.set_field(text, "Status", "OPEN")
        text = S.set_field(text, "Confirmed by", f"{me} - {datetime.date.today()}")
        text = add_history(text, "CONFIRMED", me, "N/A")
        f.write_text(text, encoding="utf-8")
        ch = kv(base[2], r"^##\s+9\.").get("Notification channel", "NONE") if base else "NONE"
        print(f"{did} confirmed (OPEN). Notification channel: {ch}")
        if not ch.upper().startswith("NONE"):
            print("Proposed notification (send it through the connected tool only after the user confirms; then record it with "
                  f"defect {did} --notified --channel ... --target ... --ref ...):\n")
            print(f"  [{R.field(text, 'Severity')}] {R.field(text, 'Title')}\n  SR {R.field(text, 'SR ID')}, test case "
                  f"{R.field(text, 'Test case')}, run {R.field(text, 'Found in run')}, build {R.field(text, 'Build')}\n"
                  f"  Details and evidence: {DEFECTS_DIR}/{did}.md")
    elif args.notified:
        if status in ("DRAFT", "REJECTED"):
            return report([f"{did} is {status}; notify only confirmed defects"], [])
        if not (args.channel and args.target and args.ref):
            return report(["--notified needs --channel, --target and --ref (the tracker key, message link or email subject)"], [])
        sent = [[r.get("Channel"), r.get("Target"), r.get("Sent on"), r.get("Sent by"), r.get("Reference")]
                for r in rows(text, r"^##\s+5\.") if not R.is_na(r.get("Channel", "N/A"))]
        sent.append([args.channel.upper(), args.target, str(datetime.date.today()), me, args.ref])
        text = S.set_rows(text, r"^##\s+5\.", sent)
        f.write_text(add_history(text, "NOTIFIED", me, f"{args.channel.upper()} {args.ref}"), encoding="utf-8")
        print(f"{did}: notification recorded")
    elif args.fixed:
        if status not in ("OPEN",):
            return report([f"{did} is {status}; only an OPEN defect is marked FIXED"], [])
        if not args.fix:
            return report(["--fixed needs --fix <commit or PR>"], [])
        text = S.set_field(S.set_field(text, "Status", "FIXED"), "Fix", args.fix)
        f.write_text(add_history(text, "FIXED", me, args.fix), encoding="utf-8")
        print(f"{did} FIXED by {args.fix}. Re-test it in a new run (purpose RE-TEST), then: defect {did} --close --run <RUN ID>")
    elif args.close:
        errs = []
        if status != "FIXED":
            errs.append(f"{did} is {status}; only a FIXED defect is closed")
        assigned = R.strip_role(R.field(text, "Assigned to") or "")
        if role != "DEVELOPER" or who.lower() != assigned.lower():
            errs.append(f"defects are closed by the developer who fixed them ({assigned}); you are {who} ({role or 'not in the Team table'})")
        rid = args.run
        rd = root / RUNS_DIR / (rid or "")
        if not rid or not (rd / "RUN.md").is_file():
            errs.append("--close needs --run <RUN ID> of the re-test")
        else:
            rt = (rd / "RUN.md").read_text(encoding="utf-8")
            tc = R.field(text, "Test case")
            if rid == R.field(text, "Found in run"):
                errs.append("the re-test must be a later run than the one that found the defect")
            if (R.field(rt, "Status") or "").upper() != "COMPLETE":
                errs.append(f"re-test run {rid} is not COMPLETE")
            res = {r[0]: r[4] for r in case_results(root, rd, rt)}
            if res.get(tc) != "PASSED":
                errs.append(f"{tc} is {res.get(tc, 'not in scope')} in {rid}; close only after it PASSED")
            if S.same_sha(R.field(rt, "Build") or "", R.field(text, "Build") or "x"):
                errs.append(f"{rid} tested the same build as the one with the defect; re-test the fixed build")
        if errs:
            return report(errs, [])
        text = S.set_field(S.set_field(text, "Status", "CLOSED"), "Re-test run", rid)
        text = S.set_field(text, "Closed by", f"{who} (DEVELOPER) - {datetime.date.today()}")
        text = add_history(text, "RE-TESTED", me, f"{tc} PASSED in {rid}")
        f.write_text(add_history(text, "CLOSED", me, "N/A"), encoding="utf-8")
        print(f"{did} CLOSED (re-test {rid})")
    elif args.reject:
        if status not in ("DRAFT", "OPEN"):
            return report([f"{did} is {status}; only DRAFT or OPEN defects are rejected"], [])
        if not args.reason:
            return report(["--reject needs --reason"], [])
        rt_ = root / RUNS_DIR / (R.field(text, "Found in run") or "") / "RUN.md"
        run_by = R.field(rt_.read_text(encoding="utf-8"), "Run by") if rt_.is_file() else None
        ok, want = confirm_role_ok(root, base[2], role, who, run_by) if base else (False, "?")
        if not ok:
            return report([f"defects are rejected by the confirming role: {want} (run by {run_by})"], [])
        text = S.set_field(text, "Status", "REJECTED")
        f.write_text(add_history(text, "REJECTED", me, args.reason), encoding="utf-8")
        print(f"{did} REJECTED. Re-classify the failure in the run's triage (it was not a product defect).")
    rc = defect_check(root, did)
    defect_register(root, quiet=True)
    return rc


def defect_check(root, did):
    f = defect_path(root, did)
    text = f.read_text(encoding="utf-8")
    errs, warns = [], []
    status = (R.field(text, "Status") or "").upper()
    ok, msg = template_check(f)
    if not ok:
        lines = [l for l in msg.splitlines()[1:] if l.strip()]
        if status != "DRAFT" or any("unfilled placeholder" not in l for l in lines):
            errs.append(msg)
        else:
            warns.append(f"{len(lines)} placeholder(s) still to fill in the draft")
    if status not in DEF_STATUS:
        errs.append(f"Status '{status}' must be one of {', '.join(DEF_STATUS)}")
    if (R.field(text, "Severity") or "").upper() not in SEVERITIES:
        errs.append(f"Severity must be one of {', '.join(SEVERITIES)}")
    if status in ("OPEN", "FIXED", "CLOSED") and R.is_na(R.field(text, "Confirmed by") or "N/A"):
        errs.append(f"{status} defects must be confirmed")
    if status in ("FIXED", "CLOSED") and R.is_na(R.field(text, "Fix") or "N/A"):
        errs.append(f"{status} defects need the Fix (commit or PR)")
    if status == "CLOSED" and (R.is_na(R.field(text, "Re-test run") or "N/A") or R.is_na(R.field(text, "Closed by") or "N/A")):
        errs.append("CLOSED defects need the re-test run and Closed by")
    for r in rows(text, r"^##\s+4\."):
        if not R.is_na(r.get("SHA-256", "N/A")) and not SHA.match(r.get("SHA-256", "")) and "{{" not in r.get("SHA-256", ""):
            errs.append(f"evidence {r.get('File')}: invalid SHA-256")
    ch = kv(baselined_strategy(root)[2], r"^##\s+9\.").get("Notification channel", "NONE") if baselined_strategy(root) else "NONE"
    if status in ("OPEN", "FIXED", "CLOSED") and not ch.upper().startswith("NONE") and \
            not [r for r in rows(text, r"^##\s+5\.") if not R.is_na(r.get("Channel", "N/A"))]:
        warns.append(f"{did} is confirmed but its notification ({ch}) is not recorded yet")
    return report(errs, warns, f"{did}: OK ({status})")


def defect_register(root, quiet=False):
    d = root / DEFECTS_DIR
    defs = []
    for f in sorted(d.glob("*-DEF-*.md")) if d.is_dir() else []:
        tx = f.read_text(encoding="utf-8")
        g = lambda k: (R.field(tx, k) or "N/A")
        st = g("Status").upper()
        found = R.parse_date(g("Found on"))
        closed = re.search(r"(\d{4}-\d{2}-\d{2})", g("Closed by"))
        end = R.parse_date(closed.group(1)) if closed else datetime.date.today()
        age = (end - found).days if found and end else "N/A"
        defs.append([f.stem, g("Title"), g("Severity").upper(), st, g("SR ID"), g("Test case"), g("Found in run"),
                     g("Re-test run"), R.strip_role(g("Assigned to")), age])
    summ = []
    for sv in SEVERITIES:
        xs = [x for x in defs if x[2] == sv]
        summ.append([sv, sum(x[3] in ("OPEN", "DRAFT") for x in xs), sum(x[3] == "FIXED" for x in xs),
                     sum(x[3] == "CLOSED" for x in xs), sum(x[3] == "REJECTED" for x in xs), len(xs)])
    region = S.gen("## 1. Summary\n" + S.table(["Severity", "Open", "Fixed", "Closed", "Rejected", "Total"], summ) +
                   "\n\n## 2. Defects\n" + S.table(["Defect ID", "Title", "Severity", "Status", "SR ID", "Test case", "Found in",
                                                   "Re-test run", "Assigned to", "Days open"],
                                                  defs or [["N/A - no defects"] + ["N/A"] * 9]))
    st = (root / R.STATE_PATH).read_text(encoding="utf-8") if (root / R.STATE_PATH).is_file() else ""
    m = re.search(r"^# AIDLC State:\s*(.*?)\s*\(", st, re.M)
    tpl = (TEMPLATES / "TPL-DEFREG.md").read_text(encoding="utf-8").replace("{{PROJECT_NAME}}", m.group(1) if m else "Project")
    out = R.replace_regions(tpl, [region])
    (root / REGISTER_PATH).parent.mkdir(parents=True, exist_ok=True)
    (root / REGISTER_PATH).write_text(out, encoding="utf-8")
    if not quiet:
        print(f"Wrote {REGISTER_PATH} ({len(defs)} defect(s))")
    return 0


# ------------------------------------------------------------------ reports
REPORTS_DIR = f"{TEST_DIR}/reports"


def completed_runs(root):
    d = root / RUNS_DIR
    out = []
    for x in sorted(d.iterdir(), key=lambda p: R.natkey(p.name)) if d.is_dir() else []:
        f = x / "RUN.md"
        if f.is_file():
            tx = f.read_text(encoding="utf-8")
            if (R.field(tx, "Status") or "").upper() == "COMPLETE":
                out.append({"id": x.name, "dir": x, "text": tx})
    return out


def latest_results(root, runs):
    """{tc: (result, run id, automated column)} from the latest COMPLETE run that executed each case."""
    out = {}
    for r in runs:
        for cid, dec, a, m, final in case_results(root, r["dir"], r["text"]):
            if final != "NOT RUN":
                out[cid] = (final, r["id"], a)
    return out


def all_defects(root):
    d = root / DEFECTS_DIR
    out = []
    for f in sorted(d.glob("*-DEF-*.md")) if d.is_dir() else []:
        tx = f.read_text(encoding="utf-8")
        g = lambda k: (R.field(tx, k) or "N/A")
        out.append({"id": f.stem, "title": g("Title"), "sev": g("Severity").upper(), "status": g("Status").upper(),
                    "sr": g("SR ID"), "tc": g("Test case"), "found": g("Found in run"), "retest": g("Re-test run")})
    return out


def scope_cases(root, srs):
    out = {}
    for sid in srs:
        cf = root / CASES_DIR / f"{sid}.md"
        if cf.is_file():
            out[sid] = [c for c in parse_cases(cf.read_text(encoding="utf-8")) if c["f"].get("Status", "").upper() == "ACTIVE"]
    return out


def report_sr(root, sid):
    code, reg = S.registry(root)
    cf = root / CASES_DIR / f"{sid}.md"
    if not cf.is_file():
        return report([f"{CASES_DIR}/{sid}.md not found"], [])
    ctext = cf.read_text(encoding="utf-8")
    cases = [c for c in parse_cases(ctext) if c["f"].get("Status", "").upper() == "ACTIVE"]
    runs = [r for r in completed_runs(root) if sid in split_ids((R.field(r["text"], "Scope") or "").replace(",", ";"))]
    latest = latest_results(root, runs)
    defs = [d for d in all_defects(root) if d["sr"] == sid]
    open_ = [d for d in defs if d["status"] in ("DRAFT", "OPEN", "FIXED")]
    res = [latest.get(c["id"], ("NOT RUN", None, None))[0] for c in cases]
    verdict = "FAILED" if "FAILED" in res or "BLOCKED" in res or open_ else "PASSED" if res and all(x == "PASSED" for x in res) else "INCOMPLETE"
    items, _, _ = coverage_items(root, sid)
    by_item = {i: any(i in split_ids(c["f"].get("Covers")) for c in cases) for i, _, _ in items}
    kinds = []
    for k in ("AC", "BEHAVIOUR", "ERROR", "VALIDATION", "SOURCE STEP", "DATA FIELD"):
        ks = [i for i, kk, _ in items if kk == k]
        if ks:
            kinds.append([k, len(ks), sum(by_item[i] for i in ks)])
    hist = []
    for r in runs:
        cr = [x for x in case_results(root, r["dir"], r["text"]) if x[0].startswith(sid + "-TC")]
        hist.append([r["id"], R.field(r["text"], "Purpose"), R.field(r["text"], "Build"), R.field(r["text"], "Finished")] +
                    [sum(1 for x in cr if x[4] == k) for k in ("PASSED", "FAILED", "BLOCKED", "NOT RUN")])
    summary = S.table(["Field", "Value"], [
        ["SR", f"{sid} - {reg.get(sid, {}).get('Title', '')}"], ["Test cases", f"{CASES_DIR}/{sid}.md v{R.field(ctext, 'Version')} "
                                                                        f"({R.field(ctext, 'Status')})"],
        ["Active test cases", len(cases)], ["Complete runs", len(runs)],
        ["Passed (latest)", sum(1 for x in res if x == "PASSED")], ["Open defects", len(open_)],
        ["Verdict", verdict], ["Generated", str(datetime.date.today())]])
    region = S.gen("\n\n".join([
        "## 1. Summary\n" + summary,
        "## 2. Coverage\n" + S.table(["Kind", "Items", "Covered"], kinds or [["N/A", 0, 0]]),
        "## 3. Case Results\n" + S.table(["Test case", "Category", "Execution", "Latest run", "Result"],
                                        [[c["id"], c["f"].get("Category"), exec_decision(c["f"].get("Execution", ""))[0],
                                          latest.get(c["id"], (None, "N/A - not run"))[1], latest.get(c["id"], ("NOT RUN",))[0]]
                                         for c in cases] or [["N/A - no cases", "N/A", "N/A", "N/A", "NOT RUN"]]),
        "## 4. Run History\n" + S.table(["Run", "Purpose", "Build", "Finished", "Passed", "Failed", "Blocked", "Not run"],
                                       hist or [["N/A - no complete runs"] + ["N/A"] * 7]),
        "## 5. Defects\n" + S.table(["Defect ID", "Severity", "Status", "Found in", "Re-test run"],
                                   [[d["id"], d["sev"], d["status"], d["found"], d["retest"]] for d in defs]
                                   or [["N/A - none", "N/A", "N/A", "N/A", "N/A"]])]))
    tpl = (TEMPLATES / "TPL-SRREPORT.md").read_text(encoding="utf-8").replace("{{SR_ID}}", sid) \
        .replace("{{SR_TITLE}}", reg.get(sid, {}).get("Title", ""))
    out = root / REPORTS_DIR / f"{sid}-REPORT.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(R.replace_regions(tpl, [region]), encoding="utf-8")
    print(f"Wrote {out.relative_to(root)}: verdict {verdict}")
    return 0


def report_path(root, rid):
    return root / REPORTS_DIR / f"{rid}.md"


def summary_new(root, scope):
    code, reg = S.registry(root)
    base = baselined_strategy(root)
    if not base:
        return report(["the test strategy is not baselined"], [])
    d = root / REPORTS_DIR
    nums = [int(m.group(1)) for f in (d.glob(f"{code}-TSR-*.md") if d.is_dir() else [])
            for m in [re.match(rf"^{code}-TSR-(\d{{2}})$", f.stem)] if m]
    rid = f"{code}-TSR-{(max(nums) + 1 if nums else 1):02d}"
    st = (root / R.STATE_PATH).read_text(encoding="utf-8")
    m = re.search(r"^# AIDLC State:\s*(.*?)\s*\(", st, re.M)
    who, role = me_role(root)
    tpl = (TEMPLATES / "TPL-TESTREPORT.md").read_text(encoding="utf-8")
    for k, v in {"PROJECT_NAME": m.group(1) if m else "Project", "CODE": code, "##": rid.split("-")[-1],
                 'SR_IDS separated by "; " / ALL APPROVED SRS': scope or "ALL APPROVED SRS",
                 "TEST-STRATEGY vX.Y": f"TEST-STRATEGY v{base[0]}", "X.Y": "0.1", "DRAFT / IN REVIEW / APPROVED": "DRAFT",
                 "NAME (ROLE)": f"{who} ({role})", "YYYY-MM-DD": str(datetime.date.today()), "CHANGE": "Initial draft",
                 "N/A - test report": "N/A - test report"}.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    tpl = S.set_rows(tpl, r"^##\s+9\.", [["N/A - no project criteria", "N/A", "N/A"]])
    tpl = S.set_rows(tpl, r"^##\s+10\.", [["N/A - none", "N/A", "N/A", "N/A"]])
    tpl = S.set_rows(tpl, r"^##\s+11\.", [["1", "N/A - none"]])
    d.mkdir(parents=True, exist_ok=True)
    report_path(root, rid).write_text(tpl, encoding="utf-8")
    print(f"Started {rid}")
    return summary_check(root, rid, write=True)


def summary_scope(root, text):
    v = R.field(text, "Scope") or ""
    if v.upper().startswith("ALL"):
        code, reg = S.registry(root)
        return sorted([s for s, r in reg.items() if r["Type"] == "SR" and (r["Status"] == "Approved" or r["Status"].startswith("Changed"))
                       and (root / CASES_DIR / f"{s}.md").is_file()], key=R.natkey)
    return split_ids(v.replace(",", ";"))


def summary_region(root, text, base):
    srs = summary_scope(root, text)
    sc = scope_cases(root, srs)
    runs = completed_runs(root)
    latest = latest_results(root, runs)
    defs = [d for d in all_defects(root) if d["sr"] in srs]
    team = R.read_team(root) or {}
    dev = {r.get("Item"): r for r in rows(text, r"^##\s+10\.") if not R.is_na(r.get("Item", "N/A"))
           and team.get(R.strip_role(r.get("Accepted by", "")).lower()) == "CLIENT"}
    allc = [c for cs in sc.values() for c in cs]
    n = len(allc)
    res = {c["id"]: latest.get(c["id"], ("NOT RUN", None, None)) for c in allc}
    passed = sum(1 for v in res.values() if v[0] == "PASSED")
    executed = sum(1 for v in res.values() if v[0] != "NOT RUN")
    must = [c for c in allc if c["f"].get("Priority", "").upper() == "HIGH"]
    must_p = sum(1 for c in must if res[c["id"]][0] == "PASSED")
    acs, acs_cov = 0, 0
    for sid, cs in sc.items():
        items, _, _ = coverage_items(root, sid)
        for i, k, _ in items:
            if k == "AC":
                acs += 1
                acs_cov += any(i in split_ids(c["f"].get("Covers")) for c in cs)
    openf = lambda sev: [d for d in defs if d["sev"] == sev and d["status"] in ("DRAFT", "OPEN", "FIXED")]
    pct = lambda a, b: round(100.0 * a / b, 1) if b else 100.0
    actual = {"Planned test cases executed": pct(executed, n), "Test cases of MUST SRs passed": pct(must_p, len(must)),
              "All test cases passed": pct(passed, n), "Acceptance criteria covered by at least one test case": pct(acs_cov, acs),
              "Open BLOCKER defects": len(openf("BLOCKER")), "Open CRITICAL defects": len(openf("CRITICAL")),
              "Open MAJOR defects": len(openf("MAJOR"))}
    proj = {r.get("Criterion"): r for r in rows(text, r"^##\s+9\.") if not R.is_na(r.get("Criterion", "N/A"))}
    crit, unmet = [], []
    for r in rows(base[2], r"^##\s+10\."):
        name, target = r.get("Criterion"), r.get("Target", "")
        if name in EXIT_DEFAULTS:
            kind, _ = EXIT_DEFAULTS[name]
            a = actual[name]
            if kind == "min%":
                ok = a >= (num(target) or 0)
                shown = f"{a}%"
            elif kind == "max":
                ok = a <= (num(target) or 0)
                shown = str(a)
            else:
                majors = openf("MAJOR")
                ok = all(d["id"] in dev for d in majors)
                shown = f"{len(majors)} open" + (f", {sum(d['id'] in dev for d in majors)} accepted by Client" if majors else "")
            status = "MET" if ok else ("MET WITH ACCEPTED DEVIATION" if name in dev else "NOT MET")
        else:
            pr = proj.get(name)
            shown = pr.get("Evidence") if pr else "N/A - not evaluated"
            res_ = (pr.get("Result") or "").upper() if pr else ""
            status = "MET" if res_ == "MET" else "MET WITH ACCEPTED DEVIATION" if res_ == "NOT MET" and name in dev else \
                "NOT MET" if res_ == "NOT MET" else "EVALUATE IN SECTION 9"
        if status in ("NOT MET", "EVALUATE IN SECTION 9"):
            unmet.append(name)
        crit.append([name, target, shown, status])
    per_sr = []
    for sid, cs in sc.items():
        rr = [res[c["id"]][0] for c in cs]
        per_sr.append([sid, len(cs)] + [sum(1 for x in rr if x == k) for k in ("PASSED", "FAILED", "BLOCKED", "NOT RUN")] +
                      [f"{pct(sum(1 for x in rr if x == 'PASSED'), len(cs))}%",
                       "; ".join(sorted({res[c['id']][1] for c in cs if res[c['id']][1]}, key=R.natkey)) or "N/A",
                       sum(1 for d in defs if d["sr"] == sid and d["status"] in ("DRAFT", "OPEN", "FIXED"))])
    sev = [[s] + [sum(1 for d in defs if d["sev"] == s and d["status"] in st)
                  for st in (("DRAFT", "OPEN"), ("FIXED",), ("CLOSED",), ("REJECTED",))] for s in SEVERITIES]
    opend = [[d["id"], d["sev"], d["sr"], d["title"], d["status"],
              f"{R.strip_role(dev[d['id']].get('Accepted by'))} - {dev[d['id']].get('Date')}" if d["id"] in dev else "NO"]
             for d in defs if d["status"] in ("DRAFT", "OPEN", "FIXED")]
    mix = []
    for e in ("AUTOMATE", "MANUAL", "BOTH"):
        cs = [c for c in allc if exec_decision(c["f"].get("Execution", ""))[0] == e]
        mix.append([e, len(cs), sum(1 for c in cs if res[c["id"]][0] == "PASSED"), sum(1 for c in cs if res[c["id"]][2] == "FLAKY")])
    verdict = "READY FOR ACCEPTANCE" if not unmet else "NOT READY"
    summary = S.table(["Measure", "Value"], [
        ["SRs in scope", len(srs)], ["Active test cases", n], ["Executed (latest complete runs)", executed],
        ["Passed", passed], ["Pass rate", f"{pct(passed, n)}%"], ["Complete runs used", len({v[1] for v in res.values() if v[1]})],
        ["Defects (all)", len(defs)], ["Open defects", len(opend)]])
    vt = S.table(["Field", "Value"], [["Exit criteria", "ALL MET" if not unmet else "NOT MET: " + "; ".join(unmet)],
                                      ["Deviations accepted by the Client", len(dev)], ["Recommendation", verdict]])
    region = S.gen("\n\n".join([
        "## 2. Summary\n" + summary,
        "## 3. Exit Criteria\n" + S.table(["Criterion", "Target", "Actual", "Status"], crit),
        "## 4. Results per SR\n" + S.table(["SR ID", "Cases", "Passed", "Failed", "Blocked", "Not run", "Pass rate", "Latest runs",
                                           "Open defects"], per_sr or [["N/A - no SRs", 0, 0, 0, 0, 0, "N/A", "N/A", 0]]),
        "## 5. Defects by Severity\n" + S.table(["Severity", "Open", "Fixed", "Closed", "Rejected"], sev),
        "## 6. Open Defects\n" + S.table(["Defect ID", "Severity", "SR ID", "Title", "Status", "Accepted by Client"],
                                        opend or [["N/A - none", "N/A", "N/A", "N/A", "N/A", "N/A"]]),
        "## 7. Execution Mix\n" + S.table(["Execution", "Cases", "Passed", "Flaky in latest run"], mix),
        "## 8. Verdict\n" + vt]))
    return region, unmet, srs


def summary_check(root, rid, write=False):
    f = report_path(root, rid)
    if not f.is_file():
        return report([f"{REPORTS_DIR}/{rid}.md not found"], [])
    text = f.read_text(encoding="utf-8")
    base = baselined_strategy(root)
    if not base:
        return report(["the test strategy is not baselined"], [])
    errs, warns = [], []
    status = (R.field(text, "Status") or "").upper()
    region, unmet, srs = summary_region(root, text, base)
    if write:
        if status == "APPROVED":
            return report([f"{rid} is APPROVED; start a new report instead of regenerating it"], [])
        text = R.replace_regions(text, [region])
        f.write_text(text, encoding="utf-8")
        print(f"Updated sections 2-8 of {f.relative_to(root)}")
    ok, msg = template_check(f)
    if not ok:
        errs.append(msg)
    spans = R.gen_regions(text)
    if not spans or text[spans[0][0]:spans[0][1]] != region:
        errs.append(f"sections 2-8 are out of date (new runs or defects); run: report summary {rid} --write")
    team = R.read_team(root) or {}
    for r in rows(text, r"^##\s+10\."):
        if R.is_na(r.get("Item", "N/A")):
            continue
        if team.get(R.strip_role(r.get("Accepted by", "")).lower()) != "CLIENT":
            errs.append(f"section 10: '{r.get('Item')}' is accepted by {r.get('Accepted by')}; only a CLIENT from the Team table accepts deviations")
    for sid in srs:
        cf = root / CASES_DIR / f"{sid}.md"
        if cf.is_file() and (R.field(cf.read_text(encoding="utf-8"), "Status") or "").upper() != "REVIEWED":
            warns.append(f"{sid}: test cases are not REVIEWED yet")
    if status in ("IN REVIEW", "APPROVED") and unmet:
        errs.append(f"{rid} cannot be {status}: exit criteria not met ({'; '.join(unmet)}) and not accepted by the Client in section 10")
    if (R.field(text, "Test strategy") or "") != f"TEST-STRATEGY v{base[0]}":
        warns.append(f"report refers to {R.field(text, 'Test strategy')}; the baselined strategy is v{base[0]}")
    return report(errs, warns, f"{rid}: OK ({status}; {'exit criteria ALL MET' if not unmet else 'NOT READY'})")


def summary_status(root, rid):
    approved, merged, errs = verified_events(root, f"Report {rid}", "T.2", f"{REPORTS_DIR}/{rid}.md")
    if approved and merged:
        return report(errs, [], f"{rid} approved ({approved}) and merged ({merged})")
    return report(errs + [f"{rid} is not approved yet: review record for gate T.2 (Project Leader, then Client), 'Approved' and "
                          f"'Merged to dev' rows in AUDIT.md with Phase / Stage 'T / Report {rid}'"], [])


# ------------------------------------------------------------------ test data
DATA_DIR = f"{TEST_DIR}/data"
SAFE_EMAIL = re.compile(r"@([A-Za-z0-9-]+\.)*(example\.(com|org|net)|[A-Za-z0-9-]+\.(test|example|invalid|localhost))$", re.I)
TEST_CARDS = {"4111111111111111", "4242424242424242", "5555555555554444", "378282246310005", "4000056655665556"}
SECRET_KEY = re.compile(r"(pass(word)?|pwd|secret|token|api[_-]?key|private[_-]?key)", re.I)


def parse_value(v):
    v = (v or "").strip().strip('"').strip("'")
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return v


def field_requirements(row):
    """[(label, check(value)->bool, expect, shown)] for one SR data row: examples, boundaries, missing."""
    name, _dir, typ, req, cons = row[0], row[1], row[2].upper(), row[3].upper(), row[4]
    valid_ex = row[5] if len(row) > 5 else "N/A"
    invalid_ex = row[6] if len(row) > 6 else "N/A"
    out = []
    if not R.is_na(valid_ex):
        v = parse_value(valid_ex)
        out.append(("valid example", lambda x, v=v: x == v, "VALID", repr(v)))
    if not R.is_na(invalid_ex):
        v = parse_value(invalid_ex)
        out.append(("invalid example", lambda x, v=v: x == v, "INVALID", repr(v)))
    rng = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:-|to|\.\.)\s*(-?\d+(?:\.\d+)?)", cons)
    if typ.startswith("NUMBER") and rng:
        lo, hi = parse_value(rng.group(1)), parse_value(rng.group(2))
        step = 1 if isinstance(lo, int) and isinstance(hi, int) else 0.01
        for lab, val, exp in (("minimum", lo, "VALID"), ("maximum", hi, "VALID"),
                              ("below minimum", round(lo - step, 2), "INVALID"), ("above maximum", round(hi + step, 2), "INVALID")):
            out.append((lab, lambda x, val=val: x == val, exp, repr(val)))
    mx = re.search(r"(?:max(?:imum)?|up to|<=)\s*(\d+)\s*(?:char|characters|chars)?", cons, re.I)
    mn = re.search(r"(?:min(?:imum)?|>=)\s*(\d+)\s*(?:char|characters|chars)?", cons, re.I)
    if typ.startswith("TEXT"):
        if mx:
            n = int(mx.group(1))
            out.append(("maximum length", lambda x, n=n: isinstance(x, str) and len(x) == n, "VALID", f"{n} characters"))
            out.append(("over maximum length", lambda x, n=n: isinstance(x, str) and len(x) == n + 1, "INVALID", f"{n + 1} characters"))
        if mn and int(mn.group(1)) > 0:
            n = int(mn.group(1))
            out.append(("minimum length", lambda x, n=n: isinstance(x, str) and len(x) == n, "VALID", f"{n} characters"))
            out.append(("under minimum length", lambda x, n=n: isinstance(x, str) and len(x) == n - 1, "INVALID", f"{n - 1} characters"))
    if req == "YES":
        out.append(("missing or empty", lambda x: x in (None, ""), "INVALID", "null or empty"))
    return out


def load_data_set(path):
    """(dict with records/inputs/secrets, errors) from a JSON or CSV data set."""
    errs = []
    if path.suffix.lower() == ".json":
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as e:
            return None, [f"{path.name}: not valid JSON ({e})"]
        if not isinstance(d, dict):
            return None, [f"{path.name}: must be a JSON object"]
        for k in ("id", "records", "inputs"):
            if k not in d:
                errs.append(f"{path.name}: missing '{k}'")
        return d, errs
    if path.suffix.lower() == ".csv":
        import csv
        with path.open(encoding="utf-8", newline="") as fh:
            rd = list(csv.DictReader(fh))
        if rd and not {"name", "expect"} <= set(rd[0]):
            errs.append(f"{path.name}: CSV needs the columns 'name' and 'expect'")
        inputs = [{"name": r.get("name"), "expect": (r.get("expect") or "").upper(),
                   "values": {k: (None if v == "" else parse_value(v)) for k, v in r.items() if k not in ("name", "expect")}}
                  for r in rd]
        return {"id": path.stem, "records": {}, "inputs": inputs, "secrets": []}, errs
    return None, [f"{path.name}: format must be .json or .csv"]


def walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, f"{path}[{i}]")
    else:
        yield path, obj


def luhn(s):
    d = [int(c) for c in s][::-1]
    return (sum(d[0::2]) + sum(sum(divmod(2 * x, 10)) for x in d[1::2])) % 10 == 0


def privacy_scan(name, data):
    """Errors for data that does not look synthetic or that holds secrets."""
    errs = []
    for path, v in walk(data):
        if path.startswith("secrets"):
            continue  # the list of environment variable names, not values
        key = path.split(".")[-1].split("[")[0]
        if isinstance(v, str):
            if "{{" in v:
                errs.append(f"{name}: {path} still has a placeholder")
            for em in re.findall(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", v):
                if not SAFE_EMAIL.search(em):
                    errs.append(f"{name}: {path} email '{em}' is not on a reserved test domain "
                                "(example.com/org/net, *.test, *.example, *.invalid)")
            for num in re.findall(r"\b\d[\d -]{11,22}\d\b", v):
                digits = re.sub(r"\D", "", num)
                if 13 <= len(digits) <= 19 and luhn(digits) and digits not in TEST_CARDS:
                    errs.append(f"{name}: {path} looks like a real card number; use a published test card number")
        if SECRET_KEY.search(key) and v not in (None, "") and not (isinstance(v, str) and re.match(r"^\$\{?[A-Z0-9_]+\}?$", v)):
            errs.append(f"{name}: {path} holds a secret value; reference an environment variable (e.g. \"${{{key.upper()}}}\") "
                        "and list it in DATA.md section 3")
    return errs


def data_region(root, sid, folder):
    st = sr_text(root, sid)
    sets = {}
    for f in sorted(folder.glob(f"{sid}-TD*.*")) if folder.is_dir() else []:
        d, _ = load_data_set(f)
        if d:
            sets[f.stem] = d
    rows_out = []
    for r in R.section_rows(st, 8):
        if len(r) >= 5 and not R.is_na(r[0]) and r[1].upper() in ("IN", "IN-OUT") and not R.is_na(r[4]):
            reqs = field_requirements(r)
            present, missing = [], []
            for lab, chk, exp, shown in reqs:
                hit = any(inp.get("expect", "").upper() == exp and r[0] in (inp.get("values") or {})
                          and chk((inp.get("values") or {}).get(r[0])) for d in sets.values() for inp in d.get("inputs", []))
                (present if hit else missing).append(f"{lab} {shown} ({exp})")
            rows_out.append([f"DATA:{r[0]}", "; ".join(f"{l} {s} ({e})" for l, _, e, s in reqs), "; ".join(present) or "NONE",
                             "; ".join(missing) or "NONE"])
    body = S.table(["Field", "Required values", "Present in data", "Missing"],
                   rows_out or [["N/A - no constrained input fields", "N/A", "N/A", "NONE"]])
    return S.gen("## 4. Field Coverage\n" + body)


def data_init(root, sid):
    folder = root / DATA_DIR / sid
    if (folder / "DATA.md").is_file():
        return report([f"{DATA_DIR}/{sid}/DATA.md already exists"], [])
    cf = root / CASES_DIR / f"{sid}.md"
    if not cf.is_file():
        return report([f"write the test cases first ({CASES_DIR}/{sid}.md, Part 2)"], [])
    code, reg = S.registry(root)
    ctext = cf.read_text(encoding="utf-8")
    cases = [c for c in parse_cases(ctext) if c["f"].get("Status", "").upper() == "ACTIVE"]
    td = f"{sid}-TD01"
    st = sr_text(root, sid)
    inputs = []
    for r in R.section_rows(st, 8):
        if len(r) >= 5 and not R.is_na(r[0]) and r[1].upper() in ("IN", "IN-OUT") and not R.is_na(r[4]):
            for lab, chk, exp, shown in field_requirements(r):
                inputs.append({"name": f"{r[0]} {lab}", "values": {r[0]: "{{VALUE: " + shown + "}}"}, "expect": exp})
    ids, _ = S.sr_design(root, sid)
    db = (root / R.DESIGN_DIR / "DB.md")
    tables_ = {}
    if db.is_file():
        for r in rows(db.read_text(encoding="utf-8"), r"^##\s+5\."):
            if r.get("Entity ID") in ids:
                tables_[r.get("Table or collection")] = [{"{{COLUMN}}": "{{SYNTHETIC_VALUE}}"}]
    data = {"id": td, "description": "{{WHAT THIS DATA SET PROVIDES}}", "records": tables_ or {"{{TABLE}}": [{"{{COLUMN}}": "{{SYNTHETIC_VALUE}}"}]},
            "inputs": inputs, "secrets": []}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{td}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tpl = (TEMPLATES / "TPL-TESTDATA.md").read_text(encoding="utf-8")
    who = subprocess.run(["git", "-C", str(root), "config", "user.name"], capture_output=True, text=True).stdout.strip()
    role = (R.read_team(root) or {}).get(who.lower(), "ROLE") if who else "ROLE"
    for k, v in {"SR_ID": sid, "SR_TITLE": reg[sid]["Title"],
                 "docs/test/cases/SR_ID.md vX.Y": f"{CASES_DIR}/{sid}.md v{R.field(ctext, 'Version') or '?'}",
                 "DRAFT / READY FOR REVIEW / REVIEWED": "DRAFT", "NAME (ROLE)": f"{who or '{{NAME}}'} ({role})",
                 "YYYY-MM-DD": str(datetime.date.today()), "CHANGE": "Initial draft", "N/A - test data": "N/A - test data"}.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    tpl = tpl.replace("{{X.Y}}", "0.1")
    tpl = S.set_rows(tpl, r"^##\s+2\.", [[td, "{{PURPOSE}}", f"{td}.json", "JSON", "; ".join(c["id"] for c in cases),
                                          "{{SETUP_METHOD}}", "{{TEARDOWN_METHOD}}"]])
    tpl = S.set_rows(tpl, r"^##\s+3\.", [["N/A - none", "N/A", "N/A"]])
    tpl = R.replace_regions(tpl, [data_region(root, sid, folder)])
    (folder / "DATA.md").write_text(tpl, encoding="utf-8")
    linked = ctext.replace("| Test data | PENDING - Part 3 |", f"| Test data | {td} |")
    if linked != ctext:
        cf.write_text(linked, encoding="utf-8")
    print(f"Wrote {DATA_DIR}/{sid}/DATA.md and {td}.json (skeleton: {len(inputs)} inputs, {len(tables_)} table(s)); "
          f"linked {ctext.count('| Test data | PENDING - Part 3 |')} test case(s) to {td}. Fill the synthetic values with the AI, then --write and --check.")
    return 0


def data_check(root, sid, write=False):
    folder = root / DATA_DIR / sid
    f = folder / "DATA.md"
    if not f.is_file():
        return report([f"{DATA_DIR}/{sid}/DATA.md not found; create it with: test_tools.py data {sid} --init"], [])
    text = f.read_text(encoding="utf-8")
    region = data_region(root, sid, folder)
    if write:
        new = R.replace_regions(text, [region])
        if new is None:
            return report([f"{f.relative_to(root)}: GENERATED markers missing or altered"], [])
        f.write_text(new, encoding="utf-8")
        text = new
        print(f"Updated section 4 of {f.relative_to(root)}")
    errs, warns = [], []
    ok, msg = template_check(f)
    if not ok:
        errs.append(msg)
    spans = R.gen_regions(text)
    if not spans or text[spans[0][0]:spans[0][1]] != region:
        errs.append(f"section 4 is out of date; run: test_tools.py data {sid} --write")
    listed = {r.get("TD ID"): r for r in rows(text, r"^##\s+2\.")}
    secrets_listed = {r.get("Variable") for r in rows(text, r"^##\s+3\.") if not R.is_na(r.get("Variable", "N/A"))}
    files = {p.stem: p for p in folder.glob(f"{sid}-TD*.*")}
    for td, r in listed.items():
        if not re.match(rf"^{re.escape(sid)}-TD\d{{2}}$", td or ""):
            errs.append(f"section 2: data set ID '{td}' must be {sid}-TD##"); continue
        p = folder / r.get("File", "")
        if not p.is_file():
            errs.append(f"{td}: file {r.get('File')} not found in {DATA_DIR}/{sid}/"); continue
        if p.stem != td:
            errs.append(f"{td}: file name must be {td}.json or {td}.csv")
        if r.get("Format", "").upper() != p.suffix.lstrip(".").upper():
            errs.append(f"{td}: Format {r.get('Format')} does not match the file {p.name}")
        d, e = load_data_set(p)
        errs += e
        if d:
            if d.get("id", td) != td:
                errs.append(f"{p.name}: 'id' must be {td}")
            for inp in d.get("inputs", []):
                if str(inp.get("expect", "")).upper() not in ("VALID", "INVALID"):
                    errs.append(f"{p.name}: input '{inp.get('name')}' expect must be VALID or INVALID")
            for s in d.get("secrets", []) or []:
                if s not in secrets_listed:
                    errs.append(f"{p.name}: secret variable {s} is not listed in DATA.md section 3")
            errs += privacy_scan(p.name, d)
    for stem in files:
        if stem not in listed:
            errs.append(f"{files[stem].name} is not listed in DATA.md section 2")
    cf = root / CASES_DIR / f"{sid}.md"
    cases = parse_cases(cf.read_text(encoding="utf-8")) if cf.is_file() else []
    used = set()
    for c in cases:
        if c["f"].get("Status", "").upper() != "ACTIVE":
            continue
        v = c["f"].get("Test data", "")
        if v.startswith("PENDING"):
            errs.append(f"{c['id']}: test data is still PENDING - Part 3")
            continue
        for x in split_ids(v):
            used.add(x)
            if x not in listed:
                errs.append(f"{c['id']}: test data {x} is not a data set of {sid}")
            elif c["id"] not in split_ids(listed[x].get("Used by")):
                errs.append(f"{x}: 'Used by' must list {c['id']}")
    for td in listed:
        if td not in used:
            warns.append(f"{td} is not used by any active test case")
    for r in [x for x in region.splitlines() if x.startswith("| DATA:")]:
        c = R.cells(r)
        if c[3] != "NONE":
            errs.append(f"{c[0]}: data sets lack {c[3]}")
    return report(errs, warns, f"{DATA_DIR}/{sid}: OK ({len(listed)} data set(s))")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    rp = sub.add_parser("report")
    rp.add_argument("kind", choices=["sr", "summary"])
    rp.add_argument("target", nargs="?")
    rp.add_argument("--new", action="store_true")
    rp.add_argument("--scope")
    rp.add_argument("--write", action="store_true")
    rp.add_argument("--check", action="store_true")
    rp.add_argument("--status", action="store_true")
    df = sub.add_parser("defect")
    df.add_argument("ids", nargs="*")
    df.add_argument("--draft", action="store_true")
    df.add_argument("--confirm", action="store_true")
    df.add_argument("--notified", action="store_true")
    df.add_argument("--channel")
    df.add_argument("--target")
    df.add_argument("--ref")
    df.add_argument("--fixed", action="store_true")
    df.add_argument("--fix")
    df.add_argument("--close", action="store_true")
    df.add_argument("--run")
    df.add_argument("--reject", action="store_true")
    df.add_argument("--reason")
    df.add_argument("--check", action="store_true")
    df.add_argument("--register", action="store_true")
    rn = sub.add_parser("run")
    rn.add_argument("run_id", nargs="?")
    rn.add_argument("--new", action="store_true")
    rn.add_argument("--scope")
    rn.add_argument("--purpose", default="SR TEST")
    rn.add_argument("--env")
    rn.add_argument("--build")
    rn.add_argument("--import", dest="imp", metavar="SYSTEM")
    rn.add_argument("--junit")
    rn.add_argument("--manifest")
    rn.add_argument("--evidence-base")
    rn.add_argument("--write", action="store_true")
    rn.add_argument("--check", action="store_true")
    rn.add_argument("--hash", metavar="FILE")
    sc = sub.add_parser("scripts")
    sc.add_argument("sr", nargs="?")
    gs = sc.add_mutually_exclusive_group(required=True)
    gs.add_argument("--sync-config", action="store_true")
    gs.add_argument("--init", metavar="SYSTEM")
    gs.add_argument("--check", action="store_true")
    au = sub.add_parser("automate")
    au.add_argument("sr")
    ga = au.add_mutually_exclusive_group(required=True)
    ga.add_argument("--suggest", action="store_true")
    ga.add_argument("--confirm", action="store_true")
    au.add_argument("--all", action="store_true", help="with --suggest: re-suggest cases that are already decided")
    dp = sub.add_parser("data")
    dp.add_argument("sr")
    gd = dp.add_mutually_exclusive_group(required=True)
    gd.add_argument("--init", action="store_true")
    gd.add_argument("--write", action="store_true")
    gd.add_argument("--check", action="store_true")
    c = sub.add_parser("cases")
    c.add_argument("sr")
    gc = c.add_mutually_exclusive_group(required=True)
    gc.add_argument("--init", action="store_true")
    gc.add_argument("--write", action="store_true")
    gc.add_argument("--check", action="store_true")
    s = sub.add_parser("strategy")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--init", action="store_true")
    g.add_argument("--check", action="store_true")
    g.add_argument("--status", action="store_true")
    a = ap.parse_args()
    if a.root:
        root = Path(a.root).resolve()
    else:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        root = Path(top.stdout.strip()) if top.returncode == 0 else Path.cwd()
    if a.cmd == "report":
        if a.kind == "sr":
            return report_sr(root, a.target) if a.target else report(["report sr needs an SR ID"], [])
        if a.new:
            return summary_new(root, a.scope)
        if not a.target:
            return report(["give a report ID, or --new"], [])
        if a.status:
            return summary_status(root, a.target)
        return summary_check(root, a.target, write=a.write)
    if a.cmd == "defect":
        if a.register:
            return defect_register(root)
        if a.draft:
            if len(a.ids) != 2:
                return report(["defect --draft needs <RUN ID> <TC ID>"], [])
            return defect_draft(root, a.ids[0], a.ids[1])
        if len(a.ids) != 1:
            return report(["give one defect ID"], [])
        if a.check:
            return defect_check(root, a.ids[0])
        return defect_action(root, a.ids[0], a)
    if a.cmd == "run":
        if a.hash:
            print(sha256_file(a.hash)); return 0
        if a.new:
            if not (a.scope and a.env):
                return report(["run --new needs --scope <SR IDs> and --env <environment>"], [])
            return run_new(root, a.scope, a.purpose, a.env, a.build)
        if not a.run_id:
            return report(["give a run ID, or --new"], [])
        if a.imp:
            return run_import(root, a.run_id, a.imp, a.junit, a.manifest, a.evidence_base)
        return run_check(root, a.run_id, write=a.write)
    if a.cmd == "scripts":
        if a.sync_config:
            return sync_config(root)
        if a.init:
            return scripts_init(root, a.init)
        if not a.sr:
            return report(["scripts --check needs an SR ID"], [])
        return scripts_check(root, a.sr)
    if a.cmd == "automate":
        return automate(root, a.sr, "confirm" if a.confirm else "suggest", a.all)
    if a.cmd == "data":
        return data_init(root, a.sr) if a.init else data_check(root, a.sr, write=a.write)
    if a.cmd == "cases":
        return cases_init(root, a.sr) if a.init else cases_check(root, a.sr, write=a.write)
    if a.cmd == "strategy":
        return strategy_init(root) if a.init else strategy_check(root) if a.check else strategy_status(root)


if __name__ == "__main__":
    sys.exit(main())
