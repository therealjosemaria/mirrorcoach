# Landmark development API

Every request is POST with `Content-Type: application/json` and
`Authorization: Bearer <token printed by service>`. The token changes on restart.
This HTTP harness is for a trusted development LAN, not public hosting.

`POST /sessions` accepts `{"target":10}` and returns `{"session_id":"<uuid>"}`.
Target must be an integer from 1 to 100. At most 16 sessions may remain open.
Optional `"counts_only": true` disables experimental form observations/corrections
and requires confidence >= 0.60 only for shoulder, elbow and wrist. Hip is still
present in each frame's schema but does not gate counting in this mode. The
default is `false`, retaining the existing four-joint confidence requirement.
`counts_only` must be a JSON boolean. This mode isolates the elbow-counting trial;
it does not establish real-video counting accuracy.

`POST /sessions/<uuid>/frame` accepts one selected arm:

```json
{
  "timestamp": 0.05,
  "person_id": "calibrated-person-1",
  "points": {
    "shoulder": {"x": 400, "y": 200, "confidence": 0.99},
    "elbow": {"x": 400, "y": 300, "confidence": 0.99},
    "wrist": {"x": 420, "y": 400, "confidence": 0.99},
    "hip": {"x": 400, "y": 450, "confidence": 0.99}
  }
}
```

Coordinates use equal x/y units, normally pixels after upright orientation,
top-left origin. Confidence is 0–1. All values must be finite; timestamps must
strictly increase in capture seconds. Send confidence-zero points during tracking
loss. A `.jsonl` replay is one such object per line, without a containing array.

Responses contain `exercise`, `status`, `phase`, `reps`, `target`, nullable `cue`,
`observations`, and nullable `elbow_degrees`. `status` is `tracking`, `tracking_lost`
or `complete`. Curl `lifting` means decreasing elbow angle and `lowering` means
increasing angle. An observation is a measurement heuristic with landmark
confidence, not a calibrated probability of poor technique.

At target completion the server saves a summary automatically. The final cue
appears once; later frames cannot increment the completed set.

`POST /sessions/<uuid>/finish` with `{}` saves a summary and removes active state.
Finish also records incomplete sets. Repeated finish returns 400 because the
session is gone; SQLite's primary key prevents duplicate summary rows.

Invalid input or unknown sessions return 400; invalid token returns 401; local
storage failure returns 503. Sessions are in memory until finish/restart. No API
automatically starts another set, recognises an exercise, or records weight.
