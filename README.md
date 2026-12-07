# The Label-Free Anomaly Discovery Agent and the Interpretation Agent on a metro train's air compressor: quickstart

> You have three weeks of sensor data from one machine. Nobody has labelled it, and nobody
> knows whether anything went wrong in it. The **Label-Free Anomaly Discovery Agent** finds
> the hours that are unlike the rest. This example describes what stands out in each one,
> then asks the **Interpretation Agent** to explain it in words, measured against a typical
> hour of the same machine. The operator's maintenance reports are opened only at the end,
> to grade both.

## TL;DR

- **What:** two Archetype AI platform agents in a row, through **Agent Lifecycle 2.0**
  (project → blueprint → package → deployment → session):
  - the **Label-Free Anomaly Discovery Agent** (blueprint `od`), in **batch**: scores every hour of a file against
    the file's other hours (Omega 1.5 embeddings plus 7 statistics per channel, fused into a
    Local Outlier Factor). No labels, no normal reference, nothing trained ahead of time.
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
| 4 | **Grade:** open the maintenance reports; compare the episodes and the explanations | your computer | ~1 s |

- **Result:** both reported leaks in the data are found (leak #4 is the top-ranked hour of
  its file, flagged 13 h before the report; leak #1 is flagged in all 23 of its hours). The
  Interpretation Agent explains the leak hour of file A as "the air dryer towers pressurizing
  inappropriately", with DV_pressure at 1.89 bar against the usual −0.02 bar, and does the same
  for the four unreported episodes with the same signature. No explanation calls an episode
  normal.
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

- **The Label-Free Anomaly Discovery Agent says *that* an hour is unusual, not *why*.** It returns a score and a label per hour.
- **Stage 2 finds what stands out, from the data alone.** For each episode, every channel's
  level and spread against the file's usual hour, as a robust z, and how much of the hour the
  compressor runs and is loaded. No label is read. For leak #1 it reports "running 100%,
  loaded 85%  DV_pressure level +101, H1 level -22, TP2 level +20".
- **Only the top 3 episodes per file go to the Interpretation Agent,** ranked by their highest
  hour score: a subset of what the Label-Free Anomaly Discovery Agent flagged, sized for review (Stage 3 says how they are chosen).
- **The Interpretation Agent explains that finding.** It is given the episode's highest-scoring hour, a typical hour of
  the same file, what stands out and what the channels measure, and answers with an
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
  both `od` and `interpretation-agent`.
- **`.env` wins over** `ATAI_API_KEY` / `ATAI_API_ENDPOINT` exported in your shell. Every
  platform script prints the endpoint it uses and the key's last 4 characters.
- **Before your first run,** move `eval_out/` aside if you want to compare your outputs with
  ours; every stage writes there. Platform ids go to `out/`, which is not in the repo.

## The stages

Every script runs from the repo folder and is safe to rerun.

### Stage 1: Discover

```sh
python run/discover.py
```

In the project `Interpretation Agent MetroPT quickstart` (reused if it exists): a copy of
`od` with this example's values (the `timestamp` column, the 7 channels, windows of 360 rows,
one hour, at step 360), packaged, deployed as `batch`, and one session per file. The Label-Free Anomaly Discovery Agent fits its
detector on each file's own windows and scores the same windows.

**Expect:**

```
A: 401 windows, 26 invalid (cross a gap), 55 over 1.5; 133 s -> eval_out/discover/od-metropt_A.csv
B: 409 windows, 33 invalid (cross a gap), 27 over 1.5; 1 s -> eval_out/discover/od-metropt_B.csv
C: 423 windows, 29 invalid (cross a gap), 18 over 1.5; 113 s -> eval_out/discover/od-metropt_C.csv
```

**Writes:** `eval_out/discover/od-metropt_{A,B,C}.csv`
(`finish_timestamp, start_timestamp, predicted_label, invalid, anomaly_score`).

### Stage 2: Review

```sh
python run/review.py
```

This example's own code, run locally. Flagged hours that follow each other merge into an
**episode**, ranked by its highest score. For each: every channel's level (mean) and spread
(std) over the episode as a robust z against the file's usual hour, and how much of the time
the compressor runs and runs under load (from `Motor_current`). No label or report is read.

**Expect** (the first episodes of each file):

```
=== File A: 2020-04-04 to 2020-04-25
375 hours scored; 55 flagged (score over 1.5) in 9 episodes; usually the compressor runs 32% of an hour, under load 7%.
  1. Sun Apr 12 11:44 -> Sun Apr 12 23:44  12 h  peak 3.88  running 99%, loaded 88%  DV_pressure level +91, TP2 level +22, H1 level -22
  2. Sat Apr 18 01:15 -> Sun Apr 19 01:15  24 h  peak 3.00  running 100%, loaded 85%  DV_pressure level +101, H1 level -22, TP2 level +20
  3. Sun Apr 19 02:42 -> Sun Apr 19 03:42   1 h  peak 2.59  running 48%, loaded 11%  Reservoirs spread +15, TP3 spread +15, H1 spread +3
=== File B: 2020-07-01 to 2020-07-22
376 hours scored; 27 flagged (score over 1.5) in 7 episodes; usually the compressor runs 49% of an hour, under load 11%.
  1. Wed Jul 15 00:20 -> Wed Jul 15 17:20  17 h  peak 5.25  running 100%, loaded 46%  Motor_current spread -19, H1 level -6, TP2 level +5
  2. Wed Jul 08 17:50 -> Wed Jul 08 19:50   2 h  peak 4.54  running 90%, loaded 38%  TP3 spread +48, Reservoirs spread +48, Reservoirs level -17
=== File C: 2020-03-01 to 2020-03-22
394 hours scored; 18 flagged (score over 1.5) in 5 episodes; usually the compressor runs 41% of an hour, under load 9%.
  1. Wed Mar 11 23:49 -> Thu Mar 12 12:49  13 h  peak 4.55  running 94%, loaded 82%  DV_pressure level +64, H1 level -15, TP2 level +12
```

Two kinds of episode stand out: **the compressor loading nearly the whole hour with
`DV_pressure` raised**, though the dataset says it reads zero under load (what you'd expect if
air escapes as fast as it is made); and **pressure swings** in the panel and reservoirs.
**Writes:** `eval_out/review/review.{md,json}`.

### Stage 3: Interpret

```sh
python run/interpret.py                  # the top 3 episodes of each file: 9 requests
python run/interpret.py --top 5          # more
python run/interpret.py --dry-run        # write the requests only
```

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
- **To send more:** `python run/interpret.py --top 5` (15 requests), or `--top 9` for every episode (21).

For each episode sent, one request to the Interpretation Agent:

| part of the request | what goes in | from |
|---|---|---|
| `detection.window` | the episode's highest-scoring hour: 360 rows, 7 channels | Stage 1 and the input file |
| `detection.predicted_state` | `anomaly` | Stage 1 |
| `detection.contributing_channels` | the channels of the 3 features that stand out most in that hour | Stage 2's measure, for that hour |
| `context.references.normal` | a typical hour of the same file: a low score, and a duty cycle closest to the file's median hour | Stages 1 and 2 |
| `context.state_definitions` | `anomaly`: what stands out, in words, and the hour's duty cycle against the usual; `normal`: the usual duty cycle | Stage 2 |
| `context.sensor_metadata` | what each channel measures, from the dataset; `Motor_current` described as the compressor's load signal and `DV_pressure` as its response (zero whenever loaded) | the dataset's description |

For leak #1's episode (A #2), the two definitions read:

> **anomaly:** An hour the anomaly detector found unlike most hours of these three weeks.
> Against the usual hour: DV_pressure's level is far higher than usual (robust z +101); H1's
> level is far lower than usual (robust z -22); TP2's level is far higher than usual (robust
> z +20). The compressor runs 100% of this hour and is loaded 83% of it (usually 32% and 7%).
>
> **normal:** The compressor's usual hour in these three weeks: it runs about 32% of the hour
> and is loaded about 7% of it, and DV_pressure stays at zero whenever Motor_current shows it
> loaded.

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
      "contributing_channels": ["DV_pressure", "H1", "TP2"]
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
        "anomaly": {"label": "anomaly", "definition": "An hour the anomaly detector found unlike most hours of these three weeks. Against the usual hour: DV_pressure's level is far higher than usual (robust z +101); H1's level is far lower than usual (robust z -22); TP2's level is far higher than usual (robust z +20). The compressor runs 100% of this hour and is loaded 83% of it (usually 32% and 7%)."},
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
  A #1 Sun Apr 12 11:44    4.5 s  DV_pressure, TP2, H1
    The system is in an anomaly state, characterized by significantly elevated pressures at the
    compressor outlet and air dryer discharge compared to the usual hour. …

  A #2 Sat Apr 18 02:15    4.4 s  DV_pressure, H1, TP2
    …

…
  C #3 Fri Mar 06 21:34    9.6 s  DV_pressure, H1, TP2
    …

stopped deployment dpl_… (--keep leaves it up)
```

Each answer is printed under its episode's line as it arrives, wrapped to the terminal (at most 100
columns). What it says (all nine in `eval_out/interpret/interpret.md`):

| episode | the Interpretation Agent's answer (shortened) |
|---|---|
| A #2, leak #1 (reported) | "The air dryer discharge pressure (DV_pressure) rose to a mean of 1.89 bar, significantly higher than the usual -0.02 bar, while the pressure drop at the cyclonic separator filter (H1) fell to -0.01 bar compared to the usual 8.23 bar. … the pressure at the compressor outlet (TP2) increased to 8.54 bar, far above the typical 0.70 bar. These deviations indicate … the air dryer towers pressurizing inappropriately …" |
| C #1 (not reported) | "The air dryer discharge pressure (DV_pressure) is significantly elevated with a mean of 0.737 bar compared to the usual -0.009 bar … This indicates the air dryer is discharging under load when it should be idle …" |
| B #3 (not reported) | "… (TP3) and … (Reservoirs) exhibited large variations, with a mean of 7.03 bar and a spread from 4.94 to 10.18 bar, compared to the normal baseline mean of 9.05 bar. This instability coincides with the compressor motor current (Motor_current) averaging only 0.88 A, indicating the compressor ran for just 19% of the hour …" |
| B #1, leak #4 (reported) | "… the compressor running 100% of the hour and being loaded 51% of the time … Motor_current … swinging … with a peak-to-trough spread of 6.21 A … H1 … lower than usual … TP2 … rises to a mean of 8.26 bar …". It describes the hour but names no cause. |

**Writes:** `eval_out/interpret/interpret.{md,json}` (per episode: the hour, the reference hour,
what stands out, the answer, its tokens and time) and `requests/` (each request as sent).

### Stage 3b: Context (optional)

```sh
python run/context.py                       # file A, episode 2 (leak #1)
python run/context.py --file C --episode 1
```

How much does the answer depend on what the agent is told? One hour (leak #1's), sent five
times. The window and the reference hour stay the same; each step adds one piece of context to
the request before it, and step 5 is Stage 3's request above, unchanged.

What each step's request holds (saved in `eval_out/context/requests/`):

| field | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| `detection.window` | the hour | same | same | same | same |
| `context.references.normal`, `background_state` | none | the typical hour | same | same | same |
| `sensor_metadata` of `Motor_current`, `DV_pressure` | plain: "current, one phase of the motor"; "pressure, … reads zero when the compressor works under load" | plain | load signal and its response (as in Stage 3) | same | same |
| `detection.contributing_channels` | none | none | none | `DV_pressure`, `H1`, `TP2` | same |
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
| 4 + contributing channels | the channels that stand out in this hour | no | yes | 6,240 |
| 5 + what stands out | the definitions say what stands out (Stage 3's request) | yes | yes | 20,102 |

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
4. **+ contributing channels:** the clearest causal statement: "the air dryer discharge
   pressure (DV_pressure) is moving 1.089 units per unit of command, whereas in the healthy
   baseline it does not move with its command at all. This indicates the air dryer is
   discharging or pressurizing while the compressor is running, a condition that typically
   should not occur."
5. **+ what stands out:** every figure against the usual hour, for the three channels that
   stand out, and the dryer "pressurizing inappropriately".

So the reference alone doesn't help: the agent needs to be told which channels matter and how
they relate. With that, it measures the finding against the reference and explains it. The
answers are deterministic (greedy sampling): a rerun gives the same text. The two checks are
mechanical (a reference hour's channel average quoted to 2 decimals; `DV_pressure` named
together with a phrase reading it as wrong), so read the answers too.

**Writes:** `eval_out/context/context.{md,json}` and `requests/`.

### Stage 4: Grade

```sh
python run/grade.py
```

The only stage that reads the maintenance reports. Per file: the AUROC of the reported leak's
hours against every other hour, the ranks they reach, when they were first flagged, and which
episodes match a report. Then, for each Stage 3 explanation: does it read the leak's signature
(`DV_pressure` above zero while the compressor works), and does it call the hour normal?

**Expect:**

```
=== File A: ... 1 reported failure
  report #1 (air leak, 2020-04-18 00:00 .. 2020-04-18 23:59): 23 hours; AUROC 0.974; ...; 23/23 flagged; first flag 2.3 h after the reported start
=== File B: ... 1 reported failure
  report #4 (air leak, 2020-07-15 14:30 .. 2020-07-15 19:00): 4 hours; AUROC 0.997; ranks [1, 2, 5, 6]; 4/4 flagged; first flag 13.2 h before the reported start
=== Stage 3's explanations
  A #1 (not reported): reads DV_pressure above zero under load: yes; calls it normal: no
  A #2 (report #1): reads DV_pressure above zero under load: yes; calls it normal: no
  B #1 (report #4): reads DV_pressure above zero under load: no; calls it normal: no
  C #1 (not reported): reads DV_pressure above zero under load: yes; calls it normal: no
  ...
```

**Writes:** `eval_out/grade/grade.json`.

### Clean up the platform

```sh
python run/cleanup.py           # list what would be deleted
python run/cleanup.py --yes     # delete it
```

Stage 3's objects first (sessions, the serving deployment, its package, the copy of
`interpretation-agent`), then Stage 1's (sessions, the batch deployment, its package, the copy
of `od`), then the project if nothing else is left in it. Uploaded files stay. An object
already gone counts as done, so a rerun finishes an interrupted cleanup.

## Results

Our run on production on 2026-12-01:

| stage | measure | result |
|---|---|---|
| 1 | hours flagged (A / B / C) | 55 / 27 / 18 |
| 2 | episodes (A / B / C) | 9 / 7 / 5 |
| 3 | explanations, time per request | 9, 3–10 s |
| 4 | leak #1: AUROC, hours flagged, first flag | 0.974; 23 of 23; 2.3 h after the report's start |
| 4 | leak #4: AUROC, hours flagged, first flag | 0.997; 4 of 4; 13.2 h before the report's start |
| 4 | explanations reading the leak signature | 5 of the 5 episodes with `DV_pressure` raised (A #1, A #2, C #1–#3); 0 call an episode normal |

## What this says

- **The two agents divide the work.** The Label-Free Anomaly Discovery Agent finds the unusual hours without any labels; Stage 2
  measures what stands out; the Interpretation Agent turns that into an explanation measured
  against a typical hour, in an operator's words, in seconds.
- **The explanation is only as good as what it is pointed at.** With the data alone, the
  answer summarises the hour; with the channels that stand out and how they relate, it says
  what is wrong and quotes the figures ([Stage 3b](#stage-3b-context-optional)).
- **It explains the signature, not the cause.** For the `DV_pressure` episodes it says the
  dryer is pressurizing while the compressor is loaded; it never says "leak" for them. It does
  suggest checking for leaks on two pressure-swing episodes nobody reported (A #3, B #2). Leak #4's
  hour (B #1) looks different in the sensors, and its explanation describes the hour without
  a cause.
- **Unreported episodes get the same treatment.** Four `DV_pressure` episodes nobody reported
  (A #1, C #1–#3) are explained the same way as leak #1, which is the point: they are worth a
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
| `run/grade.py` | Stage 4: against the maintenance reports, local |
| `run/cleanup.py` | deletes what Stages 1 and 3 made on the platform |
| `data/prepared/` | the three input files ([how they were made](https://github.com/archetypeai/label-free-anomaly-discovery-agent-example-metropt-quickstart#stage-1-check-prepare-check-again)) |
| `eval_out/` | every stage's output from our run |

## Licence

- **The code and documentation:** Apache License 2.0 ([LICENSE](LICENSE)).
- **The data files in `data/prepared/`:** derived from MetroPT-3 and licensed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), like the original; **not**
  Apache-2.0. Their attribution is below and in [`data/prepared/README.md`](data/prepared/README.md),
  which travels with them.
- **`eval_out/`:** the outputs of our run. `eval_out/interpret/requests/` and
  `eval_out/context/requests/` hold one-hour excerpts of the data files and are under CC BY 4.0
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
