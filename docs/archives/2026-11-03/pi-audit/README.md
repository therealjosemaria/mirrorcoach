# Portable Mirror PT pipeline evidence

Start with [PIPELINE_HANDOFF.md](PIPELINE_HANDOFF.md). Then read [CONNECTIONS.md](CONNECTIONS.md), [TEACHER_AND_TIMING.md](TEACHER_AND_TIMING.md), [REPRODUCE.md](REPRODUCE.md), and [GAPS_AND_INTEGRATION.md](GAPS_AND_INTEGRATION.md).

`export-index.json` maps1689Pi text/code artifacts to original/export hashes and redactions; `mac-export-index.json` maps61Mac source/receipt files. `audit-summary.json` contains100actual source-file hash checks, canonical split counts, registry state, teacher cache inventory and prepared packet identities. `MANIFEST.sha256` hashes the final staged text tree. Original media/weights remain external, not insideGit/archive.

Verification evidence: `verification-run-2026-11-03.json`, `final-archive-verification.json`, `teacher-cache-verification.json`, `connections/reverse-ssh-verification.json`. No active training, new collection or teacher request is part of this handoff.

Integration owner: thread `01a194a1-a342-773d-9cd4-1f478af7c006` through parent `01a18c8f-d5a9-7137-a6e9-5a91e95f80ea`. This worker does not writeGit. Live private-main comparison/commit/push remain owner tasks; do not confuse staging or snapshot comparison with a successful GitHub archive.
