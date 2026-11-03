# Teacher cache and timing contract

Historical approved Mac gateway identity: `http://10.167.60.148:8000/v1`, alias `campus-qwen`, environment-variable name `ELEC5620_API_KEY`; no value is archived. Current read-only Mac HEAD returned405, proving service reachability, not authenticated inference/quota. This shell lacks that variable; an SSH session need not inherit the original authorized gateway environment. Do not scrape credentials or copy them onto Pi. No new inference was tested.

Prototype code/tests live under `mac/reference-client/`. It validates explicit development packets, source substrings, timestamps/schema, complete coverage and nontruncated JSON; caches endpoint/model/prompt/packet/budget; records attempts/pending/results. CLI default budget0 is cache-only; positive request budget plus `--allow-text-upload` gates network.13tests passed. Prototype schema is not identical to real relay schemas: do not claim direct compatibility.

Real caches under `pi/runs/pi-preprocessing-b-2026-11-02/`:

- `b-teacher-relay/`:8responses; historical bilingual `cue_en`/`cue_es` prompt.
- `batch02-teacher/b-batch02-relay/`:8responses; original support, faithful English translation and English instruction.
- `batch03-teacher/b-batch03-relay/`:10responses; current English-only schema.

Each `.request-provenance.json` pairs with `.response.json`. Identity hashes are SHA256 of `json.dumps(identity,sort_keys=True)`; preserve original bytes and identity. Raw response preserves reported model `Qwen/Qwen3.8-27B-FP8`, finish reason, usage, latency and content. Real relay identity does not pin endpoint/server weight revision/completeHTTP parameters. Actual relay transport was inline; no durable dedicated original network-runner file was found. A reconstructed client would be a new implementation, not the original runner.

Offline continuity: retain26rawresponses, identities and source-bound transcripts; validate and visually align locally onPi without resending. `verify_teacher_cache.py` audits cache identity/response pairing/JSON, not translation correctness. Missing responses stay pending. No fake teacher, automatic alternate provider, local27B download or credential persistence fallback. New provider/destination/access setup requires specific authorization; existing authorized transcript-only Mac gateway can resume when its network/auth environment is available.

Rejected outputs matter: Seric translation changed knees→feet; excluded. KJ width paraphrase contradicted source; excluded while separately explicit toe direction could be retained. Preserve body part/side/action/degree/phase/load/support/affirmation versus correction in English. Do not invent left/right or "more". Exact substring checks cannot validate a translation.

Instruction is not observation. Speech may precede motion; store native utterance bounds separately from visual windows. Holds support maintenance, not continued lowering. Standing setup instructions may validly prescribe a cue; conversation with no applicable squat task is a different null state from invisible anatomy. No narration-only defect/pressure/bracing/clinical or precise3D spine labels.

Historical `original_spoken_instruction_segments` in someB/back derivatives stored derived visual spans. Native speech timing remains in `original_instruction_windows` or source-hash-bound rawASR. Read `timing-provenance-field-guide-v1.json`; footv2 separates source speech from `source_alignment_packet_visual_segments`. Pairedv1 stores native instruction windows separately from actual selected sourcePTS.

Cut by actual decoded frame indices/PTS; never fabricate frames from rounded ASR times. Snap/merge padded overlapping ranges before extraction; retain container origin and audio/video offsets. H264/FLAC MKV avoids MP4 edit-list frame discard. Use decoded audio samples rather than FLAC final-block container duration, preserve uncertainty and original metadata. Source original files are unchanged.
