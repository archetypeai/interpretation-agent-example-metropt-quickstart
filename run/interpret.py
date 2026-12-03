#!/usr/bin/env python3
"""Stage 3: Interpret. The Interpretation Agent explains each episode Stage 2 found, in words.

    python run/interpret.py                 # the top 3 episodes of each file
    python run/interpret.py --top 5 --keep  # more episodes; leave the serving deployment up
    python run/interpret.py --dry-run       # write the requests only

Which detections are sent: a subset of what od flagged. Stage 2 merges od's flagged hours into episodes
ranked by their highest score; this stage sends the top --top episodes per file (default 3, a review budget;
Stage 2 writes every episode) and, for each, only its highest-scoring hour. Only `anomaly` is sent as a
detection; ordinary hours go in only as references.

No label or report is read: the agent gets what Stages 1 and 2 found, and the input data. For each
episode (Stage 2's eval_out/review/review.json):
1. Window: the episode's highest-scoring hour (360 rows, the 7 channels, as od scored it).
2. Reference (`normal`): a typical hour of the same file, from the data alone: a low score, with
   the compressor running and loading about as often as the file's median hour.
3. What stands out in that hour, as Stage 2 measures it (each channel's level and spread as a
   robust z against the file's usual hour): the top 3 become `contributing_channels` and the
   `anomaly` definition. This is the detection's finding; the agent explains it.
4. Sensor metadata from the dataset's description, with Motor_current as the compressor's load
   signal and DV_pressure as its response (it reads zero whenever the compressor is loaded).
The Interpretation Agent runs as a serving deployment, in the same project and on the same
deployment as od (ATAI_API_* in .env). Writes eval_out/interpret/interpret.{md,json} and requests/,
and out/interpret_state.json (deleted by run/cleanup.py).
"""
from __future__ import annotations

import argparse
import datetime
import json
import shutil
import sys
import textwrap
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import od_api  # noqa: E402
from common import CHANNELS, EVAL_OUT, FILES, OUT, WINDOW, output_file, prepared_file, read_json, rel, write_json  # noqa: E402
from review import MOTOR_LOAD_A, MOTOR_ON_A, window_features  # noqa: E402

STATE = OUT / "interpret_state.json"
PROJECT = "Interpretation Agent MetroPT quickstart"
BLUEPRINT_KEY = "interp-metropt-qs"
SHOW = 3

# The dataset's own description of the 7 channels (README, "The files"). Motor_current is the compressor's load
# signal and DV_pressure its response, the command -> measurement relation the agent's tools compare.
METADATA = {
    "TP2": {"measures": "pressure at the compressor", "units": "bar", "placement": "compressor outlet"},
    "TP3": {"measures": "pressure at the pneumatic panel", "units": "bar", "placement": "pneumatic panel"},
    "H1": {"measures": "pressure drop", "units": "bar", "placement": "cyclonic separator filter",
           "description": "pressure drop when the cyclonic separator filter discharges"},
    "DV_pressure": {"measures": "air dryer discharge pressure", "units": "bar", "placement": "air dryer towers",
                    "description": "should read zero whenever the compressor is loaded (Motor_current about 7 A); "
                                   "rises only when the dryer towers discharge"},
    "Reservoirs": {"measures": "pressure downstream of the reservoirs", "units": "bar",
                   "placement": "reservoirs, close to the pneumatic panel"},
    "Oil_temperature": {"measures": "compressor oil temperature", "units": "degC", "placement": "compressor"},
    "Motor_current": {"measures": "compressor motor current", "units": "A", "placement": "compressor motor, one phase",
                      "description": "the compressor load signal: about 0 A off, 4 A running offloaded, 7 A loaded "
                                     "(making air), 9 A starting; DV_pressure should follow it"},
}
WORDS = {"level": ("level", "higher", "lower"), "spread": ("swings", "larger", "smaller")}


def magnitude(z: float) -> str:
    return "far" if abs(z) >= 20 else "much" if abs(z) >= 5 else "somewhat"


def standing_out(z: pd.Series) -> tuple[list[str], list[str]]:
    """Stage 2's top features of an hour, as sentences, and the channels they name."""
    top = z.reindex(z.abs().sort_values(ascending=False).index)[:SHOW]
    phrases, channels = [], []
    for feature, value in top.items():
        channel, kind = feature.rsplit(" ", 1)
        noun, up, down = WORDS[kind]
        owner = f"{channel}'" if channel.endswith("s") else f"{channel}'s"
        phrases.append(f"{owner} {noun} {'are' if kind == 'spread' else 'is'} {magnitude(value)} "
                       f"{up if value > 0 else down} than usual (robust z {value:+.0f})")
        channels.append(channel)
    return phrases, list(dict.fromkeys(channels))


def records(frame: pd.DataFrame) -> dict:
    return {"format": "columnar",
            "schema": {"timestamp": {"name": "time", "ty": "epoch_ms"},
                       "variates": [{"name": c, "dtype": "f32"} for c in CHANNELS]},
            "timestamps": [int(t) * 1000 for t in frame.timestamp],
            "data": {c: [round(float(v), 4) for v in frame[c]] for c in CHANNELS}}


def requests_for(name: str, episodes: list[dict]) -> list[dict]:
    o = pd.read_csv(output_file(name))
    data = pd.read_csv(prepared_file(name))
    valid = ~o.invalid.astype(str).str.lower().eq("true")
    feats = window_features(name, o)
    base = feats[valid]
    med, iqr = base.median(), (base.quantile(.75) - base.quantile(.25)).replace(0, np.nan)
    run_med, load_med = med["motor on"], med["under load"]
    # The reference: a low-scoring hour whose duty cycle is closest to the file's median hour.
    low = o.index[valid & (o.anomaly_score <= o.anomaly_score[valid].median())]
    gap = (feats.loc[low, "motor on"] - run_med).abs() + (feats.loc[low, "under load"] - load_med).abs()
    ref_i = int(gap.idxmin())
    reference = data.iloc[ref_i * WINDOW:(ref_i + 1) * WINDOW]
    normal = {"label": "normal",
              "definition": f"The compressor's usual hour in these three weeks: it runs about {run_med:.0%} of the "
                            f"hour and is loaded about {load_med:.0%} of it, and DV_pressure stays at zero whenever "
                            "Motor_current shows it loaded."}
    out = []
    for ep in episodes:
        if "stands_out" not in ep:
            continue
        span = o.index[(o.start_timestamp >= ep["start_epoch"]) & (o.finish_timestamp <= ep["end_epoch"]) & valid]
        peak = int(o.anomaly_score[span].idxmax())
        window = data.iloc[peak * WINDOW:(peak + 1) * WINDOW]
        z = ((feats.loc[peak] - med) / iqr).drop(["motor on", "under load"]).dropna()
        phrases, channels = standing_out(z)
        run, load = feats.loc[peak, "motor on"], feats.loc[peak, "under load"]
        anomaly = {"label": "anomaly",
                   "definition": "An hour the anomaly detector found unlike most hours of these three weeks. Against "
                                 f"the usual hour: {'; '.join(phrases)}. The compressor runs {run:.0%} of this hour "
                                 f"and is loaded {load:.0%} of it (usually {run_med:.0%} and {load_med:.0%})."}
        rid = f"metropt_{name}_ep{ep['rank']}"
        out.append({
            "file": name, "episode": ep["rank"], "episode_span": f"{ep['start']} -> {ep['end']} ({ep['hours']} h)",
            "peak_hour": pd.Timestamp(int(o.start_timestamp[peak]), unit="s").strftime("%a %b %d %H:%M"),
            "peak_score": round(float(o.anomaly_score[peak]), 3),
            "reference_hour": pd.Timestamp(int(o.start_timestamp[ref_i]), unit="s").strftime("%a %b %d %H:%M"),
            "stands_out": phrases, "contributing_channels": channels,
            "request": {"request": {
                "id": rid,
                "detection": {"predicted_state": "anomaly", "window": records(window),
                              "contributing_channels": channels},
                "context": {"sensor_metadata": METADATA,
                            "state_definitions": {"anomaly": anomaly, "normal": normal},
                            "references": {"normal": records(reference)},
                            "background_state": "normal"}}},
        })
    return out


def setup(st: dict) -> str:
    """Project, copy of interpretation-agent, package, serving deployment, session: made once, reused after."""
    od_api.check_key()
    if st.get("endpoint") and st["endpoint"] != od_api.root():
        raise SystemExit(f"{rel(STATE)} is for {st['endpoint']}; move it aside to run on {od_api.root()}")
    st["endpoint"] = od_api.root()
    if "project" not in st:
        st["project"] = od_api.find_project(PROJECT) or od_api.request(
            "POST", "/projects", {"name": PROJECT, "description": "Label-Free Anomaly Discovery agent on MetroPT-3"})["id"]
    if "blueprint" not in st:
        found = [b for b in od_api.request("GET", f"/agents/blueprints?project_id={st['project']}&key={BLUEPRINT_KEY}")["data"]
                 if b.get("blueprint_key") == BLUEPRINT_KEY]
        st["blueprint"] = found[0]["id"] if found else od_api.request(
            "POST", "/agents/blueprints/interpretation-agent/copy",
            {"project_id": st["project"], "blueprint_key": BLUEPRINT_KEY, "name": "Interpretation MetroPT"})["id"]
    if "package" not in st:
        st["package"] = od_api.request("POST", "/agents/packages", {
            "blueprint_ids": [st["blueprint"]], "target": {"kind": "platform"}, "name": "Interpretation MetroPT"})["id"]
    write_json(STATE, st)
    od_api.wait(f"/agents/packages/{st['package']}", {"ready"}, label=f"package    {st['package']}")
    if "deployment" not in st or od_api.status_of(f"/agents/deployments/{st['deployment']}") != "ready":
        st["deployment"] = od_api.request("POST", "/agents/deployments",
                                          {"package_id": st["package"], "kind": "serving"})["id"]
        write_json(STATE, st)
    od_api.wait(f"/agents/deployments/{st['deployment']}", {"ready"}, label=f"deployment {st['deployment']}")
    session = od_api.request("POST", "/agents/sessions", {"deployment_id": st["deployment"]})["id"]
    st.setdefault("runs", {})["serve"] = {"session": session}
    write_json(STATE, st)
    od_api.wait(f"/agents/sessions/{session}", {"running"}, label=f"session    {session}")
    return session


def ask(session: str, body: dict) -> dict:
    """One query. A busy (429) or not-ready (503) answer is retried; any other error stops the run."""
    for attempt in range(6):
        try:
            return od_api.request("POST", f"/agents/sessions/{session}/query", body, idempotent=False)
        except SystemExit as e:
            if not any(f" -> {c}" in str(e) for c in (429, 503)) or attempt == 5:
                raise
            time.sleep(5 * 2 ** attempt)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=3, help="episodes per file")
    ap.add_argument("--keep", action="store_true", help="leave the serving deployment running")
    ap.add_argument("--dry-run", action="store_true", help="write the requests, call nothing")
    args = ap.parse_args()
    review = read_json(EVAL_OUT / "review" / "review.json")
    items = [it for name in FILES for it in requests_for(name, review[name][:args.top])]
    out = EVAL_OUT / "interpret"
    (out / "requests").mkdir(parents=True, exist_ok=True)
    for it in items:
        (out / "requests" / f"{it['request']['request']['id']}.json").write_text(json.dumps(it["request"]))
    print(f"{len(items)} episodes to interpret; requests in {rel(out / 'requests')}")
    if args.dry_run:
        return 0
    st = read_json(STATE) if STATE.exists() else {}
    session = setup(st)
    try:
        for it in items:
            t0 = time.time()
            reply = ask(session, it["request"])
            it["answer"] = reply["response"]["data"]["text"]
            it["usage"] = reply["response"]["data"].get("usage")
            it["seconds"] = round(time.time() - t0, 1)
            print(f"  {it['file']} #{it['episode']} {it['peak_hour']}  {it['seconds']:5.1f} s  "
                  f"{', '.join(it['contributing_channels'])}", flush=True)
    finally:
        od_api.end_session(session)
        if not args.keep:
            od_api.request("POST", f"/agents/deployments/{st['deployment']}/stop", {}, idempotent=True)
            print(f"stopped deployment {st['deployment']} (--keep leaves it up)")
    report = [{k: v for k, v in it.items() if k != "request"} for it in items]
    write_json(out / "interpret.json", {"run": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                                        "endpoint": st["endpoint"], "episodes": report})
    md = ["# Interpret: the Interpretation Agent on the episodes Stage 2 found", "",
          "Each row is one episode's highest-scoring hour. The agent got the hour, a typical hour of the same file as "
          "`normal`, and what stands out (as `contributing_channels` and the `anomaly` definition). No label or "
          "report was read.", "",
          "| file | episode | peak hour | stands out | Interpretation Agent |", "|---|---|---|---|---|"]
    for it in report:
        md.append(f"| {it['file']} | #{it['episode']}, {it['episode_span']} | {it['peak_hour']} (score {it['peak_score']}) | "
                  f"{'; '.join(it['stands_out'])} | {it.get('answer', '').replace('|', '/')} |")
    (out / "interpret.md").write_text("\n".join(md) + "\n")
    print_interpretations(report)
    print(f"wrote {rel(out / 'interpret.md')}, {rel(out / 'interpret.json')}")
    return 0


def print_interpretations(report: list[dict]) -> None:
    """Print each episode's interpretation, so the terminal run shows what the agent said."""
    width = min(shutil.get_terminal_size((100, 20)).columns, 100)
    print("\n=== What the Interpretation Agent said ===")
    for it in report:
        print(f"\n{it['file']} #{it['episode']}  {it['episode_span']}  (peak {it['peak_hour']}, score {it['peak_score']})")
        print(f"  stands out: {', '.join(it['contributing_channels'])}")
        text = it.get("answer", "(no answer)").replace("**", "")
        print(textwrap.fill(text, width=width, initial_indent="  ", subsequent_indent="  "))
    print()


if __name__ == "__main__":
    raise SystemExit(main())
