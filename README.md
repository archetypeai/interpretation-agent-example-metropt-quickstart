# The Label-Free Anomaly Discovery Agent and the Interpretation Agent on a metro train's air compressor: quickstart

> You have three weeks of sensor data from one machine. Nobody has labelled it, and nobody
> knows whether anything went wrong in it. The **Label-Free Anomaly Discovery Agent** finds
> the hours that are unlike the rest. This example describes what stands out in each one,
> then asks the **Interpretation Agent** to explain it in words, measured against a typical
> hour of the same machine. The operator's maintenance reports are opened only at the end,
> to grade both.

> **`--sensor-attribution`** (production as of 2026-12-14). `od`'s `attribution` value splits
> each hour's score by channel. The stages below run with it and the outputs in `eval_out/` are
> from production; its answers without it are in `eval_out/interpret_without/`. On a deployment
> whose `od` lacks the value, run every stage without the flag.

## TL;DR

- **What:** two Archetype AI platform agents in a row, through **Agent Lifecycle 2.0**
  (project → blueprint → package → deployment → session):
  - the **Label-Free Anomaly Discovery Agent** (blueprint `od`), in **batch**: scores every hour of a file against
    the file's other hours (Omega 1.5 embeddings plus 7 statistics per channel, fused into a
    Local Outlier Factor). No labels, no normal reference, nothing trained ahead of time.
    With `--sensor-attribution`, it also splits each hour's score by channel: which channels it
    says made the hour unusual.
  - the **Interpretation Agent** (blueprint `interpretation-agent`), in **serving**: one request for each
    of the top 3 episodes per file (9 of the 21 episodes the Label-Free Anomaly Discovery Agent flagged), answered in a few seconds
    with an explanation that quotes measured figures.
- **Data:** [MetroPT-3](https://archive.ics.uci.edu/dataset/791/metropt+3+dataset) (UCI,
  CC BY 4.0), the air-production unit of a Porto metro train: 7 analog sensors every 10 s,
  three 3-week stretches, and 4 air leaks in the operator's maintenance reports.
- **The stages:**

| stage | what happens | where | time |
|---|---|---|---|
| 1 | **Discover:** the Label-Free Anomaly Discovery Agent scores every hour of each file | platform, batch | ~4 min |
| 2 | **Review:** flagged hours become episodes; what stands out in each, from the data | your computer | ~1 s |
| 3 | **Interpret:** the Interpretation Agent explains each episode's highest-scoring hour | platform, serving | a few minutes to deploy, then ~1 min |
| 3b | **Context** (optional): one hour sent five times, adding context, to show what each piece does | platform, serving | a few minutes to deploy, then ~30 s |
| 3c | **With and without `od`'s attribution** (optional): both answers per episode, side by side | your computer | ~1 s |
| 4 | **Grade:** open the maintenance reports; compare the episodes and the explanations | your computer | ~1 s |

- **Result:** both reported leaks in the data are found (leak #4 is the top-ranked hour of
  its file, flagged 13 h before the report; leak #1 is flagged in all 23 of its hours).
  **On this data, `od`'s attribution points the Interpretation Agent away from the leak.** For
  leak #1's hour it names the pressure swings in the reservoirs and panel, not `DV_pressure`, and
  the answer reads the hour as the compressor not cycling. With Stage 2's robust-z channels instead
  (production, without the flag), the same hour is explained as "the air dryer towers pressurizing
  inappropriately", with DV_pressure at 1.89 bar against the usual −0.02 bar. Explanations reading
  the leak's signature: 2 of the 5 `DV_pressure` episodes with attribution, 5 of 5 without
  ([Stage 3c](#stage-3c-optional-with-and-without-ods-sensor-attribution)). No explanation calls an
  episode normal.
- **This builds on** [label-free-anomaly-discovery-agent-example-metropt-quickstart](https://github.com/archetypeai/label-free-anomaly-discovery-agent-example-metropt-quickstart),
  which covers how the input files were made (its Stages 0–1) and the Label-Free Anomaly Discovery Agent in more depth. The
  prepared files are included here, so nothing needs downloading.

## How it works

```mermaid
flowchart LR
    D["data/prepared/<br/>3 files, 7 channels, 10 s"] --> S1["Stage 1: Discover<br/><b>Label-Free Anomaly<br/>Discovery Agent</b> (batch)<br/>a score per hour"]
    S1 --> S2["Stage 2: Review<br/>episodes, and what stands out<br/>(your computer)"]
    S2 --> S3["Stage 3: Interpret<br/><b>Interpretation Agent</b> (serving)<br/>an explanation per episode"]
    S3 --> S4["Stage 4: Grade<br/>against the maintenance reports<br/>(your computer)"]
    R[("maintenance reports<br/>(common.REPORTS)")] -.->|read only here| S4
```

- **The Label-Free Anomaly Discovery Agent says *that* an hour is unusual.** It returns a score and a label per hour,
  and with `--sensor-attribution`, each channel's share of the score.
- **Stage 2 finds what stands out, from the data alone.** For each episode, every channel's
  level and spread against the file's usual hour, as a robust z, and how much of the hour the
  compressor runs and is loaded; and the channels `od` names for its peak hour. No label is
  read. For leak #1 it reports "running 100%, loaded 85%  DV_pressure level +101, H1 level -22,
  TP2 level +20" and "od: Reservoirs 23%, TP3 23%, Oil_temperature 16%".
- **Only the top 3 episodes per file go to the Interpretation Agent,** ranked by their highest
  hour score: a subset of what the Label-Free Anomaly Discovery Agent flagged, sized for review (Stage 3 says how they are chosen).
- **The Interpretation Agent explains that finding.** It is given the episode's highest-scoring hour, a typical hour of
  the same file, what stands out (`od`'s channels, with `--sensor-attribution`) and what the channels measure, and answers with an
  explanation measured against the typical hour. That is the agent's contract: the detection
  findings come from an upstream agent (here the Label-Free Anomaly Discovery Agent), and
  the Interpretation Agent interprets them. It does not search the data for a pattern on its
  own; [Stage 3b](#stage-3b-context-optional) shows the difference.
- **The maintenance reports are read only in Stage 4.**

## The data

Three stretches of three weeks of MetroPT-3, with the dates picked so that A and B each hold
one reported leak and C none. Nothing from the reports goes into the files.

| file | dates | one-hour windows | in the maintenance reports |
|---|---|---|---|
| A | Apr 4 – Apr 25, 2020 | 401 (375 gap-free) | leak #1, Apr 18, ~24 h |
| B | Jul 1 – Jul 22, 2020 | 409 (376 gap-free) | leak #4, Jul 15, 4.5 h |
| C | Mar 1 – Mar 22, 2020 | 423 (394 gap-free) | nothing |

The 7 analog channels, as the dataset describes them:

| channel | what it measures |
|---|---|
| `TP2` | pressure at the compressor (bar) |
| `TP3` | pressure at the pneumatic panel (bar) |
| `H1` | pressure drop when the cyclonic separator filter discharges (bar) |
| `DV_pressure` | pressure drop when the air-dryer towers discharge; reads zero when the compressor works under load (bar) |
| `Reservoirs` | pressure downstream of the reservoirs, close to `TP3` (bar) |
| `Oil_temperature` | the compressor's oil temperature (°C) |
| `Motor_current` | one phase of the motor: ~0 A off, ~4 A running offloaded, ~7 A under load, ~9 A starting (A) |

The maintenance reports (the dataset's "Failure Information" table) list four air leaks;
`common.py` holds their start and end times, and only Stage 4 reads them. See the
[original quickstart](https://github.com/archetypeai/label-free-anomaly-discovery-agent-example-metropt-quickstart#the-maintenance-reports)
for the table and its caveats.

## Setup

```sh
git clone https://github.com/archetypeai/interpretation-agent-example-metropt-quickstart.git
cd interpretation-agent-example-metropt-quickstart
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt          # archetypeai (the official client), numpy, pandas
cp .env.example .env                     # then fill in ATAI_API_KEY and ATAI_API_ENDPOINT
```

- **Endpoint:** `https://platform.u1.archetypeai.app/api`, with your Archetype AI API key. It serves
  both `od` and `interpretation-agent`. `--sensor-attribution` needs an `od` with the `attribution`
  value (production as of 2026-12-14): `GET {endpoint}/agents/blueprints/od` lists it.
- **`.env` wins over** `ATAI_API_KEY` / `ATAI_API_ENDPOINT` exported in your shell. Every
  platform script prints the endpoint it uses and the key's last 4 characters.
- **Before your first run,** move `eval_out/` aside if you want to compare your outputs with
  ours; every stage writes there. Platform ids go to `out/`, which is not in the repo.

## The stages

Every script runs from the repo folder and is safe to rerun.

### Stage 1: Discover

```sh
python run/discover.py --sensor-attribution
```

In the project `Interpretation Agent MetroPT quickstart` (reused if it exists): a copy of
`od` with this example's values (the `timestamp` column, the 7 channels, windows of 360 rows,
one hour, at step 360), packaged, deployed as `batch`, and one session per file. The Label-Free Anomaly Discovery Agent fits its
detector on each file's own windows and scores the same windows.

**`--sensor-attribution`** adds `attribution: true` to the copy's values (its own copy,
`od-metropt-iqs-attr`, and state, `out/discover_attr_state.json`): each output row then also says
which channels made its score. It leaves the scores and labels alone: on our run they equal
production's without it, hour for hour. `od` doesn't fail a session whose split it couldn't make
(it warns and leaves the columns empty), so the script checks the session's events, that every
valid hour has its scores, and that they add up, and stops on any of them. Without the flag, the
same run without the split.

**Expect:**

```
A: 401 windows, 26 invalid (cross a gap), 55 over 1.5; 133 s -> eval_out/discover/od-metropt_A.csv
B: 409 windows, 33 invalid (cross a gap), 27 over 1.5; 11 s -> eval_out/discover/od-metropt_B.csv
C: 423 windows, 29 invalid (cross a gap), 18 over 1.5; 102 s -> eval_out/discover/od-metropt_C.csv
```

**Writes:** `eval_out/discover/od-metropt_{A,B,C}.csv`
(`finish_timestamp, start_timestamp, predicted_label, invalid, anomaly_score`, and with
`--sensor-attribution` a `sensor_score_<channel>` per channel).

#### What `od` returns with `--sensor-attribution`

Each valid hour's `sensor_score_<channel>` columns split its score above 1 by channel: they add
up to `anomaly_score − 1` (within 1.6e-7 on our run). A large one means that channel moved the hour
furthest from the hours `od` compares it with. Leak #1's peak hour (Sat Apr 18 02:15, score 3.00):

| channel | sensor score | share of the score above 1 |
|---|---|---|
| `Reservoirs` | +0.467 | 23.4% |
| `TP3` | +0.467 | 23.3% |
| `Oil_temperature` | +0.318 | 15.9% |
| `H1` | +0.241 | 12.1% |
| `TP2` | +0.206 | 10.3% |
| `Motor_current` | +0.194 | 9.7% |
| `DV_pressure` | +0.106 | 5.3% |

`DV_pressure`, the channel the leak shows in (Stage 2: level robust z +101), gets the smallest
share. [Stage 3c](#why-the-two-picks-differ) says why.

### Stage 2: Review

```sh
python run/review.py
```

This example's own code, run locally. Flagged hours that follow each other merge into an
**episode**, ranked by its highest score. For each: every channel's level (mean) and spread
(std) over the episode as a robust z against the file's usual hour, and how much of the time
the compressor runs and runs under load (from `Motor_current`). When Stage 1 ran with
`--sensor-attribution`, also the channels `od` names for the episode's highest-scoring hour (the
`od:` line). No flag needed. No label or report is read.

**Expect** (the first episodes of each file):

```
=== File A: 2020-04-04 to 2020-04-25
375 hours scored; 55 flagged (score over 1.5) in 9 episodes; usually the compressor runs 32% of an hour, under load 7%.
  1. Sun Apr 12 11:44 -> Sun Apr 12 23:44  12 h  peak 3.88  running 99%, loaded 88%  DV_pressure level +91, TP2 level +22, H1 level -22
       od: H1 21%, Motor_current 17%, DV_pressure 17%
  2. Sat Apr 18 01:15 -> Sun Apr 19 01:15  24 h  peak 3.00  running 100%, loaded 85%  DV_pressure level +101, H1 level -22, TP2 level +20
       od: Reservoirs 23%, TP3 23%, Oil_temperature 16%
  3. Sun Apr 19 02:42 -> Sun Apr 19 03:42   1 h  peak 2.59  running 48%, loaded 11%  Reservoirs spread +15, TP3 spread +15, H1 spread +3
       od: Reservoirs 37%, TP3 37%
=== File B: 2020-07-01 to 2020-07-22
376 hours scored; 27 flagged (score over 1.5) in 7 episodes; usually the compressor runs 49% of an hour, under load 11%.
  1. Wed Jul 15 00:20 -> Wed Jul 15 17:20  17 h  peak 5.25  running 100%, loaded 46%  Motor_current spread -19, H1 level -6, TP2 level +5
       od: TP2 27%, H1 22%, TP3 15%
  2. Wed Jul 08 17:50 -> Wed Jul 08 19:50   2 h  peak 4.54  running 90%, loaded 38%  TP3 spread +48, Reservoirs spread +48, Reservoirs level -17
       od: TP3 35%, Reservoirs 35%
=== File C: 2020-03-01 to 2020-03-22
394 hours scored; 18 flagged (score over 1.5) in 5 episodes; usually the compressor runs 41% of an hour, under load 9%.
  1. Wed Mar 11 23:49 -> Thu Mar 12 12:49  13 h  peak 4.55  running 94%, loaded 82%  DV_pressure level +64, H1 level -15, TP2 level +12
       od: Reservoirs 17%, TP3 17%, TP2 17%
```

Two kinds of episode stand out: **the compressor loading nearly the whole hour with
`DV_pressure` raised**, though the dataset says it reads zero under load (what you'd expect if
air escapes as fast as it is made); and **pressure swings** in the panel and reservoirs.

#### How `od`'s channels are picked

For each episode, `review.py` takes its peak hour's 7 sensor scores, divides each by
`anomaly_score − 1` to get its **share**, and keeps the channels with the largest positive shares
**until they cover 60% of the score above 1, at most 3** (`od_channels()` in `run/review.py`). For
leak #1 that is `Reservoirs` and `TP3` (23% each, 47% together), then `Oil_temperature` (16%: 62%,
stop). The shares here are flatter than on an air-handling unit: in C #1 the top three hold 17%
each. `TP3` and `Reservoirs` measure nearly the same pressure, so they move, and score, together.

**Writes:** `eval_out/review/review.{md,json}` (with the split: each episode's `attribution`, every
channel's share, and `od_channels`).

### Stage 3: Interpret

```sh
python run/interpret.py --sensor-attribution             # the top 3 episodes of each file: 9 requests
python run/interpret.py --sensor-attribution --top 5     # more
python run/interpret.py --sensor-attribution --dry-run   # write the requests only
```

**`--sensor-attribution`** sends the channels `od` names (Stage 2's `od:` line) as
`contributing_channels`, and the `anomaly` definition says what stands out in each: its level or
its spread, whichever robust z is further from usual. Without it, Stage 2's top 3 robust-z features.
Nothing else in the request changes.

**Which detections are sent: a subset of what the Label-Free Anomaly Discovery Agent flagged.**

1. The Label-Free Anomaly Discovery Agent labels each hour `anomaly` or `normal` with its own threshold, a score over 1.5 (Stage 1).
2. Stage 2 merges flagged hours that follow each other into **episodes** and ranks the episodes by their
   highest hour score.
3. Stage 3 sends the **top 3 episodes per file**, and for each only its **highest-scoring hour**.

| file | hours flagged by the Label-Free Anomaly Discovery Agent | episodes | sent to the Interpretation Agent |
|---|---|---|---|
| A | 55 | 9 | 3 |
| B | 27 | 7 | 3 |
| C | 18 | 5 | 3 |
| total | 100 | 21 | 9 |

- **Why 3:** it isn't learned from the data. It's a review budget: 9 explanations a person can read and
  check against the maintenance reports in Stage 4. Ranking by score puts the likeliest faults first: both
  reported leaks are in the top 3 of their file (A #2 and B #1).
- **Why one hour per episode:** an episode is one event. Its highest-scoring hour is where it differs most
  from the rest of the file, and one request per episode keeps the explanations one-to-one with the events.
- **Only `anomaly` is sent as a detection.** No ordinary hour is sent to be explained, so this example does
  not test whether the agent would call an ordinary hour ordinary. Ordinary hours only go in as references
  (below). Stage 3b sends one of these hours again, five times, with more context each time.
- **To send more:** `python run/interpret.py --sensor-attribution --top 5` (15 requests), or `--top 9` for every episode (21).

For each episode sent, one request to the Interpretation Agent:

| part of the request | what goes in | from |
|---|---|---|
| `detection.window` | the episode's highest-scoring hour: 360 rows, 7 channels | Stage 1 and the input file |
| `detection.predicted_state` | `anomaly` | Stage 1 |
| `detection.contributing_channels` | the channels `od` says made that hour's score (without the flag: the channels of the 3 robust-z features that stand out most) | Stages 1 and 2 |
| `context.references.normal` | a typical hour of the same file: a low score, and a duty cycle closest to the file's median hour | Stages 1 and 2 |
| `context.state_definitions` | `anomaly`: what stands out, in words, and the hour's duty cycle against the usual; `normal`: the usual duty cycle | Stage 2 |
| `context.sensor_metadata` | what each channel measures, from the dataset; `Motor_current` described as the compressor's load signal and `DV_pressure` as its response (zero whenever loaded) | the dataset's description |

For leak #1's episode (A #2), the two definitions read:

> **anomaly:** An hour the anomaly detector found unlike most hours of these three weeks.
> Against the usual hour: Reservoirs' swings are much smaller than usual (robust z -12); TP3's
> swings are much smaller than usual (robust z -12); Oil_temperature's swings are much smaller
> than usual (robust z -7). The compressor runs 100% of this hour and is loaded 83% of it
> (usually 32% and 7%).
>
> **normal:** The compressor's usual hour in these three weeks: it runs about 32% of the hour
> and is loaded about 7% of it, and DV_pressure stays at zero whenever Motor_current shows it
> loaded.

Without `--sensor-attribution`, the `anomaly` definition names Stage 2's top features instead:
"DV_pressure's level is far higher than usual (robust z +101); H1's level is far lower than usual
(robust z -22); TP2's level is far higher than usual (robust z +20)".

#### The request, as sent

Each request is the body of one `POST /agents/sessions/{id}/query`, saved in
`eval_out/interpret/requests/`. Leak #1's (`metropt_A_ep2.json`), with the arrays shortened to
their first values and 3 of the 7 channels' data shown:

```json
{
  "request": {
    "id": "metropt_A_ep2",
    "detection": {
      "predicted_state": "anomaly",
      "window": {
        "format": "columnar",
        "schema": {"timestamp": {"name": "time", "ty": "epoch_ms"},
                   "variates": [{"name": "TP2", "dtype": "f32"}, {"name": "TP3", "dtype": "f32"}, {"name": "H1", "dtype": "f32"},
                                {"name": "DV_pressure", "dtype": "f32"}, {"name": "Reservoirs", "dtype": "f32"},
                                {"name": "Oil_temperature", "dtype": "f32"}, {"name": "Motor_current", "dtype": "f32"}]},
        "timestamps": [1587176140000, 1587176150000, 1587176160000, "… 360 values, 10 s apart"],
        "data": {"TP2": [8.9, 8.906, 6.604, "…"], "DV_pressure": [2.004, 2.006, 1.318, "…"],
                 "Motor_current": [5.7925, 5.7025, 5.11, "…"], "…": "TP3, H1, Reservoirs, Oil_temperature likewise"}
      },
      "contributing_channels": ["Reservoirs", "TP3", "Oil_temperature"]
    },
    "context": {
      "sensor_metadata": {
        "TP2": {"measures": "pressure at the compressor", "units": "bar", "placement": "compressor outlet"},
        "TP3": {"measures": "pressure at the pneumatic panel", "units": "bar", "placement": "pneumatic panel"},
        "H1": {"measures": "pressure drop", "units": "bar", "placement": "cyclonic separator filter",
               "description": "pressure drop when the cyclonic separator filter discharges"},
        "DV_pressure": {"measures": "air dryer discharge pressure", "units": "bar", "placement": "air dryer towers",
                        "description": "should read zero whenever the compressor is loaded (Motor_current about 7 A); rises only when the dryer towers discharge"},
        "Reservoirs": {"measures": "pressure downstream of the reservoirs", "units": "bar", "placement": "reservoirs, close to the pneumatic panel"},
        "Oil_temperature": {"measures": "compressor oil temperature", "units": "degC", "placement": "compressor"},
        "Motor_current": {"measures": "compressor motor current", "units": "A", "placement": "compressor motor, one phase",
                          "description": "the compressor load signal: about 0 A off, 4 A running offloaded, 7 A loaded (making air), 9 A starting; DV_pressure should follow it"}
      },
      "state_definitions": {
        "anomaly": {"label": "anomaly", "definition": "An hour the anomaly detector found unlike most hours of these three weeks. Against the usual hour: Reservoirs' swings are much smaller than usual (robust z -12); TP3's swings are much smaller than usual (robust z -12); Oil_temperature's swings are much smaller than usual (robust z -7). The compressor runs 100% of this hour and is loaded 83% of it (usually 32% and 7%)."},
        "normal": {"label": "normal", "definition": "The compressor's usual hour in these three weeks: it runs about 32% of the hour and is loaded about 7% of it, and DV_pressure stays at zero whenever Motor_current shows it loaded."}
      },
      "references": {
        "normal": {"format": "columnar", "schema": "… the same 7 channels …",
                   "timestamps": ["… 360 values from Wed Apr 15 04:15 …"], "data": "…"}
      },
      "background_state": "normal"
    }
  }
}
```

What differs from episode to episode: the window, the reference hour (one per file),
`contributing_channels` and the two definitions. The sensor metadata is the same in every
request. To look at any request yourself:

```sh
# the whole request, arrays shortened
jq 'walk(if type == "array" and length > 4 and (.[0] | type) == "number" then .[0:3] + ["… \(length) values"] else . end)' \
  eval_out/interpret/requests/metropt_A_ep2.json
# what Stage 2 found, as the agent received it
jq '.request | {contributing_channels: .detection.contributing_channels, states: .context.state_definitions}' \
  eval_out/interpret/requests/metropt_C_ep1.json
# the window and reference hours' averages, side by side
jq '.request | [.detection.window.data, .context.references.normal.data]
    | map(with_entries(.value |= (add / length * 100 | round / 100)))' eval_out/interpret/requests/metropt_A_ep2.json
```

The agent runs as a **serving** deployment: a copy of `interpretation-agent` in the same
project, packaged, deployed, one session, each request sent to
`POST /agents/sessions/{id}/query`. The deployment is stopped at the end (`--keep` leaves it up).

**Expect:**

```
9 episodes to interpret; requests in eval_out/interpret/requests
  A #1 Sun Apr 12 11:44    9.7 s  H1, Motor_current, DV_pressure
    The system is in an anomaly state, characterized by the compressor running continuously and
    heavily loaded. …

  A #2 Sat Apr 18 02:15    5.6 s  Reservoirs, TP3, Oil_temperature
    …

…
  C #3 Fri Mar 06 21:34    3.6 s  H1, TP2, DV_pressure
    …

stopped deployment dpl_… (--keep leaves it up)
```

Each answer is printed under its episode's line as it arrives, wrapped to the terminal (at most 100
columns). What it says (all nine in `eval_out/interpret/interpret.md`):

| episode | sent | the Interpretation Agent's answer (shortened) |
|---|---|---|
| A #2, leak #1 (reported) | Reservoirs, TP3, Oil_temperature | "… significantly reduced operational variability compared to the usual hour … (Reservoirs) exhibited much smaller swings … This lack of cyclic behavior and reduced variance indicates the compressor was running continuously at a high load (mean current 5.63 A) rather than cycling on and off as it typically does … check the compressor's load control settings". **No `DV_pressure`.** |
| A #1 (not reported) | H1, Motor_current, DV_pressure | "… (DV_pressure) averaging 1.55 bar compared to the usual -0.02 bar. The high motor current and elevated DV_pressure indicate the compressor is actively making air while the dryer towers are discharging, a condition that typically does not occur simultaneously." |
| C #1 (not reported) | Reservoirs, TP3, TP2 | "… (TP2) remains much higher than usual, averaging 9.33 bar … compared to a mean of 0.97 bar during a normal hour, suggesting the compressor is running continuously and heavily loaded rather than cycling …". No `DV_pressure`. |
| B #1, leak #4 (reported) | TP2, H1, TP3 | "TP2 averaged 8.26 bar compared to the normal baseline mean of 1.11 bar, TP3 averaged 7.93 bar compared to the normal mean of 9.05 bar … inspect the piping and valves between the compressor outlet and the pneumatic panel for blockages or leaks." |

Without attribution, A #2's answer read "the air dryer towers pressurizing inappropriately", and
C #1's "the air dryer is discharging under load when it should be idle"; both answers are in
[Stage 3c](#stage-3c-optional-with-and-without-ods-sensor-attribution).

**Writes:** `eval_out/interpret/interpret.{md,json}` (per episode: the hour, the reference hour,
what stands out, the answer, its tokens and time; whether `--sensor-attribution` was on) and
`requests/` (each request as sent).

### Stage 3b: Context (optional)

```sh
python run/context.py --sensor-attribution                       # file A, episode 2 (leak #1)
python run/context.py --sensor-attribution --file C --episode 1
```

**`--sensor-attribution`** puts `od`'s channels in steps 4 and 5, as Stage 3 sends them; without it,
Stage 2's robust-z channels.

How much does the answer depend on what the agent is told? One hour (leak #1's), sent five
times. The window and the reference hour stay the same; each step adds one piece of context to
the request before it, and step 5 is Stage 3's request above, unchanged. The results below are from
production (2026-12-14), with `--sensor-attribution`. Steps 1–3 don't use the flag; their answers are
the same, word for word, as production's on 2026-12-01.

What each step's request holds (saved in `eval_out/context/requests/`):

| field | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| `detection.window` | the hour | same | same | same | same |
| `context.references.normal`, `background_state` | none | the typical hour | same | same | same |
| `sensor_metadata` of `Motor_current`, `DV_pressure` | plain: "current, one phase of the motor"; "pressure, … reads zero when the compressor works under load" | plain | load signal and its response (as in Stage 3) | same | same |
| `detection.contributing_channels` | none | none | none | `Reservoirs`, `TP3`, `Oil_temperature` (`od`'s; without the flag `DV_pressure`, `H1`, `TP2`) | same |
| `state_definitions` | generic: "an hour of operation unlike most hours of the same three-week period" | generic | generic | generic | what stands out and the duty cycle (as in Stage 3) |

To see exactly what changes between two steps:

```sh
diff <(jq -S 'del(.request.detection.window, .request.context.references)' eval_out/context/requests/metropt_A_ep2_context3.json) \
     <(jq -S 'del(.request.detection.window, .request.context.references)' eval_out/context/requests/metropt_A_ep2_context4.json)
```

| step | adds | quotes a reference level | reads DV_pressure as wrong under load | prompt tokens |
|---|---|---|---|---|
| 1 data only | the hour; plain channel descriptions; generic states; no reference | n/a | no | 6,885 |
| 2 + reference | a typical hour of the same file as `normal` | no | no | 16,887 |
| 3 + command/response | `Motor_current` as the load signal, `DV_pressure` as its response | yes | no | 17,277 |
| 4 + contributing channels | the channels that stand out in this hour (`od`'s) | no | **no** | 15,093 |
| 5 + what stands out | the definitions say what stands out (Stage 3's request) | yes | **no** | 23,892 |

What each answer says:

1. **Data only:** every channel's average ("(DV_pressure) averaged 1.89 bar"), then "Since no
   healthy baseline is available, the anomaly is defined by this hour's operation differing
   from typical patterns." A summary, not an explanation.
2. **+ reference:** the agent picks a 2-minute pressure cycle ("a distinct oscillatory cycle
   with a period of approximately 11.9 rows") and doesn't mention `DV_pressure`.
3. **+ command/response:** it compares with the reference ("(Motor_current) averages 5.63 A,
   which is significantly higher than the normal baseline mean of 1.44 A … (DV_pressure) remains
   elevated at a mean of 1.89 bar, compared to the normal baseline mean of -0.02 bar"), but reads
   5.63 A as "running offloaded", when ~7 A is loaded.
4. **+ contributing channels (`od`'s):** back to step 2's reading: "a recurring oscillation
   pattern across the downstream pressure and temperature sensors … (Reservoirs), (TP3), and
   (Oil_temperature) all exhibit a distinct cycle with a period of approximately 11.9 rows … an
   inspection of the compressor's load regulation and cooling system". It loses step 3's
   `DV_pressure` figures.
5. **+ what stands out:** "significantly reduced operational variability … the compressor was
   running continuously at a high load (mean current 5.63 A) rather than cycling on and off as it
   typically does (mean current 1.44 A in the normal state) … check the compressor's load control
   settings". It finds the compressor never stopping, but not the dryer.

With Stage 2's robust-z channels (production, 2026-12-01, without the flag), steps 4 and 5 gave the
leak's reading. Step 4: "the air dryer discharge pressure (DV_pressure) is moving 1.089 units per unit
of command, whereas in the healthy baseline it does not move with its command at all. This indicates
the air dryer is discharging or pressurizing while the compressor is running, a condition that
typically should not occur." Step 5: every figure against the usual hour, and the dryer
"pressurizing inappropriately".

So the reference alone doesn't help: the agent needs to be told which channels matter and how
they relate. **`contributing_channels` decides what the answer is about**: given the leak's
channel, step 4 states the leak's signature; given the channels `od` names here, the same step
describes pressure swings. The answers are deterministic (greedy sampling): a rerun gives the same
text. The two checks are mechanical (a reference hour's channel average quoted to 2 decimals;
`DV_pressure` named together with a phrase reading it as wrong), so read the answers too.

**Writes:** `eval_out/context/context.{md,json}` and `requests/`.

### Stage 3c (optional): with and without `od`'s sensor attribution

```sh
python run/compare.py                    # every episode
python run/compare.py --reported-only    # only the two that match a report (after Stage 4)
```

Stage 3's answers beside the same episodes sent with Stage 2's robust-z channels
(`eval_out/interpret_without/`, production, 2026-12-01). Attribution leaves `od`'s scores alone, so
both runs send the same hours, references and metadata; only `contributing_channels` and the
`anomaly` definition differ.

**Expect:**

```
A #1  with: H1, Motor_current, DV_pressure           without: DV_pressure, TP2, H1
A #2  with: Reservoirs, TP3, Oil_temperature         without: DV_pressure, H1, TP2
A #3  with: Reservoirs, TP3                          without: Reservoirs, TP3, H1
B #1  with: TP2, H1, TP3                             without: Motor_current, H1, TP2
B #2  with: TP3, Reservoirs                          without: TP3, Reservoirs
B #3  with: TP3, Reservoirs, H1                      without: TP3, Reservoirs
C #1  with: Reservoirs, TP3, TP2                     without: DV_pressure, H1, TP3
C #2  with: H1, DV_pressure, TP2                     without: DV_pressure, H1, TP2
C #3  with: H1, TP2, DV_pressure                     without: DV_pressure, H1, TP2

9 episodes, the channels differ in 6; wrote eval_out/interpret/side_by_side.md
```

On the five episodes where `DV_pressure` stands out (A #1, A #2, C #1–#3):

| | robust z (without) | `od`'s attribution (with) |
|---|---|---|
| `DV_pressure` among the channels sent | 5 of 5, first each time | 3 of 5 (A #1, C #2, C #3), never first |
| explanation reads `DV_pressure` above zero under load | 5 of 5 | 2 of 5 (A #1, C #2) |

- **Leak #1 (A #2):** without, "the air dryer towers pressurizing inappropriately"; with, "the
  compressor was running continuously at a high load … rather than cycling", and no `DV_pressure`.
- **Leak #4 (B #1):** neither reads `DV_pressure` (it isn't among what stands out in this hour). Without, the
  answer describes the motor current's swings and names no cause; with, it compares `TP2` and `TP3`
  with the reference and suggests checking "the piping and valves between the compressor outlet and
  the pneumatic panel for blockages or leaks".
- **C #3:** `DV_pressure` is sent third, and the answer quotes it (0.50 bar against −0.01 bar) but
  reads the hour as "a much higher load and pressure than usual", not the dryer discharging under
  load.

#### Why the two picks differ

Robust z compares the hour with the **file's usual hour**. `od`'s split says what made the hour
unlike **the hours `od` compares it with**: its Local Outlier Factor scores an hour against its
nearest hours in `od`'s feature space. In a long episode, those are other hours of the same episode.
File A has 36 hours with `DV_pressure` raised (an hour's mean over 0.5 bar), nearly all of them in A #1 (12 h) and A #2 (24 h), so for A #2's peak hour a
raised `DV_pressure` is common among its neighbours (a 5.3% share), and what sets the hour apart is
its pressure swings. The 1-hour C #2 keeps `DV_pressure` (19%); the 13-hour C #1 doesn't (10%).
**On this data, attribution answers "unlike its neighbours", and the question for the operator is
"unlike usual".** On the
[CTU air-handling units](https://github.com/archetypeai/interpretation-agent-example-ctu-ahu-quickstart),
where a fault shows in one or two fans, the two agree more often and attribution helped.

**Writes:** `eval_out/interpret/side_by_side.md`.

### Stage 4: Grade

```sh
python run/grade.py
```

The only stage that reads the maintenance reports. Per file: the AUROC of the reported leak's
hours against every other hour, the ranks they reach, when they were first flagged, and which
episodes match a report. Then, for each Stage 3 explanation: does it read the leak's signature
(`DV_pressure` above zero while the compressor works), and does it call the hour normal? When
Stage 3 ran with `--sensor-attribution`, each explanation is graded beside the one without it, also
on whether the channels sent include `DV_pressure`. No flag needed.

**Expect:**

```
=== File A: ... 1 reported failure
  report #1 (air leak, 2020-04-18 00:00 .. 2020-04-18 23:59): 23 hours; AUROC 0.974; ...; 23/23 flagged; first flag 2.3 h after the reported start
=== File B: ... 1 reported failure
  report #4 (air leak, 2020-07-15 14:30 .. 2020-07-15 19:00): 4 hours; AUROC 0.997; ranks [1, 2, 5, 6]; 4/4 flagged; first flag 13.2 h before the reported start
=== Stage 3's explanations, with and without od's attribution
  A #1 (not reported)
       with: sent H1, Motor_current, DV_pressure; reads DV_pressure above zero under load: yes; calls it normal: no
       without: sent DV_pressure, TP2, H1; reads DV_pressure above zero under load: yes; calls it normal: no
  A #2 (report #1)
       with: sent Reservoirs, TP3, Oil_temperature; reads DV_pressure above zero under load: no; calls it normal: no
       without: sent DV_pressure, H1, TP2; reads DV_pressure above zero under load: yes; calls it normal: no
  ...
  on the reported episodes:
  with attribution     channels hold DV_pressure 0/2; reads the leak 0/2; calls it normal 0/2
  without attribution  channels hold DV_pressure 1/2; reads the leak 1/2; calls it normal 0/2
```

**Writes:** `eval_out/grade/grade.json`.

### Clean up the platform

```sh
python run/cleanup.py           # list what would be deleted
python run/cleanup.py --yes     # delete it
```

Stage 3's objects first (sessions, the serving deployment, its package, the copy of
`interpretation-agent`), then Stage 1's (sessions, the batch deployment, every package of the copy
of `od`, the copy; with and without `--sensor-attribution`), then the project if nothing else is left
in it. Uploaded files stay. An object
already gone counts as done, so a rerun finishes an interrupted cleanup.

## Results

Our run on production on 2026-12-14, with `--sensor-attribution`; "without" is production on
2026-12-01. An earlier run on another deployment gave every output and answer word for word the same:

| stage | measure | result |
|---|---|---|
| 1 | hours flagged (A / B / C) | 55 / 27 / 18 (the same labels and scores as production without attribution) |
| 1 | sensor scores add up to `anomaly_score − 1` | within 1.6e-7 |
| 2 | episodes (A / B / C) | 9 / 7 / 5 |
| 3 | explanations, time per request | 9, 3–10 s |
| 3c | episodes where `od`'s channels differ from robust z's | 6 of 9 |
| 4 | leak #1: AUROC, hours flagged, first flag | 0.974; 23 of 23; 2.3 h after the report's start |
| 4 | leak #4: AUROC, hours flagged, first flag | 0.997; 4 of 4; 13.2 h before the report's start |
| 4 | explanations reading the leak signature, of the 5 episodes with `DV_pressure` raised | with attribution 2 (A #1, C #2); without 5 |
| 4 | explanations calling an episode normal | 0, with and without |

## What this says

- **The two agents divide the work.** The Label-Free Anomaly Discovery Agent finds the unusual hours without any labels; Stage 2
  measures what stands out; the Interpretation Agent turns that into an explanation measured
  against a typical hour, in an operator's words, in seconds.
- **The explanation is only as good as what it is pointed at.** With the data alone, the
  answer summarises the hour; with the channels that stand out and how they relate, it says
  what is wrong and quotes the figures ([Stage 3b](#stage-3b-context-optional)).
- **`od`'s attribution is not "what stands out" on this data.** It says what made an hour unlike
  the hours `od` compares it with; in a long episode, those are the episode's own hours, so the
  leak's channel drops out ([Stage 3c](#why-the-two-picks-differ)). Sent as `contributing_channels`,
  it moved leak #1's explanation from the dryer to the compressor's cycling. Check it against a
  measure like Stage 2's before sending it.
- **It explains the signature, not the cause.** Without attribution, for the `DV_pressure` episodes it
  says the dryer is pressurizing while the compressor is loaded; it never says "leak" for them. It does
  suggest checking for leaks on two pressure-swing episodes nobody reported (A #3, B #2). Leak #4's
  hour (B #1) looks different in the sensors, and its explanation describes the hour without
  a cause.
- **Unreported episodes get the same treatment.** Without attribution, four `DV_pressure` episodes
  nobody reported (A #1, C #1–#3) are explained the same way as leak #1, which is the point: they are worth a
  look from someone who knows the machine.

## Repo layout

| path | what it is |
|---|---|
| `common.py` | paths, the files' dates, the channels, the reports (read by Stage 4 only) |
| `od_api.py` | the Lifecycle 2.0 calls, on the official python client ([`archetypeai`](https://github.com/archetypeai/python-client)) |
| `run/discover.py` | Stage 1: the Label-Free Anomaly Discovery Agent on the platform, batch |
| `run/review.py` | Stage 2: episodes and what stands out, local |
| `run/interpret.py` | Stage 3: the Interpretation Agent, serving |
| `run/context.py` | Stage 3b: one hour with more and more context |
| `run/compare.py` | Stage 3c: the answers with and without `od`'s attribution, side by side, local |
| `run/grade.py` | Stage 4: against the maintenance reports, local |
| `run/cleanup.py` | deletes what Stages 1 and 3 made on the platform |
| `data/prepared/` | the three input files ([how they were made](https://github.com/archetypeai/label-free-anomaly-discovery-agent-example-metropt-quickstart#stage-1-check-prepare-check-again)) |
| `eval_out/` | every stage's output from our run (production, with `--sensor-attribution`); `eval_out/interpret_without/`: Stage 3 on production without it |

## Licence

- **The code and documentation:** Apache License 2.0 ([LICENSE](LICENSE)).
- **The data files in `data/prepared/`:** derived from MetroPT-3 and licensed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), like the original; **not**
  Apache-2.0. Their attribution is below and in [`data/prepared/README.md`](data/prepared/README.md),
  which travels with them.
- **`eval_out/`:** the outputs of our run. `eval_out/interpret/requests/`,
  `eval_out/interpret_without/requests/` and `eval_out/context/requests/` hold one-hour excerpts of the data files and are under CC BY 4.0
  like them; the rest contains no values from the dataset beyond timestamps and figures quoted
  in answers, and is under the Apache License 2.0.

## Data attribution

The data in `data/prepared/` and in the request files is derived from the **MetroPT-3
Dataset**: Davari, N., Veloso, B., Ribeiro, R., & Gama, J. (2021), UCI Machine Learning
Repository, [doi:10.24432/C5VW3R](https://doi.org/10.24432/C5VW3R)
([dataset page](https://archive.ics.uci.edu/dataset/791/metropt+3+dataset)), licensed under
the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/).
Introductory paper: Davari, N., Veloso, B., Ribeiro, R. P., Pereira, P. M., & Gama, J. (2021),
*Predictive maintenance based on anomaly detection using deep learning for air production unit
in the railway industry*, IEEE DSAA 2021. The maintenance reports in `common.py` are quoted
from the dataset page.

**What was changed** (November 2026, by the original quickstart's `prep/prepare.py`): the raw
samples were snapped to a 10 s grid (short holes forward-filled, longer gaps left as gaps),
stretches where the logger froze were removed, three date ranges were cut out, and only the 7
analog channels were kept. Timestamps are the dataset's own clock, written as seconds since
1970. The authors and their institutions are not involved in this example and do not endorse
it.
