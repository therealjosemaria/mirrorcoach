# PT Plus

PT Plus is a squat-coaching prototype. The [live browser app](apps/pt-plus-live/)
uses the browser camera, the Raspberry Pi for squat tracking, and the Mac for
voice. The [live-app runbook](docs/PT_PLUS_RUNBOOK.md#run-the-live-browser-app)
describes how to run a committed revision on your private network.

The [static workout preview](preview/pt-plus/)
lets you choose a plan, start a simulated workout, see reps and elapsed time,
rest, finish, and reset. It runs entirely in your browser.

The development pipeline uses an iPhone bridge for glasses video, a Raspberry
Pi for workout state and decisions, and a Mac for optional voice. See the
[preview and development runbook](docs/PT_PLUS_RUNBOOK.md) for setup, fallback
controls, architecture diagrams, and the physical acceptance checklist. The
`mirrorcoach` package and CLI identifiers are retained for compatibility.

The [portable training handoff](docs/TRAINING_HANDOFF.md) records earlier
Mirror PT research and checkpoints.

## Earlier research

**Latest measured replay:** current/referencegeometry,bands andper-repcounts now
overlaythecompleteHealthfxfront/side demonstration,with1realstance-wideningcue
and4spokenaffirmations.112denseobservations,110newposes,notraining/retuning.
Some samples fall outside storedcriteria;those are notvalidatedformfaults or
accuracyfigures. See [actual rates and limits](benchmarks/training-runs/2026-11-04/four-component-measurement-v2/RESULTS.md).
Combinedchecks:541tests+4subtests(528main+13metric/overlay),twooptional skips.

**Latest joint replay:** one continuous23.8sHealthfx front/side demonstration has
four appropriate selected affirmations with sequentialEnglishspeech and captions.
Two newfrontdetections,threecachedsideposes,no training. These are fourchecked
moments,not per-rep acceptance or continuouscoaching validation. A newly requested
child adds measurement/referenceoverlays,per-rep coverage and a real setupcorrection.
See [joint replay results](benchmarks/training-runs/2026-11-04/four-component-set-replay-v1/RESULTS.md).

**Latest tested increment:** selected squat torso-inclination feedback gives
"Good. Keep your chest lifted." on one existing real positive frame;two synthetic
extra-forward anglecontrols give"Lift your chest a little." No new inference or
training. All four components now have real positive feedback examples;this is
4/4prototypecoverage,not full real correction or combined-video validation.
See [actual inclination feedback](benchmarks/training-runs/2026-11-04/torso-inclination-feedback-v1/RESULTS.md)
and [next task](docs/NEXT_INCREMENT.md). Spinalrounding is outside current scope.

**Current direction (4 November 2026):** preselected squat posture:stance width,
foot direction,hip positioning and back posture. Stance's narrow offline milestone
is preserved. New hip criterion affirms2real following windows;real adjustments
remain unmeasured. Foot3D-features affirm FormFirst and a separately authorized
woman-onlyRunna crop;originalwrong-person stop/third unrun stay preserved.
HMR2's spine head now runs on two existing images;it returns local rig rotations,
not validated back curvature,spine-point coordinates or coaching. No training. Feet/
hips use sourced practices and current movement;no runtime trainer image required.
See [current component results](benchmarks/training-runs/2026-11-04/squat-components-v1/RESULTS.md).
See [actual spine probe](benchmarks/training-runs/2026-11-04/spine-head-probe-v1/RESULTS.md)
for output meaning,asset terms and remaining validation.

Start with [current agent guidance](AGENTS.md), the [posture milestone result](docs/POSTURE_MILESTONE_V2_RESULT.md),
[next bounded task](docs/NEXT_INCREMENT.md), [development protocol](docs/TRAINING_PROTOCOL.md)
and [current handoff](docs/TRAINING_HANDOFF.md).

**Demonstrated so far:** a narrow reference-relative stance setup component and
one nonrepeating cue in an exposed offline replay; also one narrow hip-back
movement teaching event on Healthfx footage with three controls. General posture
assessment and a reliable integrated personal trainer remain unvalidated. The
latest engineering suite has 528 passing tests plus four subtests (two optional
skips);that count is not coaching accuracy.

**Earlier hardware/prototype evidence:** Gen 1 glasses video and simultaneous app
speech worked on iPhone. Live form coaching remains deferred and unvalidated.
The older curl prototype, CLI and iOS bridge remain available below; synthetic
replays do not establish mirror accuracy. Use [the Mac handoff](docs/MAC_HANDOFF.md)
for historical setup, not current experiment priority. Mac is for development;
Pi remains the intended future API host, not an active deployment in this cycle.

## Run the ten-rep replay

Python 3.11+; runtime uses only the standard library. From this repository:

```bash
python3 -m mirrorcoach.cli demo
python3 -m mirrorcoach.cli demo --mirrored --swing --save workout-data/demo.sqlite3
python3 -m mirrorcoach.cli replay path/to/landmarks.jsonl
```

The demo generates **synthetic** landmarks, announces ten completed repetitions
as text and optionally saves a SQLite summary. `--swing` injects upper-arm
displacement to exercise the correction policy. It does not open a camera or
play speech on this host. Engine timings exclude pose inference, capture,
network, and audible speech onset.

## Test

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
.venv/bin/python -m pytest -q
python3 benchmarks/run_synthetic.py
```

HTTP tests use loopback sockets. No cloud account or model download is required.

## Connect an iPhone prototype

```bash
python3 -m mirrorcoach.cli serve --host 0.0.0.0
```

The service prints a temporary pairing token. On a trusted development LAN,
configure the iOS bridge with the computer's LAN address and token. This
development HTTP transport sends four landmarks per frame and retains only set
summaries on the computer. It is a temporary integration harness; an on-phone
engine and on-phone persistence are still needed for the intended local-first product.

Follow [the iOS integration guide](docs/IOS_INTEGRATION.md) for the official Meta
CameraAccess sample, native package, audio routing and fresh-frame callback.
That guide includes foreground operation and hardware acceptance checks.

## Project map

| Path | Purpose |
| --- | --- |
| `ios/` | Swift package: experimental Vision adapter, local API client, native TTS |
| `mirrorcoach/pose.py` | Hardware-independent landmark contract and geometry |
| `mirrorcoach/engine.py` | Curl rules and coaching policy around the reused counter |
| `mirrorcoach/vendor/` | MIT counter and original licence |
| `mirrorcoach/server.py` | Bounded development sessions and landmark API |
| `mirrorcoach/storage.py` | Local SQLite set summaries |
| `benchmarks/` | Synthetic benchmark and real-footage evaluation protocol |
| `research/` | Pinned repository audit and validation evidence |
| `tests/` | Regression and HTTP integration checks |
| `docs/` | Architecture, API, hardware runbook and original handoff |

Read [the technical audit](research/PHASE_0_AUDIT.md),
[architecture](docs/ARCHITECTURE.md), and [provenance](THIRD_PARTY.md) before
extending the prototype. The project repository is
[therealjosemaria/mirrorcoach](https://github.com/therealjosemaria/mirrorcoach).
