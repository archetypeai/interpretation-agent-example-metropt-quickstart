#!/usr/bin/env python3
"""Stage 3b (optional): Context. How the Interpretation Agent's answer changes with what it is told.

    python run/context.py --sensor-attribution                      # file A's episode 2: the hour inside reported leak #1
    python run/context.py --sensor-attribution --file C --episode 1

One episode's hour, sent five times. Each request adds one piece of context to the one before:
  1 data only          the hour and the channels as plainly described; "anomaly" and "normal" with
                       generic definitions; no reference
  2 + reference        a typical hour of the same file as `normal` (the background state)
  3 + command/response Motor_current described as the compressor's load signal and DV_pressure as
                       its response, which reads zero whenever the compressor is loaded
  4 + contributing     `contributing_channels`: the channels that stand out in this hour (od's, with
                       --sensor-attribution, as Stage 3 sends them; without it, Stage 2's robust-z ones)
  5 + what stands out  the `anomaly` and `normal` definitions say what stands out and the usual duty
                       cycle: Stage 3's request, unchanged
The window and the reference are the same throughout; only the context changes. Uses Stage 3's
deployment (out/interpret_state.json) and stops it at the end (--keep leaves it up). Writes
eval_out/context/context.{md,json} and the five requests.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import od_api  # noqa: E402
from common import EVAL_OUT, read_json, rel, write_json  # noqa: E402
from grade import reads_leak  # noqa: E402
from interpret import STATE, ask, requests_for, setup  # noqa: E402

# The dataset's description, as plainly as the dataset gives it: what each channel measures, nothing about how they
# relate. Step 3 replaces Motor_current's and DV_pressure's with the command/response description Stage 3 uses.
PLAIN = {
    "TP2": {"measures": "pressure", "units": "bar", "description": "at the compressor"},
    "TP3": {"measures": "pressure", "units": "bar", "description": "at the pneumatic panel"},
    "H1": {"measures": "pressure", "units": "bar", "description": "pressure drop when the cyclonic separator filter discharges"},
    "DV_pressure": {"measures": "pressure", "units": "bar",
                    "description": "pressure drop when the air-dryer towers discharge; reads zero when the compressor works under load"},
    "Reservoirs": {"measures": "pressure", "units": "bar", "description": "downstream of the reservoirs"},
    "Oil_temperature": {"measures": "temperature", "units": "degC", "description": "the compressor's oil"},
    "Motor_current": {"measures": "current", "units": "A", "description": "one phase of the motor"},
}
GENERIC = {
    "anomaly": {"label": "anomaly", "definition": "an hour of operation unlike most hours of the same three-week period"},
    "normal": {"label": "normal", "definition": "the compressor operating as it usually does over this three-week period"},
}
STEPS = [
    ("1", "data only", "the hour; plain channel descriptions; generic states; no reference"),
    ("2", "+ reference", "a typical hour of the same file as `normal`"),
    ("3", "+ command/response", "Motor_current as the load signal, DV_pressure as its response"),
    ("4", "+ contributing channels", "the channels that stand out in this hour"),
    ("5", "+ what stands out", "the anomaly and normal definitions say what stands out (Stage 3's request)"),
]


def variants(full: dict) -> list[dict]:
    """The five requests, from Stage 3's (the last) back to data only."""
    r5 = copy.deepcopy(full)
    q = r5["request"]
    r4 = copy.deepcopy(r5)
    r4["request"]["context"]["state_definitions"] = GENERIC
    r3 = copy.deepcopy(r4)
    r3["request"]["detection"].pop("contributing_channels", None)
    r2 = copy.deepcopy(r3)
    r2["request"]["context"]["sensor_metadata"] = PLAIN
    r1 = copy.deepcopy(r2)
    r1["request"]["context"].pop("references")
    r1["request"]["context"].pop("background_state")
    out = [r1, r2, r3, r4, r5]
    for (n, _, _), r in zip(STEPS, out):
        r["request"]["id"] = f"{q['id']}_context{n}"
    return out


def checks(text: str, body: dict) -> dict:
    """What the answer does: quotes a level from the reference hour (any channel's average, to 2 decimals; n/a
    without a reference), reads DV_pressure under load as wrong, or calls it normal."""
    low = text.lower()
    ref = body["request"]["context"].get("references", {}).get("normal")
    quotes = None
    if ref:
        means = [sum(v) / len(v) for v in ref["data"].values()]
        numbers = [float(n) for n in re.findall(r"-?\d+\.\d+", text)]
        quotes = any(abs(n - m) < 0.006 for n in numbers for m in means)
    return {
        "quotes a reference level": quotes,
        "reads DV_pressure as wrong under load": reads_leak(text),
        "calls DV_pressure normal": "confirming the compressor is active" in low,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--file", default="A", choices=["A", "B", "C"])
    ap.add_argument("--episode", type=int, default=2, help="Stage 2's episode rank in that file")
    ap.add_argument("--keep", action="store_true", help="leave the serving deployment running")
    ap.add_argument("--sensor-attribution", action="store_true",
                    help="od's channels in steps 4 and 5, as Stage 3 sends them (Stage 1 run with the flag)")
    args = ap.parse_args()
    review = read_json(EVAL_OUT / "review" / "review.json")
    eps = [e for e in review[args.file] if e["rank"] == args.episode]
    if not eps or "stands_out" not in eps[0]:
        raise SystemExit(f"no episode {args.episode} with a description in file {args.file}: run run/review.py")
    item = requests_for(args.file, eps, args.sensor_attribution)[0]
    reqs = variants(item["request"])
    out = EVAL_OUT / "context"
    (out / "requests").mkdir(parents=True, exist_ok=True)
    st = read_json(STATE) if STATE.exists() else {}
    session = setup(st)
    rows = []
    try:
        for (n, name, what), body in zip(STEPS, reqs):
            (out / "requests" / f"{body['request']['id']}.json").write_text(json.dumps(body))
            t0 = time.time()
            reply = ask(session, body)
            text = reply["response"]["data"]["text"]
            usage = reply["response"]["data"].get("usage") or {}
            rows.append({"step": n, "name": name, "adds": what, "answer": text, "checks": checks(text, body),
                         "prompt_tokens": usage.get("prompt_tokens"), "seconds": round(time.time() - t0, 1)})
            print(f"  {n} {name:<24} {rows[-1]['seconds']:5.1f} s  {usage.get('prompt_tokens')} prompt tokens  "
                  + ", ".join(k for k, v in rows[-1]["checks"].items() if v), flush=True)
    finally:
        od_api.end_session(session)
        if not args.keep:
            od_api.agents().deployments.stop(st["deployment"])
            print(f"stopped deployment {st['deployment']} (--keep leaves it up)")
    write_json(out / "context.json", {"file": args.file, "episode": args.episode,
                                      "attribution": args.sensor_attribution, "peak_hour": item["peak_hour"],
                                      "episode_span": item["episode_span"], "steps": rows})
    md = [f"# Context: one hour, five requests (file {args.file}, episode {args.episode}, {item['peak_hour']})", "",
          "The same hour and reference each time; each step adds one piece of context.", "",
          "| step | adds | quotes a reference level | reads DV_pressure as wrong under load | calls DV_pressure normal | prompt tokens |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        c = r["checks"]
        md.append(f"| {r['step']} {r['name']} | {r['adds']} | {'n/a' if c['quotes a reference level'] is None else 'yes' if c['quotes a reference level'] else 'no'} | "
                  f"{'yes' if c['reads DV_pressure as wrong under load'] else 'no'} | "
                  f"{'yes' if c['calls DV_pressure normal'] else 'no'} | {r['prompt_tokens']} |")
    md += [""] + [f"**{r['step']} {r['name']}.** {r['answer']}\n" for r in rows]
    (out / "context.md").write_text("\n".join(md) + "\n")
    print(f"wrote {rel(out / 'context.md')}, {rel(out / 'context.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
