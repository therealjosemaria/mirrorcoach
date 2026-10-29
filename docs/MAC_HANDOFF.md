# MirrorCoach — continue development on the Mac

Handoff date: 29 October 2026 (Australia/Sydney).
Repository: https://github.com/therealjosemaria/mirrorcoach (private).

## Latest user confirmation

The user has Ray-Ban Meta **Gen 1**, an **iPhone 14 Pro Max**, a physical mirror
and a Mac. They have already tested the glasses with the iPhone and successfully
recorded live video. Preserve that progress; do not repeat basic consumer pairing
unless there is a connection problem.

Recording video with the existing glasses/phone software does not establish that
our own DAT app can consume camera frames. **That is the next compatibility test.**
The Mac's model, macOS version, Xcode installation, iOS version and glasses firmware
have not been inspected. The originating workspace was Linux, so it could not
check Xcode on the user's Mac.

Meta's official [FAQ](https://developers.meta.com/wearables/faq/) lists Ray-Ban
Meta Gen 1 and Gen 2 as supported by DAT, with capability availability varying
by device. Hardware validation is still required for the selected SDK/firmware.

## First action on the Mac

Clone this private repository using the user's authenticated GitHub account:

```bash
git clone https://github.com/therealjosemaria/mirrorcoach.git
cd mirrorcoach
```

Open this folder in Codex on the Mac and give it the continuation prompt below.
If GitHub asks for credentials, use GitHub CLI/credential-manager or GitHub Desktop
authentication; do not paste account tokens into project files or this handoff.

Inspect the actual environment:

```bash
sw_vers
uname -m
xcode-select -p
xcodebuild -version
python3 --version
git status --short
```

Command Line Tools alone are insufficient for building/running the iPhone app;
we need the full Xcode application. If absent, install Xcode from Apple's official
distribution, open it and complete its setup. Check Mac/macOS compatibility before
installing or choosing the SDK revision. The user may need to sign in to Apple
and handle signing, device trust or system prompts on their own devices.

The audited [CameraAccess README](https://github.com/meta/meta-wearables-dat-ios/blob/bbae597cd1c748cd29b9375a1624a8d75b1c9e14/samples/CameraAccess/README.md)
requires iOS 17.2+, Xcode 26.4+ and Swift 6.3+. These are that revision's requirements,
not an assertion that the user's installed tools satisfy them. Do not silently
switch SDK versions; record the actual revision and adapt its APIs deliberately.

## What is already in the repository

- `mirrorcoach/`: runnable Python curl engine, generated landmark fixtures, CLI,
  local HTTP service, cue policy and SQLite summary persistence.
- `mirrorcoach/vendor/`: a reused MIT-licensed upstream counter and original notice.
- `ios/`: original `MirrorCoachBridge` Swift library using Apple Vision as an
  experimental pose adapter, an HTTP client and AVSpeechSynthesizer output.
- `tests/`: engine regression and real loopback HTTP integration tests.
- `research/PHASE_0_AUDIT.md`: three upstream audits, pinned revisions, licence
  decisions, benchmark review and what remains unresolved.
- `research/VALIDATION.md`: exact prior test results and environment limits.
- `docs/IOS_INTEGRATION.md`: detailed Meta sample, fresh-frame and audio connection guide.
- `docs/API.md`, `docs/ARCHITECTURE.md`, `benchmarks/README.md`: contracts and evaluation plan.
- `docs/PROJECT_HANDOFF.md`: original product request, retained for context.

This is **not yet a complete installable iPhone application**. The Swift package
has not been compiled and its documented connection into Meta's sample has not
been implemented. No phone signing credentials or model weights are included.

## Prior verification and limits

- MirrorCoach: **18 tests passed** on Linux, including ten-rep HTTP replay and
  saved summaries. Three synthetic benchmarks each counted ten expected curls.
- MIT upstream backend: **102 tests passed**.
- Feki reference: **12 properties × 300 cases passed**. Its broader selftest failed
  at its OpenCV-dependent check; voice and MediaPipe checks were skipped.
- Python wheel built successfully and included the retained third-party licence.
- No Swift build, custom DAT live feed, mirror-video accuracy measurement,
  audible-latency measurement or physical coaching demonstration has happened.

Temporary upstream audit checkouts and the old virtual environment are **not** in
GitHub and need not be transferred. Recreate only what the Mac work requires.
No Feki source is incorporated because a reuse licence was not found. No production
pose model is selected; Vision is a candidate for the first hardware experiment.

## Immediate milestone: camera plus one spoken cue

1. Check the Mac, Xcode, iPhone iOS, firmware and Meta AI Developer Mode. Use the
   official sample's registration and permission setup. Ask for device-only input
   when needed; complete available source/build work independently.
2. Check out the official SDK in a separate directory, preserving its own instructions:

   ```bash
   git clone https://github.com/meta/meta-wearables-dat-ios.git
   cd meta-wearables-dat-ios
   git checkout bbae597cd1c748cd29b9375a1624a8d75b1c9e14
   open samples/CameraAccess/CameraAccess.xcodeproj
   ```

3. Select the user's Apple signing team, use an appropriate unique bundle identifier,
   build for the connected real iPhone and address compile/signing issues. Keep
   credentials and signing material outside Git.
4. On the iPhone, use **Connect → Start Session → Preview**. Confirm the live
   mirror view reacts to arm movement. Keep the sample foregrounded.
5. Add an app-generated short speech test such as “MirrorCoach connected.” Select
   and verify the glasses' actual audio route. Confirm it is heard through the
   glasses while camera streaming remains active. Ordinary music playback alone
   does not verify our app's speech path.

**Acceptance:** a genuine live feed from Gen 1 glasses visible on the iPhone, plus
an utterance generated by our app heard through the glasses. Record device/tool
versions, build result and hardware evidence. This milestone needs no exercise AI.

Meta's sample is subject to its developer terms. Do not redistribute its sources
in this repository merely because they are viewable on GitHub; keep the upstream
checkout separate and record any integration patches/provenance appropriately.

## Next milestone: five controlled curls

After the camera/audio test passes:

1. Compile and fix the native bridge with the actual Mac toolchain. Link it into
   the sample and implement the fresh decoded-frame callback described in
   `docs/IOS_INTEGRATION.md`. Do not feed held-last preview images into inference.
2. Recreate the Python environment in this repository using Python 3.11+:

   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install -e '.[test]'
   .venv/bin/python -m pytest -q
   .venv/bin/python -m mirrorcoach.cli demo --mirrored --swing
   .venv/bin/python -m mirrorcoach.cli serve --host 0.0.0.0
   ```

3. Configure the bridge with the Mac LAN address, current service pairing token
   and actual glasses audio-output UID. Keep the token out of commits. Complete
   the debug local-network/ATS configuration as needed.
4. In a controlled single-person mirror scene, start `coach.start(target: 5)` and
   try five slow curls without weights. Confirm real frame timestamps, orientation,
   count output, audible counts and saved summary. No phone interaction during the set.
5. Fix integration failures before adding exercises or conversation. Then progress
   to the original ten-rep milestone and labelled mirror-video benchmarks.

The development service runs on the Mac and stores summaries there. Moving the
engine/storage onto iPhone remains future work. Multi-person identity, reflection
label stability, validated form rules, voice commands and a skeletal overlay are
not implemented. The “rest ninety seconds” cue does not start a timer.

## Paste this into the new Mac chat

> Continue MirrorCoach from this repository. Read AGENTS.md,
> docs/MAC_HANDOFF.md, docs/IOS_INTEGRATION.md and THIRD_PARTY.md first.
> I have Ray-Ban Meta Gen 1 glasses, an iPhone 14 Pro Max, a mirror and this Mac.
> The glasses and iPhone already work together for video recording. Check this
> Mac for full Xcode and inspect the actual tool/device versions. The immediate
> objective is to build Meta's official CameraAccess sample, get the glasses'
> genuine live feed on my iPhone and hear one message generated by our app through
> the glasses while streaming. Then compile/wire the existing MirrorCoach bridge
> and work toward five controlled curls. The native bridge is uncompiled source,
> not a complete app, and its fresh-frame hook is not wired. Preserve the tested
> Python counter and licence notices. Work through setup/build/integration issues,
> asking me only for device interaction or missing information you cannot obtain
> here. Do not treat synthetic counts as a validated live coaching demo.
