# Pipeline/task audit v1 — completed without training

## Outcome

Reviewed30section records from16unique source recordings/families, all matching the
v4 training-pool identities. Verified240delivered frame references; opened all30
contact sheets containing those frames. Torso sheets show four context frames plus
four supplementary torso crops; the historical control actually used duplicate
full-body streams, not those torso crops. Broader/feet sheets show eight existing
source frames each; they are prepared packets, not proven student postprocessor
inputs.22sections are candidates with explicit context;8need revision. No example
is automatically training-ready. No checkpoint changed or was promoted.

Matched43selected transcript spans against17hash-verified Pi-native cached ASR
files (322,254bytes total). Text and native start/end values match. This establishes
cached provenance, not independent audio/transcription truth. Earlier instruction
windows stay earlier; they are not shifted onto demonstration time. No new ASR,
teacher/student inference, acquisition, paid compute or dependency installation.
No media, transcript cache or tensors are published. Review images remain ignored.

## What was wrong or unproven

- Acquisition was ahead of usable supervision:100recordings are not100aligned
  coaching examples. This audit has30sections, including repeated intervals and
  related tasks. Eight records across three already-exposed pilot families remain
  diagnostic; they cannot quietly become fresh validation or new training.
- Some targets lost meaning: Emily's upright-torso source became only steady.
  Other targets combine stance/chest or knees/back, complicating one-cue learning.
- Some source sections switch view: UCLA chest, Washington knees and Hawkes
  knees/back. They can teach components, but cannot supply unqualified continuous
  trajectories or tempo. Runna needs demonstrator/instructor separation.
- Source-prescribed maintenance is not proof of a detected error. Good reference
  images support teaching, not necessary-correction accuracy or injury reduction.
  Near-static low presentations are not verified physical hold-duration truth.
- The historical setup exception and intended actor were already in the executed
  prompt. Missing setup wording is therefore not a sufficient explanation of its
  failure. The model failed despite some correct task specification.
- Historical torso control had4unique instants duplicated into2streams. Broader
  packets have8actual source instants. These representations are not interchangeable
  evidence of temporal ability, and future processor receipts must be frozen.
- The audit reader initially assumed original filenames equalled tar member names.
  Delivered bundles use selection ordinals; all requested bytes were present and
  hash-matched once addressed correctly. This was a reader assumption, not a
  corrupt packet or model defect. A regression test now protects that mapping.

## Evidence and readiness

`reviewed-records.json` records every opened frame hash, actual visible evidence,
source/span checks, candidate meaning, actor and decision. `prospective-packet.json`
is a proposal, not runnable training input. `executed-prompt-receipt.json` preserves
historical prompt evidence with visual placeholder repetition removed for reading.
`inventory.json`, `selection.json` and `native-asr-receipt.json` retain identities
and recovery locations. `summary.json` contains counts without model-quality claims.

Contexts:18maintenance,8setup,3rest/transition,1absent-actor. This audit added
zero continuous-tempo truth labels and zero necessary-correction truth labels.
It does not validate rep counts, speed feedback, mirror robustness or live coaching.

Decision: GO for packet/task repairs in `TASK_CONTRACT.md`; NO-GO for another
optimizer run on unchanged ambiguous inputs. Step152 remains the narrow incumbent.
Rejected164/188/200/206/255/264/304 remain rejected, not rescued by a new rubric.

## Cycle reassessment

Keep: positive references, native transcript provenance, source-family roles,
checked Pi deliveries, explicit limits and same-case regression gates.
Change: freeze a deployable task and component-specific semantic rubric before
optimizing; distinguish audit labels from student inputs; inspect actual frames
before attributing failures to loss or encoder capacity.
Stop: repeated short runs on the same six rows with simultaneous semantic/input
changes; treating lower loss, silence, more collected videos or tests as useful
coaching improvement. Earlier larger replay runs also failed, so more replay alone
is not an established remedy. A new model/training budget follows a falsifiable
fit/representation question, not another unbounded sweep.

This cycle improved evidence and experimental readiness. It measured no neural
coaching gain. Next closure must demonstrate specific source-supported cues while
retaining the exact earlier correct cases; documentation alone cannot close that
learning milestone. Validation and publication results are recorded separately.
