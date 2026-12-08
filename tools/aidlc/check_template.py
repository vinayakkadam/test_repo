#!/usr/bin/env python3
"""AIDLC template compliance checker.

Usage:
  python3 check_template.py --artifact <file.md> [--templates <templates dir>]

The template is identified from the artifact's first line
(<!-- AIDLC-TEMPLATE: TPL-XXX vN.N ... -->) and looked up under the templates
directory. The artifact passes only if:
  1. Its first line is the exact template marker (same ID and version).
  2. Its headings match the template's headings: same level, same text, same
     order. Placeholders {{...}} in template headings match any text.
     Blocks between <!-- repeat --> and <!-- /repeat --> may occur 1..n times
     (0..n with <!-- repeat min=0 -->; then the parent section must say N/A - reason).
  3. Every table in the template appears with exactly the same columns.
  4. No {{placeholder}} is left anywhere.
  5. No table cell is empty (write "N/A - reason" instead).
  6. Every section that has content in the template has content in the artifact.
Exit code 0 = PASS, 1 = FAIL, 2 = usage error. Standard library only.
"""
import argparse
import re
import sys
from pathlib import Path

MARKER = re.compile(r"^<!-- AIDLC-TEMPLATE: (TPL-[A-Z0-9-]+) v(\d+\.\d+)\b")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
PLACEHOLDER = re.compile(r"\{\{.*?\}\}")
SEPARATOR = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
COMMENT = re.compile(r"<!--.*?-->", re.S)
REPEAT_OPEN = re.compile(r"^<!-- repeat(?: min=(\d+))? -->$")
REPEAT_CLOSE = "<!-- /repeat -->"


def cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def parse(text, is_template):
    """Return headings (with body flag and repeat group) and table header rows."""
    lines = text.splitlines()
    headings, tables, table_rows = [], [], []
    in_code, group, group_id, group_min = False, None, 0, 1
    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            if headings:
                headings[-1]["body"] = True
            i += 1
            continue
        rm = REPEAT_OPEN.match(stripped) if is_template else None
        if rm:
            group_id += 1
            group = group_id
            group_min = int(rm.group(1)) if rm.group(1) else 1
            i += 1
            continue
        if is_template and stripped == REPEAT_CLOSE:
            group = None
            i += 1
            continue
        if in_code:
            i += 1
            continue
        m = HEADING.match(stripped)
        if m:
            headings.append({"level": len(m.group(1)), "text": m.group(2),
                             "line": i + 1, "body": False, "group": group, "min": group_min})
            i += 1
            continue
        if stripped.startswith("|") and i + 1 < len(lines) and SEPARATOR.match(lines[i + 1].strip()):
            tables.append({"cols": cells(stripped), "line": i + 1,
                           "optional": group is not None and group_min == 0})
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_rows.append((i + 1, cells(lines[i])))
                i += 1
            if headings:
                headings[-1]["body"] = True
            continue
        content = COMMENT.sub("", stripped).strip()
        if content and not stripped.startswith("<!--") and headings:
            headings[-1]["body"] = True
        i += 1
    return headings, tables, table_rows


def heading_regex(text):
    parts = PLACEHOLDER.split(text)
    return re.compile("^" + ".+?".join(re.escape(p) for p in parts) + "$")


def build_sequence(tpl_headings):
    seq = []
    for h in tpl_headings:
        h = dict(h, rx=heading_regex(h["text"]))
        if h["group"] is None:
            seq.append(h)
        elif seq and isinstance(seq[-1], list) and seq[-1][0]["group"] == h["group"]:
            seq[-1].append(h)
        else:
            seq.append([h])
    return seq


def match_heading(t, a):
    return t["level"] == a["level"] and t["rx"].match(a["text"])


def check_headings(seq, art, errors):
    pairs, i = [], 0

    def fmt(h):
        return f"{'#' * h['level']} {h['text']}"

    for item in seq:
        if isinstance(item, list):
            count = 0
            while i + len(item) <= len(art) and all(
                    match_heading(t, art[i + k]) for k, t in enumerate(item)):
                pairs.extend(zip(item, art[i:i + len(item)]))
                i += len(item)
                count += 1
            if count == 0 and item[0]["min"] == 0:
                if pairs and not pairs[-1][1]["body"]:
                    a = pairs[-1][1]
                    errors.append(f"Line {a['line']}: section '{a['text']}' has no items; write 'N/A - <reason>' under it")
                continue
            if count == 0:
                found = fmt(art[i]) + f" (line {art[i]['line']})" if i < len(art) else "end of document"
                errors.append(f"Repeatable block starting '{fmt(item[0])}' must appear at least once; found {found}")
                return pairs
        else:
            if i >= len(art):
                errors.append(f"Missing heading '{fmt(item)}' (document ends early)")
                return pairs
            if not match_heading(item, art[i]):
                errors.append(f"Line {art[i]['line']}: expected heading '{fmt(item)}' but found '{fmt(art[i])}'")
                return pairs
            pairs.append((item, art[i]))
            i += 1
    for extra in art[i:]:
        errors.append(f"Line {extra['line']}: heading not in template '{fmt(extra)}'")
    return pairs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--artifact", required=True)
    here = Path(__file__).resolve().parent
    default_tpl = here / "templates" if (here / "templates").is_dir() else here.parent / "templates"
    ap.add_argument("--templates", default=str(default_tpl),
                    help="Templates folder (default: templates/ next to this script, else ../templates)")
    args = ap.parse_args()

    art_path = Path(args.artifact)
    if not art_path.is_file():
        print(f"ERROR: artifact not found: {art_path}")
        return 2
    art_text = art_path.read_text(encoding="utf-8")
    first = art_text.splitlines()[0] if art_text else ""
    m = MARKER.match(first)
    if not m:
        print(f"FAIL {art_path}\n  - Line 1: missing template marker '<!-- AIDLC-TEMPLATE: TPL-... vN.N -->'")
        return 1
    tpl_id, tpl_ver = m.group(1), m.group(2)
    candidates = list(Path(args.templates).rglob(f"{tpl_id}.md"))
    if len(candidates) != 1:
        print(f"ERROR: template {tpl_id} not found (or not unique) under {args.templates}")
        return 2
    tpl_text = candidates[0].read_text(encoding="utf-8")
    tm = MARKER.match(tpl_text.splitlines()[0])
    errors, warnings = [], []
    if not tm or tm.group(2) != tpl_ver:
        errors.append(f"Line 1: artifact uses {tpl_id} v{tpl_ver} but current template is v{tm.group(2) if tm else '?'}")
    if first.strip() != tpl_text.splitlines()[0].strip():
        errors.append("Line 1: template marker line has been altered")

    t_heads, t_tables, _ = parse(tpl_text, True)
    a_heads, a_tables, a_rows = parse(art_text, False)

    # 2 + 6: headings and section content
    pairs = check_headings(build_sequence(t_heads), a_heads, errors)
    for t, a in pairs:
        if t["body"] and not a["body"]:
            errors.append(f"Line {a['line']}: section '{a['text']}' is empty")

    # 3: table columns
    art_cols = [tuple(t["cols"]) for t in a_tables]
    for t in t_tables:
        if t.get("optional"):
            continue  # inside an optional repeat block; validated by the column check below if present
        if tuple(t["cols"]) not in art_cols:
            errors.append(f"Table with columns [{' | '.join(t['cols'])}] (template line {t['line']}) is missing or its columns were changed")
    tpl_cols = {tuple(t["cols"]) for t in t_tables}
    for t in a_tables:
        if tuple(t["cols"]) not in tpl_cols:
            errors.append(f"Line {t['line']}: table columns not in template [{' | '.join(t['cols'])}]")

    # 4: placeholders
    body = COMMENT.sub("", "\n".join(art_text.splitlines()[1:]))
    for n, line in enumerate(art_text.splitlines()[1:], start=2):
        for ph in PLACEHOLDER.findall(COMMENT.sub("", line)):
            errors.append(f"Line {n}: unfilled placeholder {ph}")

    # 5: empty cells
    for n, row in a_rows:
        if any(c == "" for c in row):
            errors.append(f"Line {n}: empty table cell (use 'N/A - reason')")

    tbd = len(re.findall(r"\bTBD\b", body))
    if tbd:
        warnings.append(f"{tbd} 'TBD' value(s) present; each must be listed as an open question before approval")

    status = "PASS" if not errors else "FAIL"
    print(f"{status} {art_path} against {tpl_id} v{tpl_ver}")
    for e in errors:
        print(f"  - {e}")
    for w in warnings:
        print(f"  ! {w}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
