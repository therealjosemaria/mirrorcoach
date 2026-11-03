> **Continue the training project:** [Portable training handoff](docs/TRAINING_HANDOFF.md).
> Current Pi/Mac/university architecture, all attempt records, checkpoints and recovery.

# Mirror PT

Mirror PT is the product name; existing `mirrorcoach` package and CLI identifiers
are retained for compatibility.

**Continuing on the Mac? Start with [the Mac handoff](docs/MAC_HANDOFF.md).**

**Current work:** offline evaluation of existing frozen checkpoints on public
exercise videos. The Mac is a development machine; Raspberry Pi 5 is the intended
future API host. No training or Pi deployment is underway. See the
[offline validation record](research/VALIDATION.md#offline-model-and-video-evaluation--30-october-2026).

Phase 0 research and a runnable curl-coaching prototype for Ray-Ban Meta glasses
and iPhone. The prototype takes selected-person pose landmarks, counts a set,
produces concise cues and saves a local summary. It reuses an MIT-licensed exercise
counter rather than rebuilding that state machine.

**Status (30 October 2026):** live Gen 1 glasses video and simultaneous app speech
are confirmed on the iPhone. The bridge source now compiles inside a separate
local CameraAccess sample and sends Vision landmarks to the Mac service. Python
has 23 passing tests. A five-curl hardware demonstration is still in progress;
mirror counting accuracy, mirror-body identity, exercise recognition, voice
commands and sub-second audible coaching remain unvalidated. See the handoff
for exact hardware evidence and the current pose-tracking investigation.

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
