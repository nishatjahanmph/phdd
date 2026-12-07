"""phdd - public health data dictionary and evaluation protocol helper.

Three commands, standard library only:

    phdd init data.csv            draft a data dictionary from a CSV file
    phdd validate dict.json data.csv   check a CSV file against a dictionary
    phdd protocol dict.json       write an evaluation protocol skeleton (Markdown)

A data dictionary is a JSON file:

    {
      "title": "...", "question": "...", "population": "...", "outcome": "...",
      "variables": [
        {"name": "age", "label": "Age in years", "type": "integer",
         "min": 10, "max": 60, "required": true, "source": "intake form",
         "sensitive": false, "missing_codes": ["", "NA"]},
        {"name": "ride", "label": "Has transportation", "type": "category",
         "allowed": ["yes", "no"]}
      ]
    }

Types: integer, number, category, date (YYYY-MM-DD), text, id.
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import sys
from collections import Counter

__version__ = "0.1.0"
TYPES = ("integer", "number", "category", "date", "text", "id")
DEFAULT_MISSING = ("", "NA", "N/A", "null", "NULL", ".")


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def _is_int(v):
    try:
        int(v)
        return True
    except ValueError:
        return False


def _is_num(v):
    try:
        float(v)
        return True
    except ValueError:
        return False


def _is_date(v):
    try:
        _dt.date.fromisoformat(v)
        return True
    except ValueError:
        return False


def infer_variable(name, values, max_categories=12):
    """Guess a dictionary entry for one column. The result is a draft to be edited."""
    present = [v.strip() for v in values if v.strip() not in DEFAULT_MISSING]
    entry = {"name": name, "label": "", "type": "text", "required": len(present) == len(values),
             "source": "", "sensitive": False}
    if not present:
        return entry
    distinct = sorted(set(present))
    if all(_is_int(v) for v in present):
        if len(distinct) == len(present) and len(present) > max_categories:
            entry["type"] = "id"
        elif len(distinct) <= 2:
            entry.update(type="category", allowed=distinct)
        else:
            nums = [int(v) for v in present]
            entry.update(type="integer", min=min(nums), max=max(nums))
    elif all(_is_num(v) for v in present):
        nums = [float(v) for v in present]
        entry.update(type="number", min=min(nums), max=max(nums))
    elif all(_is_date(v) for v in present):
        entry.update(type="date", min=min(present), max=max(present))
    elif len(distinct) <= max_categories:
        entry.update(type="category", allowed=distinct)
    elif len(distinct) == len(present):
        entry["type"] = "id"
    return entry


def init_dictionary(fieldnames, rows):
    return {
        "title": "", "question": "", "population": "", "outcome": "",
        "variables": [infer_variable(n, [r.get(n) or "" for r in rows]) for n in fieldnames],
    }


def check_dictionary(dd):
    """Return a list of problems in the dictionary itself."""
    problems = []
    seen = set()
    for i, v in enumerate(dd.get("variables", [])):
        name = v.get("name")
        if not name:
            problems.append(f"variable #{i + 1} has no name")
            continue
        if name in seen:
            problems.append(f"{name}: listed more than once")
        seen.add(name)
        if v.get("type") not in TYPES:
            problems.append(f"{name}: type must be one of {', '.join(TYPES)}")
        if v.get("type") == "category" and not v.get("allowed"):
            problems.append(f"{name}: a category variable needs an 'allowed' list")
        if not v.get("label"):
            problems.append(f"{name}: no label")
    if not dd.get("variables"):
        problems.append("dictionary has no variables")
    return problems


def validate(dd, fieldnames, rows, max_examples=5):
    """Check data against a dictionary. Returns a report dict."""
    report = {"rows": len(rows), "dictionary_problems": check_dictionary(dd),
              "missing_columns": [], "undocumented_columns": [], "variables": []}
    names = [v["name"] for v in dd.get("variables", []) if v.get("name")]
    report["missing_columns"] = [n for n in names if n not in fieldnames]
    report["undocumented_columns"] = [n for n in fieldnames if n not in names]
    for v in dd.get("variables", []):
        name = v.get("name")
        if not name or name not in fieldnames:
            continue
        missing_codes = set(v.get("missing_codes", DEFAULT_MISSING))
        vtype = v.get("type", "text")
        allowed = set(map(str, v.get("allowed", [])))
        lo, hi = v.get("min"), v.get("max")
        n_missing, bad, seen_ids = 0, [], Counter()
        for line, row in enumerate(rows, start=2):
            raw = (row.get(name) or "").strip()
            if raw in missing_codes:
                n_missing += 1
                continue
            problem = None
            if vtype == "integer":
                if not _is_int(raw):
                    problem = "not an integer"
                elif (lo is not None and int(raw) < lo) or (hi is not None and int(raw) > hi):
                    problem = "out of range"
            elif vtype == "number":
                if not _is_num(raw):
                    problem = "not a number"
                elif (lo is not None and float(raw) < lo) or (hi is not None and float(raw) > hi):
                    problem = "out of range"
            elif vtype == "date":
                if not _is_date(raw):
                    problem = "not a YYYY-MM-DD date"
                elif (lo and raw < str(lo)) or (hi and raw > str(hi)):
                    problem = "out of range"
            elif vtype == "category":
                if raw not in allowed:
                    problem = "value not in allowed list"
            elif vtype == "id":
                seen_ids[raw] += 1
            if problem:
                bad.append((line, raw, problem))
        duplicates = sum(c - 1 for c in seen_ids.values() if c > 1)
        entry = {
            "name": name, "type": vtype, "missing": n_missing,
            "missing_pct": round(100.0 * n_missing / len(rows), 1) if rows else 0.0,
            "invalid": len(bad), "duplicates": duplicates,
            "required_but_missing": bool(v.get("required")) and n_missing > 0,
            "examples": [{"line": l, "value": val, "problem": p} for l, val, p in bad[:max_examples]],
        }
        report["variables"].append(entry)
    report["ok"] = not (report["dictionary_problems"] or report["missing_columns"] or any(
        e["invalid"] or e["required_but_missing"] or e["duplicates"] for e in report["variables"]))
    return report


def format_report(report):
    out = [f"Rows checked: {report['rows']}", f"Result: {'PASS' if report['ok'] else 'PROBLEMS FOUND'}", ""]
    for key, title in (("dictionary_problems", "Problems in the dictionary"),
                       ("missing_columns", "Columns in the dictionary but not in the data"),
                       ("undocumented_columns", "Columns in the data but not in the dictionary")):
        if report[key]:
            out.append(title + ":")
            out += [f"  - {x}" for x in report[key]]
            out.append("")
    out.append(f"{'variable':<24}{'type':<10}{'missing':>9}{'%':>7}{'invalid':>9}{'dupes':>7}")
    for e in report["variables"]:
        flag = "  <- required" if e["required_but_missing"] else ""
        out.append(f"{e['name']:<24}{e['type']:<10}{e['missing']:>9}{e['missing_pct']:>7}{e['invalid']:>9}{e['duplicates']:>7}{flag}")
        for ex in e["examples"]:
            out.append(f"      line {ex['line']}: {ex['value']!r} ({ex['problem']})")
    return "\n".join(out)


def protocol_markdown(dd):
    """Evaluation protocol skeleton. Empty fields are printed as headings to fill in."""
    def val(key):
        return dd.get(key) or "_To be completed._"
    lines = [f"# Evaluation protocol: {dd.get('title') or 'untitled'}", "",
             "## 1. Evaluation question", val("question"), "",
             "## 2. Population and setting", val("population"), "",
             "## 3. Outcome", val("outcome"), "",
             "## 4. Intended use",
             dd.get("intended_use") or "_State who will use the result, for what decision, and what it must not be used for._", "",
             "## 5. Data authorization",
             dd.get("authorization") or "_Name the data owner, the written authorization, and any institutional review._", "",
             "## 6. Data dictionary", "",
             "| Variable | Label | Type | Allowed values or range | Required | Source | Sensitive |",
             "|---|---|---|---|---|---|---|"]
    for v in dd.get("variables", []):
        if v.get("type") == "category":
            rng = ", ".join(map(str, v.get("allowed", [])))
        elif "min" in v or "max" in v:
            rng = f"{v.get('min', '')} to {v.get('max', '')}"
        else:
            rng = ""
        lines.append(f"| {v.get('name', '')} | {v.get('label', '')} | {v.get('type', '')} | {rng} | "
                     f"{'yes' if v.get('required') else 'no'} | {v.get('source', '')} | {'yes' if v.get('sensitive') else 'no'} |")
    sensitive = [v["name"] for v in dd.get("variables", []) if v.get("sensitive")]
    lines += ["", "## 7. Sensitive variables",
              (", ".join(sensitive) if sensitive else "None marked.") , "",
              "## 8. Analysis plan",
              "- Baseline: a transparent comparison (base rate or simple rule) reported next to any model.",
              "- Validation: hold out the most recent records; report calibration as well as discrimination.",
              "- Subgroups: report every result for each group the program serves, with group sizes.",
              "- Limits: state what the data cannot show, including variables that are missing or not collected.", "",
              "## 9. Known limitations", dd.get("limitations") or "_To be completed._", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="phdd", description=__doc__.splitlines()[0])
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="draft a dictionary from a CSV file")
    p.add_argument("data"); p.add_argument("-o", "--out")
    p = sub.add_parser("validate", help="check a CSV file against a dictionary")
    p.add_argument("dictionary"); p.add_argument("data"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("protocol", help="write an evaluation protocol skeleton")
    p.add_argument("dictionary"); p.add_argument("-o", "--out")
    a = ap.parse_args(argv)

    if a.cmd == "init":
        text = json.dumps(init_dictionary(*read_csv(a.data)), indent=2)
    else:
        with open(a.dictionary, encoding="utf-8") as f:
            dd = json.load(f)
        if a.cmd == "protocol":
            text = protocol_markdown(dd)
        else:
            report = validate(dd, *read_csv(a.data))
            print(json.dumps(report, indent=2) if a.json else format_report(report))
            return 0 if report["ok"] else 1
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
