# Reproduce checks and continue safely

Requirements: existingPython3,FFmpeg/ffprobe; Pillow for image processing; pytest only for existing teacher tests. Do not install anything as a side effect of verification. Pi's existing official whisper.cpp/model are external assets identified by receipt/hash. MLX/student training dependencies belong to the training owner, not this preparation verifier.

## Offline archive verification

From this directory:

```sh
python3 verify_pipeline_archive.py
python3 verify_teacher_cache.py > teacher-cache-verification.json
cd pi/runs/acquisition-100
python3 -m unittest test_acquisition_registry test_pi_section_transfer test_section_receiver_paths -q
```

These tests use temporary fixtures and no test media downloads. CurrentBguard parity can be checked separately:

```sh
python3 - <<'PY'
import sys,unittest,pi_section_transfer_b
sys.modules['pi_section_transfer']=pi_section_transfer_b
r=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromName('test_pi_section_transfer'))
raise SystemExit(not r.wasSuccessful())
PY
```

Teacher prototype tests from archive root:

```sh
PYTHONPATH=mac/reference-client python3 -m pytest mac/reference-client/tests/test_transcript_prep.py -q
```

To rehash retained original videos on the authorized Pi, run archive verifier with `--pi-root /home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt`. A different restored root can be supplied; this verifies mapped media but does not rewrite historical packets/code. All100 were already checked during export. Never refetch a missing/denied source automatically to satisfy this check.

## Source/ASR restoration

Use `audit-summary.json` source paths/hashes and the canonical split to locate retained assets. Only70training sources may enter new preprocessing. Reuse normalized text/cached ASR first. `pi_recover_transcripts.py` is the current recorded recovery entry point at the original Pi paths. It takes a nonblocking ASR-worker lock and checks split/source hashes. It can perform platform-caption network requests and whole-source ASR, so do not run it merely to verify an archive or after authorization changes. Keep the54/4/12review distinctions; no forced labels.

Existing runtime can be checked without running inference:

```sh
sha256sum "$PI_ROOT/runs/acquisition-100/tools/whisper-cpp-v1.9.5/ggml-base-q5_1.bin"
"$PI_ROOT/runs/acquisition-100/tools/whisper-cpp-v1.9.5/build/bin/whisper-cli" --help
ffmpeg -version
```

If a replacement authorized machine needs rebuilding, official source is `https://github.com/ggml-org/whisper.cpp`, recorded tagv1.9.5/commitd1be6fde11ac6e0407606b4e42fe72d34add8037. Standard localCMake build recorded in configure/build logs; model from officialggerganov/whisper.cpp repository must match recordedSHA. Prefer existing retained assets; new software/download/sudo/credentials/security actions require the applicable permission. This archive does not contain the59.7MBmodel/binary/upstream checkout.

## Teacher cache and no-access path

Do not resend26completed requests. Raw identities/prompts/responses stay under their relay namespaces; selection proposals must pass source quote/translation/person/phase/context/frame checks onPi. Prototype CLI exists under `mac/reference-client/scripts/prepare_transcript_cues.py`; `--help` is read-only and default request budget0 consumes cache only. Its strictdevelopment schema differs from real relay packets, so it cannot be blindly substituted for the historical inline transport. Keep missing requests pending; no fabricated/alternate-provider fallback. University key stays in the existing authorized Mac process environment, never a CLI argument/Git/Pi.

## Section/frame replay and current paired packet

Read current module `pi_section_transfer_b.py`; it exposes guarded selection/partition, actualframePTS/range snapping and cached extraction primitives. Reproduce only with the original hash-bound transcript/selection/source/split artifacts. Builders encode actual reviewed per-source choices; do not treat them as an automatic judge. Published packets/sha exist and are immutable, so reruns should stop rather than overwrite. Make a new version for new bounds/crops; record native quote times separately from visual spans. The oldH264/AACMP4engine remains for historical evidence, not the current241/240fix.

Paired preparation sequence was `audit_back_dual_view_v1.py` → `stage_dual_view_dense_audit.py` → actual visual review → `build_back_dual_view_candidates_v1.py` → `add_back_dual_view_contexts_v1.py` → actual rendered-pair review → `publish_back_dual_view_pilot_v1.py`. These are historical reviewed choices and fixed paths; do not rerun them over published outputs. Use packet transforms/sourcePTS/nativeframe hashes to inspect/verify. Fullstream duplicates in control are intentional. Pairing is one section; no relabeling positive maintenance as observed defects.

Existing pixel bundle onPi: `runs/pi-preprocessing-b-2026-11-02/back-dual-view-pilot-v1/checked-paired-frame-bundle.tar`; Mac delivery: `/Users/josemosciaro/Documents/Codex/2026-11-02/task/acquisition-100/back-dual-view-pilot-v1-delivery/`. BundleSHA c33554f7d149bdb77f921bfea6687debdccd359b38505d6f7fc76e3475129cc1. Onlychecked bundle/packet/receipts move toMac; verify hash, safe relative archive paths and decode. Originals remainPi. No new extraction/training is part of this archive task.

## Portability boundary

Historical scripts contain absolute paths; binaries/media are external. Git alone cannot recreate missing pixels/checkpoints. Preserve original immutable evidence and hashes, parameterize new active code or record deliberate path-mapped derivatives for a new machine. Do not mass-rewrite oldprovenance, change official split roles, unsealtest, rerun cleanup scripts or assume a clone gives network/auth access. `CONNECTIONS.md` records tested SSH/VPN paths and exact limitations.
