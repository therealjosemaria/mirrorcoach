# MirrorCoach working context

Read `docs/MAC_HANDOFF.md` before continuing development. It records the latest
hardware confirmation, tested implementation and the immediate Mac milestone.
Read `THIRD_PARTY.md` before copying upstream code or adding model assets.

- User owns Ray-Ban Meta Gen 1 glasses, an iPhone 14 Pro Max, a mirror and a Mac.
  They confirmed glasses/iPhone operation and video recording. Custom DAT app
  camera access and MirrorCoach audio/inference have not been verified on hardware.
- The first workspace was Linux. Python tests passed there; Swift source was
  never compiled. Inspect the Mac and Xcode rather than assuming they are ready.
- Prioritise an actual glasses-to-iPhone live feed and an app-generated spoken
  cue, then five controlled curls. Use the official DAT sample for device setup.
- The native bridge is a Swift package, not a complete installable iPhone app.
  Its Meta fresh-frame callback is documented but not yet wired to the sample.
- Python runtime uses only the standard library. Run `.venv/bin/python -m pytest -q`
  after meaningful Python changes; integration tests require loopback sockets.
- Do not describe synthetic tests as real-video accuracy or engine timings as
  capture-to-audible latency. Keep model selection open pending actual benchmarks.
- Feki-Tech/ai-gym-coach source has no reuse licence found at the audited revision.
  Do not copy it. Retain the MIT notice for the incorporated upstream counter.
- Never commit developer tokens, signing assets, workout databases or private video.
