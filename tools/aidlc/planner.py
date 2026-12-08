#!/usr/bin/env python3
"""AIDLC master planner (Phase 2 Stage 3), used through: id_registry.py plan ...

Computes, from the approved SRs, SIZING.md, TEAM-CAPACITY.md, SR dependencies,
design links and CRS priorities:
  effective priorities (with inheritance), dependencies (explicit + implied by
  the first-SR rule), critical path, a day-level schedule (assignee or pair,
  start, finish, cycle), cycle loading, a Mermaid Gantt chart, plan issues and
  the forecast compared with the frozen baseline. Standard library only.
"""
import datetime
import itertools
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import id_registry as R

PLAN_PATH = "docs/plan/MASTER-PLAN.md"
BASELINE_DIR = "docs/plan/baseline"
RANK = {"MUST": 3, "SHOULD": 2, "COULD": 1, "WON'T": 0}
NAME = {v: k for k, v in RANK.items()}
IMPLIED = {"API": "CONTRACT", "ENT": "HARD", "INT": "HARD", "EVT": "HARD"}
D1 = datetime.timedelta(days=1)


# ------------------------------------------------------------------ inputs
def rows(text, title):
    return [r for r in (R.rows_by_title(text, title) or []) if r and not R.is_na(r[0])]


def load_team(root):
    f = root / R.TEAM_PATH
    if not f.is_file():
        return None, [f"{R.TEAM_PATH} not found (Phase 2 Stage 1)"]
    t = f.read_text(encoding="utf-8")
    st = {r[0]: r[1] for r in (R.rows_by_title(t, "Cycle Settings") or []) if len(r) >= 2}
    try:
        cfg = {"weeks": int(st["Cycle length (weeks)"]), "start": R.parse_date(st["Cycle 1 start"]),
               "horizon": R.parse_date(st["Planning horizon end"]), "wd": R.parse_workdays(st["Working days"]),
               "hours": float(st["Hours per day"]), "focus": float(st["Focus factor"]),
               "reserve": float(st["Integration reserve (%)"])}
    except (KeyError, ValueError, TypeError):
        return None, [f"{R.TEAM_PATH}: cycle settings are incomplete or invalid; run capacity --check"]
    people = {}
    for r in rows(t, "Team Members"):
        if len(r) < 5:
            continue
        people[r[0]] = {"skills": {x.strip().upper() for x in r[1].split(";") if x.strip()},
                        "alloc": float(r[2].rstrip("%") or 0) / 100,
                        "from": R.parse_date(r[3]), "to": cfg["horizon"] if R.is_na(r[4]) else R.parse_date(r[4]),
                        "leave": set()}
    cfg["holidays"] = {R.parse_date(r[0]) for r in rows(t, "Holidays") if R.parse_date(r[0])}
    for r in rows(t, "Planned Leave"):
        a, b = (R.parse_date(r[1]), R.parse_date(r[2])) if len(r) >= 3 else (None, None)
        if r[0] in people and a and b:
            d = a
            while d <= b:
                people[r[0]]["leave"].add(d); d += D1
    return (cfg, people), []


def cycles_of(cfg):
    out, n, cs = [], 1, cfg["start"]
    while cs <= cfg["horizon"]:
        ce = min(cs + datetime.timedelta(days=7 * cfg["weeks"] - 1), cfg["horizon"])
        out.append((n, cs, ce)); n += 1; cs = ce + D1
    return out


def load_sizing(root):
    f = root / R.SIZE_PATH
    if not f.is_file():
        return {}
    out = {}
    for r in rows(f.read_text(encoding="utf-8"), "Effort per SR"):
        if len(r) >= 6:
            try:
                out[r[0]] = {"cx": r[2].upper(), "hours": float(r[3]),
                             "skills": {x.strip().upper() for x in r[5].split(";") if x.strip() and not R.is_na(x)}}
            except ValueError:
                pass
    return out


def design_links(root):
    links = defaultdict(lambda: defaultdict(set))
    ddir = root / R.DESIGN_DIR
    notes = {}
    for name in ("ARCHITECTURE.md", "UI-UX.md", "API.md", "DB.md"):
        f = ddir / name
        if not f.is_file():
            continue
        t = f.read_text(encoding="utf-8")
        for r in rows(t, "SR Coverage"):
            for cell in r[1:]:
                for x in R.design_ids(cell):
                    links[r[0]][R.DESIGN_ID.match(x).group(1)].add(x)
        for title, col in (("Entity Inventory", 6), ("Endpoint Inventory", 5)):
            for r in rows(t, title):
                if len(r) > col:
                    m = re.search(r"\((\S+-SR-\d{2}-\d{3})\)", r[col])
                    if m:
                        notes[r[0]] = m.group(1)
    return links, notes


# ------------------------------------------------------------------ planning
def build_plan(root, reg, text):
    """Return (generated region, issues[(severity, text)], data dict)."""
    issues = []
    loaded, errs = load_team(root)
    if errs:
        return None, [("BLOCKING", e) for e in errs], {}
    cfg, people = loaded
    plan_from = R.parse_date(R.field(text, "Plan from") or "") or cfg["start"]
    sizing = load_sizing(root)
    srs = sorted([i for i, r in reg.items() if R.id_type(i) == "SR" and r["Status"] == "Approved"], key=R.natkey)

    # delivery status
    status, assignee_of, remaining = {}, {}, {}
    for r in rows(text, "Delivery Status"):
        if len(r) >= 4 and r[0] in reg:
            status[r[0]] = r[1].upper()
            if r[1].upper() == "IN PROGRESS":
                assignee_of[r[0]] = [x.strip() for x in r[2].split("+")]
                try:
                    remaining[r[0]] = float(r[3])
                except ValueError:
                    issues.append(("BLOCKING", f"{r[0]} is IN PROGRESS but has no valid remaining hours"))
    done = {s for s, v in status.items() if v == "DONE"}

    # CRS priorities and adjustments
    def epic_prio(e):
        f = root / R.CRS_DIR / f"{e}.md"
        v = (R.field(f.read_text(encoding="utf-8"), "Priority") or "").upper() if f.is_file() else ""
        return v if v in RANK else None
    base, adjusted = {}, {}
    for s in srs:
        p = epic_prio(reg[s]["Parent"])
        if p is None:
            issues.append(("BLOCKING", f"{reg[s]['Parent']} has no valid Priority (MUST/SHOULD/COULD/WON'T)")); p = "SHOULD"
        base[s] = p
    for r in rows(text, "SR Priorities"):
        if r[0] not in base:
            issues.append(("BLOCKING", f"SR Priorities cites {r[0]}, which is not an approved SR")); continue
        if len(r) < 2 or r[1].upper() not in RANK:
            issues.append(("BLOCKING", f"{r[0]} priority must be MUST, SHOULD, COULD or WON'T")); continue
        if r[0] in done:
            issues.append(("INFO", f"priority for {r[0]} ignored: it is DONE")); continue
        if status.get(r[0]) == "IN PROGRESS":
            issues.append(("WARNING", f"priority change for {r[0]} ignored: it is IN PROGRESS (finish what is started)")); continue
        adjusted[r[0]] = r[1].upper()

    # explicit dependencies
    deps = []  # (succ, pred, type, origin)
    for s in srs:
        f = root / R.SRS_DIR / f"{s}.md"
        if not f.is_file():
            continue
        for r in R.section_rows(f.read_text(encoding="utf-8"), 12):
            if len(r) >= 3 and R.id_type(r[0]) == "SR" and r[2].upper() in ("HARD", "CONTRACT"):
                if r[0] in base:
                    deps.append((s, r[0], r[2].upper(), "SR"))
                else:
                    issues.append(("WARNING", f"{s} depends on {r[0]}, which is not an approved SR"))
    milestones = {}
    for r in rows(text, "External Milestones"):
        if len(r) >= 6:
            due = R.parse_date(r[3])
            for s in R.ANY_ID.findall(r[5]):
                if s in base:
                    milestones.setdefault(s, []).append((r[0], due))
                    deps.append((s, r[0], "MILESTONE", "MILESTONE"))

    def inherit(edges):
        eff = {s: RANK[adjusted.get(s, base[s])] for s in srs}
        changed, src = True, defaultdict(set)
        while changed:
            changed = False
            for s, p, t, o in edges:
                if t in ("HARD", "CONTRACT") and p in eff and eff[s] > eff[p] and s not in done:
                    eff[p] = eff[s]; src[p].add(s); changed = True
        return eff, src

    eff, src = inherit(deps)
    # implied first-SR dependencies
    links, notes = design_links(root)
    users = defaultdict(list)
    for s in srs:
        if NAME[eff[s]] == "WON'T":
            continue
        for kind in IMPLIED:
            for x in links.get(s, {}).get(kind, ()):
                users[x].append(s)
    first = {}
    for x, us in users.items():
        us = sorted(us, key=lambda s: (-eff[s], R.natkey(s)))
        first[x] = us[0]
        kind = R.DESIGN_ID.match(x).group(1)
        for u in us[1:]:
            if u not in done and not any(d[0] == u and d[1] == us[0] for d in deps):
                deps.append((u, us[0], IMPLIED[kind], f"IMPLIED ({x})"))
        if x in notes and notes[x] != us[0]:
            issues.append(("INFO", f"first SR for {x} is now {us[0]} (design inventory names {notes[x]}); update the inventory note"))
    eff, src = inherit(deps)
    for s, p in adjusted.items():
        inherited = max([eff[d] for d, pp, t, o in deps if pp == s and t in ("HARD", "CONTRACT") and d not in done] or [0])
        if RANK[p] < inherited:
            issues.append(("BLOCKING", f"{s} cannot be set to {p}: {NAME[inherited]} SRs depend on it"))

    wont = {s for s in srs if NAME[eff[s]] == "WON'T"}
    for s, p, t, o in deps:
        if p in wont and s not in wont and t in ("HARD", "CONTRACT"):
            issues.append(("BLOCKING", f"{p} is WON'T but {s} ({NAME[eff[s]]}) depends on it"))
    active = [s for s in srs if s not in done and s not in wont]
    for s in active:
        if s not in sizing:
            issues.append(("BLOCKING", f"{s} is not in SIZING.md; regenerate sizing"))
    active = [s for s in active if s in sizing]
    hours = {s: remaining.get(s, sizing[s]["hours"]) for s in active}

    # dependency loop
    graph = defaultdict(set)
    for s, p, t, o in deps:
        if t in ("HARD", "CONTRACT") and s in hours and p in hours:
            graph[s].add(p)
    state, loop = {}, []
    def dfs(n, path):
        state[n] = 1
        for m in graph[n]:
            if state.get(m) == 1 and not loop:
                loop.extend(path[path.index(m):] + [m])
            elif m not in state:
                dfs(m, path + [m])
        state[n] = 2
    for s in active:
        if s not in state:
            dfs(s, [s])
    if loop:
        issues.append(("BLOCKING", "dependency loop: " + " -> ".join(loop)))
        return render(root, text, cfg, reg, srs, base, adjusted, src, eff, deps, {}, {}, {}, [], issues, plan_from, people, done), issues, {}

    # working calendar from plan_from
    days, d = [], plan_from
    while d <= cfg["horizon"]:
        if d.weekday() in cfg["wd"] and d not in cfg["holidays"]:
            days.append(d)
        d += D1
    def day_index(date):
        return next((i for i, x in enumerate(days) if x >= date), len(days))
    daily = cfg["hours"] * cfg["focus"]

    # critical path (working days, nominal full-time)
    dur = {s: hours[s] / daily for s in active}
    order, seen = [], set()
    def topo(n):
        if n in seen:
            return
        seen.add(n)
        for m in graph[n]:
            topo(m)
        order.append(n)
    for s in active:
        topo(s)
    ES, EF = {}, {}
    for s in order:
        es = 0.0
        for ms, due in milestones.get(s, []):
            if due:
                es = max(es, float(day_index(due)))
        for p in graph[s]:
            t = next(t for ss, pp, t, o in deps if ss == s and pp == p and t in ("HARD", "CONTRACT"))
            es = max(es, EF[p] if t == "HARD" else EF[p] - dur[s])
        ES[s], EF[s] = es, es + dur[s]
    end = max(EF.values(), default=0.0)
    succ = defaultdict(list)
    for s in active:
        for p in graph[s]:
            succ[p].append(s)
    LS, LF = {}, {}
    for s in reversed(order):
        lf = end
        for q in succ[s]:
            t = next(t for ss, pp, t, o in deps if ss == q and pp == s and t in ("HARD", "CONTRACT"))
            lf = min(lf, LS[q] if t == "HARD" else LF[q])
        LF[s], LS[s] = lf, lf - dur[s]
    slack = {s: max(0.0, LS[s] - ES[s]) for s in active}
    dependents = {}
    def all_dependents(s):
        if s not in dependents:
            out = set()
            for q in succ[s]:
                out |= {q} | all_dependents(q)
            dependents[s] = out
        return dependents[s]
    shared_first = set(first.values())
    risk = {s: int(sizing[s]["cx"] == "HIGH" or s in shared_first) for s in active}

    # capacity per person per day (after integration reserve)
    cap = {}
    for name, p in people.items():
        cap[name] = [0.0 if (p["from"] and day < p["from"]) or (p["to"] and day > p["to"]) or day in p["leave"]
                     else cfg["hours"] * p["alloc"] * cfg["focus"] * (1 - cfg["reserve"] / 100) for day in days]
    cap0 = {n: list(v) for n, v in cap.items()}

    pins = {}
    for r in rows(text, "Assignment Constraints"):
        if r[0] not in base:
            issues.append(("BLOCKING", f"Assignment Constraints cites {r[0]}, which is not an approved SR")); continue
        names = [x.strip() for x in r[1].split("+") if x.strip()]
        bad = [n for n in names if n not in people]
        if bad or not 1 <= len(names) <= 2:
            issues.append(("BLOCKING", f"{r[0]} pin must name one person or a pair from TEAM-CAPACITY (found {r[1]!r})")); continue
        split = None
        if len(r) > 2 and not R.is_na(r[2]) and r[2].upper() != "EVEN":
            try:
                split = {k.strip(): float(v) for k, v in (re.match(r"(.+?)\s+([\d.]+)$", x.strip()).groups() for x in r[2].split(";"))}
            except (AttributeError, ValueError):
                issues.append(("BLOCKING", f"{r[0]} split must be EVEN or 'Name hours; Name hours'"))
        pins[r[0]] = (names, split)
    for s, names in assignee_of.items():
        if s in hours and s not in pins:
            pins[s] = (names, None)

    def consume(name, h, s0, commit=False):
        """Hours h for one person from day s0; return (start, finish) indexes or None."""
        left, first_d, i = h, None, s0
        arr = cap[name]
        plan = []
        while left > 1e-9 and i < len(days):
            take = min(left, arr[i])
            if take > 1e-9:
                plan.append((i, take)); left -= take
                if first_d is None:
                    first_d = i
            i += 1
        if left > 1e-9:
            return None
        if commit:
            for i, take in plan:
                arr[i] -= take
        return first_d, plan[-1][0], plan

    def place(s, names, split, s0, commit=False):
        if len(names) == 1:
            r = consume(names[0], hours[s], s0, commit)
            return None if r is None else (r[0], r[1], {names[0]: r[2]})
        parts = split or {n: hours[s] / 2 for n in names}
        res, plans = [], {}
        for n in names:
            r = consume(n, parts.get(n, hours[s] / 2), s0, commit)
            if r is None:
                return None
            res.append(r); plans[n] = r[2]
        return min(x[0] for x in res), max(x[1] for x in res), plans

    sched, placed_by, started_epics = {}, {}, set()
    pending = set(hours)
    unscheduled = {}
    while pending:
        ready = [s for s in pending if all(p not in pending for p in graph[s])]
        if not ready:
            break
        def key(s):
            return (-eff[s], -int(s in remaining), -int(s in pins), round(slack[s], 3), -len(all_dependents(s)),
                    -risk[s], -int(reg[s]["Parent"] in started_epics), R.natkey(s))
        ready.sort(key=key)
        s = ready[0]
        labels = ["Priority " + NAME[eff[s]], "Carry-over", "Pinned", "Critical path / slack", "Unblocks other SRs",
                  "Risk first", "CRS in progress", "SR ID"]
        if len(ready) == 1:
            placed_by[s] = "Only ready SR"
        else:
            k1, k2 = key(s), key(ready[1])
            placed_by[s] = next((labels[i] for i in range(len(k1)) if k1[i] != k2[i]), "SR ID")
        pending.discard(s)
        s0 = 0
        for ms, due in milestones.get(s, []):
            if due:
                s0 = max(s0, day_index(due))
        for p in graph[s]:
            t = next(t for ss, pp, t, o in deps if ss == s and pp == p and t in ("HARD", "CONTRACT"))
            if t == "HARD":
                if p in sched:
                    s0 = max(s0, sched[p][1] + 1)
                elif p in unscheduled:
                    s0 = len(days)
        need = sizing[s]["skills"]
        options = []
        if s in pins:
            names, split = pins[s]
            options = [(names, split)]
        else:
            singles = [([n], None) for n, p in sorted(people.items()) if need <= p["skills"]]
            options = singles or [([a, b], None) for a, b in itertools.combinations(sorted(people), 2)
                                  if need <= people[a]["skills"] | people[b]["skills"]]
            if not options:
                issues.append(("BLOCKING", f"skill gap: nobody or no pair has {'; '.join(sorted(need))} for {s}"))
                unscheduled[s] = "skill gap"; continue
        best = None
        for names, split in options:
            r = place(s, names, split, s0)
            if r and (best is None or (r[1], r[0]) < (best[1][1], best[1][0])):
                best = ((names, split), r)
        if best is None:
            sev = "BLOCKING" if NAME[eff[s]] == "MUST" else "WARNING"
            issues.append((sev, f"{s} ({NAME[eff[s]]}) does not fit before the horizon {cfg['horizon']}"))
            unscheduled[s] = "beyond horizon"; continue
        (names, split), _ = best
        st, fi, plans = place(s, names, split, s0, commit=True)
        for p in graph[s]:
            t = next(t for ss, pp, t, o in deps if ss == s and pp == p and t in ("HARD", "CONTRACT"))
            if t == "CONTRACT" and p in sched:
                fi = max(fi, sched[p][1])
        sched[s] = (st, fi, " + ".join(names), plans)
        started_epics.add(reg[s]["Parent"])
    for s in pending:
        unscheduled.setdefault(s, "blocked by an unscheduled dependency")
        issues.append(("BLOCKING" if NAME[eff[s]] == "MUST" else "WARNING", f"{s} cannot be scheduled: a dependency is unscheduled"))
    for s, lst in milestones.items():
        for ms, due in lst:
            if due and due > cfg["horizon"]:
                issues.append(("WARNING", f"{ms} is due {due}, after the horizon; {s} cannot start in time"))
    for s in srs:
        if src.get(s):
            issues.append(("INFO", f"{s} raised to {NAME[eff[s]]} by inheritance (needed by {'; '.join(sorted(src[s], key=R.natkey))})"))
    data = {"days": days, "cycles": cycles_of(cfg), "cap0": cap0, "cap": cap, "sched": sched, "unscheduled": unscheduled,
            "ES": ES, "EF": EF, "LS": LS, "LF": LF, "slack": slack, "dur": dur, "placed_by": placed_by,
            "milestones": milestones, "hours": hours}
    region = render(root, text, cfg, reg, srs, base, adjusted, src, eff, deps, data, sizing, remaining, active,
                    issues, plan_from, people, done)
    return region, issues, data


# ------------------------------------------------------------------ output
def render(root, text, cfg, reg, srs, base, adjusted, src, eff, deps, data, sizing, remaining, active, issues,
           plan_from, people, done):
    na = lambda n: "| " + " | ".join(["N/A - none"] + ["N/A"] * (n - 1)) + " |"
    pri = [f"| {s} | {base[s]} | {adjusted.get(s, 'N/A')} | {'; '.join(sorted(src.get(s, ()), key=R.natkey)) or 'N/A'} | {NAME[eff[s]]} |"
           for s in srs]
    dep_rows = [f"| {s} | {p} | {t} | {o} |" for s, p, t, o in sorted(deps, key=lambda d: (R.natkey(d[0]), R.natkey(d[1])))]
    sched = data.get("sched", {})
    days = data.get("days", [])
    cyc = data.get("cycles", [])
    def cycle_of(date):
        return next((n for n, a, b in cyc if a <= date <= b), "N/A")
    cp = []
    for s in sorted(data.get("ES", {}), key=lambda s: (data["ES"][s], R.natkey(s))):
        sl = data["slack"][s]
        cp.append(f"| {s} | {data['dur'][s]:.1f} | {data['ES'][s]:.1f} | {data['EF'][s]:.1f} | {data['LS'][s]:.1f} | "
                  f"{data['LF'][s]:.1f} | {sl:.1f} | {'YES' if sl < 0.05 else 'NO'} |")
    sch = []
    for s in sorted(list(sched) + list(data.get("unscheduled", {})), key=R.natkey):
        st = "IN PROGRESS" if s in remaining else "NOT STARTED"
        if s in sched:
            a, b, who, _ = sched[s]
            sch.append(f"| {s} | {reg[s]['Parent']} | {NAME[eff[s]]} | {st} | {who} | {data['hours'][s]:g} | {days[a]} | {days[b]} | "
                       f"{cycle_of(days[b])} | {data['placed_by'].get(s, 'N/A')} |")
        else:
            sch.append(f"| {s} | {reg[s]['Parent']} | {NAME[eff[s]]} | UNSCHEDULED | N/A | {data['hours'].get(s, 0):g} | N/A | N/A | N/A | "
                       f"{data['unscheduled'][s]} |")
    load = []
    for n, a, b in cyc:
        idx = [i for i, d in enumerate(days) if a <= d <= b]
        plannable = sum(data["cap0"][p][i] for p in data["cap0"] for i in idx)
        planned = sum(data["cap0"][p][i] - data["cap"][p][i] for p in data["cap"] for i in idx)
        fin = sum(1 for s, v in sched.items() if a <= days[v[1]] <= b)
        util = f"{round(100 * planned / plannable)}%" if plannable else "N/A"
        load.append(f"| {n} | {a} | {b} | {fin} | {planned:.1f} | {plannable:.1f} | {util} |")
    gantt = ["gantt", "  dateFormat YYYY-MM-DD", "  axisFormat %d %b", f"  title Master plan from {plan_from}"]
    by_epic = defaultdict(list)
    for s, (a, b, who, _) in sched.items():
        by_epic[reg[s]["Parent"]].append(s)
    for e in sorted(by_epic, key=R.natkey):
        gantt.append(f"  section {e}")
        for s in sorted(by_epic[e], key=lambda s: sched[s][0]):
            a, b, who, _ = sched[s]
            crit = "crit, " if data["slack"].get(s, 1) < 0.05 else ""
            gantt.append(f"  {s} ({who}) :{crit}{s.replace('-', '_')}, {days[a]}, {days[b] + D1}")
    ms_lines = sorted({(ms, due) for lst in data.get("milestones", {}).values() for ms, due in lst if due})
    if ms_lines:
        gantt.append("  section Milestones")
        gantt += [f"  {ms} :milestone, {ms.replace('-', '_')}, {due}, 0d" for ms, due in ms_lines]
    if not sched:
        gantt.append("  section Plan\n  No SRs scheduled :milestone, none, " + str(plan_from) + ", 0d")
    sev_order = {"BLOCKING": 0, "WARNING": 1, "INFO": 2}
    iss = [f"| {s} | {t} |" for s, t in sorted(issues, key=lambda x: sev_order[x[0]])] or ["| N/A - none | N/A |"]
    bl_meas, bl_rows = baseline_compare(root, reg, sched, days, cycle_of, data.get("unscheduled", {}), done, cfg)
    out = [R.GEN_START,
           "## 7. Effective Priorities",
           "| SR ID | CRS priority | Adjusted | Raised by inheritance from | Effective |",
           "|-------|---------------|----------|----------------------------|-----------|", *(pri or [na(5)]), "",
           "## 8. Dependencies", "| SR ID | Depends on | Type | Origin |", "|-------|------------|------|--------|",
           *(dep_rows or [na(4)]), "",
           "## 9. Critical Path",
           "| SR ID | Duration (days) | Earliest start | Earliest finish | Latest start | Latest finish | Slack (days) | Critical |",
           "|-------|-----------------|----------------|-----------------|--------------|---------------|--------------|----------|",
           *(cp or [na(8)]), "",
           "## 10. Schedule",
           "| SR ID | CRS ID | Priority | Status | Assignee | Hours | Start | Finish | Cycle | Placed by |",
           "|-------|---------|----------|--------|----------|-------|-------|--------|-------|-----------|",
           *(sch or [na(10)]), "",
           "## 11. Cycle Loading",
           "| Cycle | Start | End | SRs finishing | Planned hours | Plannable hours | Utilisation |",
           "|-------|-------|-----|---------------|---------------|-----------------|-------------|",
           *(load or [na(7)]), "",
           "## 12. Gantt Chart", "```mermaid", *gantt, "```", "",
           "## 13. Plan Issues", "| Severity | Issue |", "|----------|-------|", *iss, "",
           "## 14. Baseline vs Forecast", "| Measure | Value |", "|---------|-------|", *bl_meas, "",
           "| SR ID | Baseline cycle | Forecast cycle | Baseline finish | Forecast finish | Shift (working days) |",
           "|-------|----------------|----------------|-----------------|-----------------|----------------------|",
           *(bl_rows or ["| N/A - no change | N/A | N/A | N/A | N/A | N/A |"]),
           R.GEN_END]
    return "\n".join(out)


def latest_baseline(root):
    d = root / BASELINE_DIR
    files = sorted(d.glob("MASTER-PLAN-v*.json"), key=lambda f: R.natkey(f.stem)) if d.is_dir() else []
    return json.loads(files[-1].read_text(encoding="utf-8")) if files else None


def baseline_compare(root, reg, sched, days, cycle_of, unscheduled, done, cfg):
    bl = latest_baseline(root)
    if not bl:
        return ["| Baseline | N/A - not baselined yet |"], []
    fc_end = max((days[v[1]] for v in sched.values()), default=None)
    bl_end = R.parse_date(bl["end"]) if bl.get("end") else None
    def wdiff(a, b):
        if not a or not b:
            return 0
        sign, (x, y) = (1, (b, a)) if a > b else (-1, (a, b))
        n, d = 0, x
        while d < y:
            d += D1
            n += d.weekday() in cfg["wd"] and d not in cfg["holidays"]
        return sign * n
    shift = wdiff(fc_end, bl_end)
    cycle_days = sum(1 for i in range(7 * cfg["weeks"]) if (cfg["start"] + datetime.timedelta(days=i)).weekday() in cfg["wd"])
    meas = [f"| Baseline | v{bl['version']} (plan from {bl['plan_from']}) |",
            f"| Baseline finish | {bl_end or 'N/A'} |", f"| Forecast finish | {fc_end or 'N/A'} |",
            f"| Shift (working days) | {shift:+d} |"]
    moved_later = 0
    rows_out = []
    for s in sorted(set(bl["schedule"]) | set(sched) | set(unscheduled), key=R.natkey):
        if s in done:
            continue
        b = bl["schedule"].get(s)
        f = sched.get(s)
        bf, bc = (b["finish"], b["cycle"]) if b else ("N/A", "N/A")
        ff = str(days[f[1]]) if f else "N/A"
        fc = cycle_of(days[f[1]]) if f else "N/A"
        sh = wdiff(days[f[1]], R.parse_date(b["finish"])) if (b and f) else "N/A"
        if b and f and str(bc) == str(fc) and sh == 0:
            continue
        if isinstance(sh, int) and sh > 0:
            moved_later += 1
        rows_out.append(f"| {s} | {bc} | {fc} | {bf} | {ff} | {sh if isinstance(sh, str) else f'{sh:+d}'} |")
    meas.append(f"| SRs finishing later than baseline | {moved_later} |")
    if shift > cycle_days:
        meas.append(f"| Re-baseline suggested | YES - projected finish slipped {shift} working days (more than one cycle of {cycle_days}); PM to decide |")
    else:
        meas.append("| Re-baseline suggested | NO |")
    return meas, rows_out


# ------------------------------------------------------------------ commands
def cmd_plan(args, root, reg_path):
    code, rows_, _ = R.read_registry(reg_path)
    reg = {r["ID"]: r for r in rows_}
    f = root / PLAN_PATH
    if not f.is_file():
        sys.exit(f"ERROR: {PLAN_PATH} not found; create it from templates/phase-2/TPL-PLAN.md first")
    text = f.read_text(encoding="utf-8")
    region, issues, data = build_plan(root, reg, text)
    old = R.trace_region(text)
    if args.baseline:
        if (R.field(text, "Status") or "").upper() != "APPROVED":
            sys.exit("ERROR: the master plan must be APPROVED (PM -> Client) before it is baselined")
        ver = (R.field(text, "Version") or "1.0").lstrip("v")
        out = root / BASELINE_DIR / f"MASTER-PLAN-v{ver}.json"
        if out.exists():
            sys.exit(f"ERROR: {out.relative_to(root)} already exists; baselines are never overwritten (re-baselining needs a new version)")
        strip14 = lambda t: (t or "").split("## 14. Baseline vs Forecast")[0].strip()
        if old is None or region is None or strip14(old) != strip14(region):
            sys.exit("ERROR: the master plan is out of date; run plan --write and get it re-approved first")
        if any(s == "BLOCKING" for s, _ in issues):
            sys.exit("ERROR: the plan has BLOCKING issues")
        days, cyc = data["days"], data["cycles"]
        cyc_of = lambda d: next((n for n, a, b in cyc if a <= d <= b), None)
        snap = {"version": ver, "plan_from": str(R.parse_date(R.field(text, "Plan from") or "") or ""),
                "end": str(max((days[v[1]] for v in data["sched"].values()), default="")),
                "schedule": {s: {"assignee": v[2], "start": str(days[v[0]]), "finish": str(days[v[1]]), "cycle": cyc_of(days[v[1]])}
                             for s, v in data["sched"].items()}}
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(snap, indent=2), encoding="utf-8")
        region2, _, _ = build_plan(root, reg, text)
        f.write_text(text.replace(old, region2, 1), encoding="utf-8")
        print(f"Baseline frozen: {out.relative_to(root)} ({len(snap['schedule'])} SRs, finish {snap['end']}); "
              f"section 14 refreshed - commit both files")
        return 0
    blocking = [t for s, t in issues if s == "BLOCKING"]
    if args.check:
        errs = [f"BLOCKING: {t}" for t in blocking]
        if region is not None and (old is None or old.strip() != region.strip()):
            errs.append("plan sections are out of date; run: id_registry.py plan --write")
        print(("PASS" if not errs else "FAIL") + f" {PLAN_PATH}")
        for e in errs:
            print(f"  - {e}")
        for s, t in issues:
            if s == "WARNING":
                print(f"  ! {t}")
        return 0 if not errs else 1
    if region is None:
        for s, t in issues:
            print(f"  - {s}: {t}")
        return 1
    if not args.write:
        print(region); return 0
    if old is None:
        sys.exit(f"ERROR: {PLAN_PATH} has no GENERATED markers; restore them from TPL-PLAN")
    f.write_text(text.replace(old, region, 1), encoding="utf-8")
    n = {k: sum(1 for s, _ in issues if s == k) for k in ("BLOCKING", "WARNING", "INFO")}
    print(f"Wrote {PLAN_PATH}: {len(data.get('sched', {}))} SR(s) scheduled, {len(data.get('unscheduled', {}))} unscheduled; "
          f"issues: {n['BLOCKING']} blocking, {n['WARNING']} warning, {n['INFO']} info")
    return 0


def check_plan(root, reg, errors, warnings, required):
    f = root / PLAN_PATH
    if not f.is_file():
        (errors if required else warnings).append(f"{PLAN_PATH} not found; create it from TPL-PLAN (Phase 2 Stage 3)")
        return
    text = f.read_text(encoding="utf-8")
    region, issues, data = build_plan(root, reg, text)
    old = R.trace_region(text)
    errors.extend(f"{PLAN_PATH}: BLOCKING: {t}" for s, t in issues if s == "BLOCKING")
    warnings.extend(f"{PLAN_PATH}: {t}" for s, t in issues if s == "WARNING")
    if region is not None and (old is None or old.strip() != region.strip()):
        errors.append(f"{PLAN_PATH}: plan sections are out of date; run: id_registry.py plan --write")
