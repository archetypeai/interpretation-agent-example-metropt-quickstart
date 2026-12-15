#!/usr/bin/env python3
"""Stage 4: Grade. Open the operator's maintenance reports and compare.

Not part of the Label-Free Anomaly Discovery Agent: this example's own evaluation of its
output (Stage 1) and of Stage 2's episodes, run locally. It uses the maintenance reports,
which the agent never sees; in real use you may not have them.

    python run/grade.py
    python run/grade.py --lead-h 24

The only stage that reads the reports (common.REPORTS); the agent never saw them. Per file:
- ranking: AUROC of the reported leak's windows against every other valid window (how
  often a leak hour outranks an ordinary one; 1.0 is perfect, 0.5 is chance), and the
  ranks the leak's windows reached;
- detection: the first flagged window (od's own label, score over 1.5) from `--lead-h`
  hours before the report's start to its end. A leak builds before anyone reports it, so a
  flag shortly before the report counts as early;
- each Stage 2 episode as matching a report, or not reported. A not-reported episode is
  not necessarily a false alarm: the reports list failures someone acted on, not every
  unusual hour.
- each Stage 3 explanation of an episode that matches a report: does it read the leak's
  signature, DV_pressure above zero while the compressor is loaded, and does it call the hour
  normal? (Word checks on the answer; read the answers in eval_out/interpret/interpret.md.)
Writes eval_out/grade/grade.json.

When Stage 3 ran with --sensor-attribution, each explanation is graded beside the one without it
(eval_out/interpret_without/: the same hours, since attribution leaves od's scores alone), each also on
whether the contributing_channels sent include DV_pressure, with a total per run over the reported episodes.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from collections import defaultdict

from common import EVAL_OUT, FILES, REPORTS, WITHOUT, epoch, output_file, read_json, rel, write_json  # noqa: E402


def auroc(pos: np.ndarray, neg: np.ndarray) -> float:
    """P(a positive outscores a negative), ties counted half."""
    allv = np.concatenate([pos, neg])
    ranks = pd.Series(allv).rank().to_numpy()
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def reads_leak(text: str) -> bool:
    low = text.lower()
    # DV_pressure named, and read as wrong: above its zero, or discharging while the compressor works.
    return "dv_pressure" in low and any(w in low for w in (
        "should read zero", "expected near-zero", "instead of", "above zero", "remains above", "should remain at zero",
        "despite", "while the compressor", "while motor_current", "when it should", "inappropriate",
        "under load", "should be idle", "while the compressor is running"))


def calls_normal(text: str) -> bool:
    low = text.lower()
    # "in the normal state" names the reference, not a verdict on this hour
    return any(w in low for w in ("operating normally", "in a normal state", "is in the normal state", "no fault",
                                  "confirming the compressor is active"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lead-h", type=float, default=24, help="hours before a report's start a flag counts as early")
    args = ap.parse_args()
    review = read_json(EVAL_OUT / "review" / "review.json")
    result = {"lead_h": args.lead_h, "files": {}}
    for name, (lo, hi) in FILES.items():
        o = pd.read_csv(output_file(name))
        o = o[~o.invalid.astype(str).str.lower().eq("true")].reset_index(drop=True)
        s = o.anomaly_score.to_numpy()
        reps = [r for r in REPORTS if epoch(lo) <= epoch(r["start"]) < epoch(hi)]
        print(f"=== File {name}: {lo} to {hi}, {len(o)} valid hours, "
              f"{len(reps)} reported failure{'s' if len(reps) != 1 else ''}")
        fr = {"reports": [], "episodes": []}
        for r in reps:
            a, b = epoch(r["start"]), epoch(r["end"])
            leak = ((o.finish_timestamp >= a) & (o.start_timestamp <= b)).to_numpy()
            rank = pd.Series(-s).rank(method="min").to_numpy().astype(int)
            win = o[(o.finish_timestamp >= a - args.lead_h * 3600) & (o.start_timestamp <= b)
                    & (o.predicted_label == "anomaly")]
            first = (win.finish_timestamp.iloc[0] - a) / 3600 if len(win) else None
            row = {"report": r["id"], "start": r["start"], "end": r["end"], "leak_windows": int(leak.sum()),
                   "auroc": round(auroc(s[leak], s[~leak]), 3), "ranks": sorted(rank[leak].tolist()),
                   "flagged": int((leak & (o.predicted_label == "anomaly")).sum()),
                   "first_flag_h": None if first is None else round(float(first), 2)}
            fr["reports"].append(row)
            det = ("not flagged" if first is None else
                   f"first flag {abs(first):.1f} h {'before' if first < 0 else 'after'} the reported start")
            print(f"  report #{r['id']} ({r['failure']}, {r['start']} .. {r['end']}): {row['leak_windows']} hours; "
                  f"AUROC {row['auroc']:.3f}; ranks {row['ranks'][:8]}{' ...' if len(row['ranks']) > 8 else ''}; "
                  f"{row['flagged']}/{row['leak_windows']} flagged; {det}")
        if not reps:
            print("  no reported failure: every flag here is unreported")
        for e in review[name]:
            hit = [r["id"] for r in reps
                   if e["end_epoch"] >= epoch(r["start"]) - args.lead_h * 3600 and e["start_epoch"] <= epoch(r["end"])]
            fr["episodes"].append({**{k: e.get(k) for k in ("rank", "start", "end", "hours", "peak")},
                                   "report": hit[0] if hit else None})
        n_hit = sum(e["report"] is not None for e in fr["episodes"])
        hours_unrep = sum(e["hours"] for e in fr["episodes"] if e["report"] is None)
        print(f"  episodes: {len(fr['episodes'])}, {n_hit} match a report, "
              f"{len(fr['episodes']) - n_hit} not reported ({hours_unrep} flagged hours)")
        for e in fr["episodes"][:5]:
            tag = f"report #{e['report']}" if e["report"] else "not reported"
            print(f"    {e['rank']}. {e['start']}  {e['hours']:2d} h  peak {e['peak']:.2f}  {tag}")
        result["files"][name] = fr
        print()
    this = EVAL_OUT / "interpret" / "interpret.json"
    both = this.exists() and read_json(this).get("attribution") and (WITHOUT / "interpret.json").exists()
    runs_of = {"with": EVAL_OUT / "interpret", "without": WITHOUT} if both else {"": EVAL_OUT / "interpret"}
    answers = {k: {(e["file"], e["episode"]): e for e in read_json(p / "interpret.json")["episodes"]}
               for k, p in runs_of.items() if (p / "interpret.json").exists()}
    if answers:
        rows, totals = [], {k: defaultdict(int) for k in answers}
        yn = lambda v: "yes" if v else "no"
        print("=== Stage 3's explanations" + (", with and without od's attribution" if both else ""))
        for name, fr in result["files"].items():
            for e in fr["episodes"]:
                tag = f"report #{e['report']}" if e["report"] else "not reported"
                lines, row = [], {"file": name, "episode": e["rank"], "report": e["report"]}
                for run, got in answers.items():
                    a = got.get((name, e["rank"]))
                    if not a:
                        continue
                    g = {"reads_leak_signature": reads_leak(a.get("answer", "")),
                         "calls_it_normal": calls_normal(a.get("answer", ""))}
                    if both:
                        g = {"contributing_channels": a["contributing_channels"],
                             "channels_hold_dv_pressure": "DV_pressure" in a["contributing_channels"]} | g
                    if run:
                        row[run] = g
                    else:
                        row |= g
                    lines.append((f"{run}: " if run else "")
                                 + (f"sent {', '.join(g['contributing_channels'])}; " if both else "")
                                 + f"reads DV_pressure above zero under load: {yn(g['reads_leak_signature'])}; "
                                   f"calls it normal: {yn(g['calls_it_normal'])}")
                    if e["report"]:
                        t = totals[run]
                        t["reported episodes"] += 1
                        t["channels hold DV_pressure"] += bool(g.get("channels_hold_dv_pressure"))
                        t["reads the leak"] += g["reads_leak_signature"]
                        t["calls it normal"] += g["calls_it_normal"]
                if not lines:
                    continue
                rows.append(row)
                if len(lines) == 1 and not both:
                    print(f"  {name} #{e['rank']} ({tag}): {lines[0]}")
                else:
                    print(f"  {name} #{e['rank']} ({tag})" + "".join(f"\n       {x}" for x in lines))
        result["explanations"] = rows
        if both:
            result["stage3"] = {k: dict(v) for k, v in totals.items()}
            print("\n  on the reported episodes:")
            for k, t in totals.items():
                n = t["reported episodes"]
                print(f"  {k + ' attribution':<20} channels hold DV_pressure {t['channels hold DV_pressure']}/{n}; "
                      f"reads the leak {t['reads the leak']}/{n}; calls it normal {t['calls it normal']}/{n}")
        print()
    write_json(EVAL_OUT / "grade" / "grade.json", result)
    print(f"wrote {rel(EVAL_OUT / 'grade' / 'grade.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
