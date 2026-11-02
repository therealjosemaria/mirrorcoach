# One-exercise training: squats

30 October 2026. User authorised training and GCP use if needed. No cloud machine
was launched: the initial experiment fits on the development Mac.

## Actual result

Focus on bodyweight squats. Reuse pretrained MediaPipe Pose full 0.10.21 as a
frozen feature extractor. The original learned head is a 99-input, 32-hidden,
3-output MLP (3,299 parameters). This trains a form classifier on a pretrained
pose representation; it does not fine-tune PoseRAC/FitCoach, recognize exercises,
or count repetitions.

Data: Christopher Teng, [Squat Dataset](https://doi.org/10.5281/zenodo.17558630),
2025, CC BY 4.0. Side-view image labels: Good, Bad Back, Bad Heel. Selective HTTP
range downloads fetched 144 images (32,812,401 bytes), avoiding the 824 MB ZIP.
Every selected image passed ZIP CRC/size verification and has a recorded SHA256.
The classifier sees hip-centered, torso-scaled xy joints and visibility, rather
than pixel backgrounds. Data, feature dumps and checkpoints remain gitignored.

Fixed seed 42, 150 epochs, 108 training images, 36 supplied test images:

- Training label matches: 108/108; supplied test matches: **35/36**.
- Zero exact duplicates across sampled splits. Subject/recording identities are
  absent; related frames and other dependence remain possible. This is not a
  subject-independent accuracy estimate.
- Pose extraction 4.67 seconds, head training 0.089 seconds on the Mac.
- Head checkpoint 17,289 bytes; saved/reloaded predictions exactly match.
- Checkpoint SHA256:
  `e8a9f54478a4d168eb7836f370b0b2f40f5fd447b961994bfe5cf8b16ce47680`.

**Independent video replay did not establish useful feedback.** On the prior
12 Minute Athlete cropped 40-second squat/tutorial clip, 640/640 sampled frames
had poses. Predictions: Bad Back 220, Bad Heel 417, Good 3, including form labels
during the standing explanation. No expert video form labels are available.
This exposes out-of-domain/phase behavior; scores must not trigger spoken cues.
Replay took 10.64 seconds; head median 0.068 ms/P95 0.084 ms. Mac CPU timings
are not Pi performance or capture-to-audible latency.

## Next training data

Keep the pretrained pose stage. A temporal model needs explicit rest/standing,
descending, bottom and ascending annotations, repetition events, and separate
labels for visible faults. Split people and source recordings before generating
overlapping windows or flipped/cropped copies. Evaluate rep events, false cues
during rest, per-fault precision/recall and low-visibility abstention. Good/Bad
labels alone cannot justify a specific correction. The inspected test set must
not be reused as a new untouched test after tuning.

A promising larger source is Sai Prashanth et al.,
[A Multi-View Raw Video Dataset of Seven Fitness Exercises with Good/Bad Form Labels](https://data.mendeley.com/datasets/kgbb3yn47p/3),
V3, DOI 10.17632/kgbb3yn47p.3, CC BY 4.0. It reports 26 subjects, three views and
subject IDs. Its three 2.9 GB ZIPs duplicate the same footage in different layouts;
only one layout is needed. Direct download returned 403; normal browser download
timed out. No completed archive was obtained. Its binary labels still need
fault/phase/event annotations for targeted feedback and rep timing. Pi credentials
were not read; no footage was uploaded to GCP.

## Reproduce

Environment `/tmp/mirrorpt-research-venv`; direct dependencies recorded in
`research/offline-requirements.txt`. Downloader requires the inspected private ZIP
index at `benchmarks/private/offline/squat-dataset/index.json` (names, methods,
CRCs, sizes and offsets); that prerequisite is not auto-downloaded by the script.

```bash
# Download the balanced sample with CRC checks and provenance manifest.
.venv/bin/python scripts/fetch_squat_sample.py --root benchmarks/private/offline/squat-dataset
# Extract frozen pose features, train, and verify checkpoint reload.
XDG_CACHE_HOME=/tmp/mirrorpt-cache MPLCONFIGDIR=/tmp/mirrorpt-mpl /tmp/mirrorpt-research-venv/bin/python scripts/train_squat_form.py --root benchmarks/private/offline/squat-dataset --output benchmarks/private/offline/results/squat-form-v1 --epochs 150
# Evaluate the separate video with speech disabled.
XDG_CACHE_HOME=/tmp/mirrorpt-cache MPLCONFIGDIR=/tmp/mirrorpt-mpl /tmp/mirrorpt-research-venv/bin/python scripts/replay_squat_form.py --checkpoint benchmarks/private/offline/results/squat-form-v1/squat-form-exploratory.pt --video benchmarks/private/offline/prepared/12minuteathlete-air-squat-body-256x384.mp4 --output benchmarks/private/offline/results/squat-form-v1/video-replay.json
```

## Retention

Keep concise decisions/results/provenance, code/environment, useful checkpoints
and test material. Negative summaries prevent repeated work; they need little
space (earlier benchmark JSONs total 76 KB). Removed the reproducible FitCoach TAR
and classifier-only export: 231,081,197 bytes. Original inference weights remain;
the runner recreates its export. Keep the 33 MB labelled sample while active.
Delete source media only after verifying derivatives, labels and provenance.
Deleting originals does not change training-use rights; existing influencer
clips remain inference-only. No trained model has passed a live-feedback gate.
