#!/usr/bin/env python3
"""The Interpretation Agent's answers with and without od's sensor attribution, side by side.

    python run/compare.py
    python run/compare.py --reported-only    # print only the episodes that match a report (reads the reports)

With: Stage 3's answers (eval_out/interpret/, `interpret.py --sensor-attribution`). Without: the same
episodes sent with Stage 2's robust-z channels (eval_out/interpret_without/, production, 2026-12-01).
Attribution leaves od's scores alone, so both send the same hours, references and metadata; only
`contributing_channels` and the `anomaly` definition differ. Per episode: the channels each sent and
both answers, tagged with its report once `grade.py` has run.
Writes eval_out/interpret/side_by_side.md.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import EVAL_OUT, WITHOUT, read_json, rel  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reported-only", action="store_true", help="print only the episodes that match a report; writes nothing")
    args = ap.parse_args()
    this = read_json(EVAL_OUT / "interpret" / "interpret.json")
    if not this.get("attribution"):
        raise SystemExit("eval_out/interpret/ is a run without od's attribution: run run/interpret.py --sensor-attribution")
    without = {(e["file"], e["episode"]): e for e in read_json(WITHOUT / "interpret.json")["episodes"]}
    grade = EVAL_OUT / "grade" / "grade.json"
    grade = grade if grade.exists() else None
    if args.reported_only and grade is None:
        raise SystemExit("no grade.json: run run/grade.py first")
    reports = {(f, e["rank"]): e["report"] for f, g in read_json(grade)["files"].items() for e in g["episodes"]} \
        if grade else {}
    md = ["# The Interpretation Agent with and without the Label-Free Anomaly Discovery Agent's sensor attribution", "",
          "The same hour, reference and metadata in both requests; only `contributing_channels` and the `anomaly` "
          "definition differ. **With:** the channels od's attribution names (Stage 3). **Without:** Stage 2's "
          "robust-z channels (`interpret.py` without the flag).", ""]
    shown = differ = 0
    for e in this["episodes"]:
        k = (e["file"], e["episode"])
        w = without.get(k)
        if not w or (args.reported_only and not reports.get(k)):
            continue
        same = set(e["contributing_channels"]) == set(w["contributing_channels"])
        shown += 1
        differ += not same
        tag = (f" — report #{reports[k]}" if reports[k] else " — not reported") if k in reports else ""
        md += [f"## File {k[0]} #{k[1]} {e['peak_hour']}{tag}{' (same channels)' if same else ''}", "",
               f"- **with** sent: {', '.join(e['contributing_channels'])}",
               f"- **without** sent: {', '.join(w['contributing_channels'])}", "",
               f"**With:** {e['answer']}", "", f"**Without:** {w['answer']}", ""]
        print(f"{k[0]} #{k[1]}  with: {', '.join(e['contributing_channels']):<40} without: {', '.join(w['contributing_channels'])}")
    md.insert(4, f"{shown} episodes; the channels differ in {differ}.\n")
    if args.reported_only:
        print(f"\n{shown} episodes, the channels differ in {differ}")
        return 0
    out = EVAL_OUT / "interpret" / "side_by_side.md"
    out.write_text("\n".join(md) + "\n")
    print(f"\n{shown} episodes, the channels differ in {differ}; wrote {rel(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
