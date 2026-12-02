# Persistent Mac core preparation and reconnect verification — 11 November 2026

**The internet recovery worked. The released trained Stream-VLM/LLaMA-2-7B core
is now recovered, converted, reloaded and executed locally on the Mac. Full
BioCoach coaching remains untested because matched body/reference inputs are
not available.** No cloud compute, training, new pose calls or production change.

## Actual results

| Check | Observed result |
|---|---|
|Physical reconnect|169,369,228 additional bytes in a12second observation; zero transfer errors, no manual restart during that check|
|First full download|All6official parts,11,162,650,806bytes, verified and converted|
|Persistent recovery|All6parts match their first successful SHA256values|
|Model coverage|549source tensors accounted for:354model tensors,97LoRA pairs and1shared embedding alias;0missing/unexpected|
|Quantized core|270INT4linear layers in345shards;3,991,915,344bytes;0trainable parameters|
|Offline full-core reload|10.84seconds from local shards; all shard fingerprints checked|
|One trained-core forward|4.70seconds; finite logits `[1,4,32064]`; all9trained visual-attention blocks executed|
|Memory counters after forward|4,174,682,112bytes currentMPS allocation;5,690,327,040bytes driver allocation;793,837,568bytes process peakRSS|
|Helper tests|25pass, including cold-process restore with runtime bin removed fromPATH|

Memory counters describe different allocations and should not be added as a
measured total. Timing is one cold structural forward with caching disabled,
not a generated coaching reply, sustained stream benchmark or end-to-end latency.

The full-core check used the first previously extracted Healthfx ORIGINAL squat
feature map, shape `[1,1,35,1280]`, and a short token input. Python socket connections
were deliberately blocked and tokenizers loaded with local-only settings.
Hooks confirm layers6/8/10/12/14/16/18/20/22ran. No body fusion or coaching text
was generated. This is an execution/compatibility result, not exercise recognition,
coaching usefulness, modality-sensitivity or complete BioCoach validation.

## Internet interruption behavior

The worker retries temporary connectivity errors with capped backoff and resumes
from each file's saved offset. It waits for reconnection for up to24hours per
launch; expiry retains partials. Bad ranges, permanent access errors, disk-limit
violations or changed recovery hashes stop the run. Conversion is forced offline.

The real reconnect log shows waiting parts returning to downloading, followed by
increasing byte counts and successful completion. Controlled tests additionally
simulate startup-offline and a midstream disconnect; exact file/hash equality is
checked. Internet loss did not require restarting the original download.

## Separate storage failure and repair

After the first conversion reported success, both temporary asset/runtime roots
were observed missing. Bounded searches found no relocated copies. The user
reports no removal; the cause is unknown. We did not establish an OS cleanup,
reboot, other agent or human as the cause. Original successful records remain in
`history/first-successful-conversion/`; no historical result is rescored.

Reusable large artifacts should not have been left under temporary storage.
They now live in the verified Git-ignored directory:

`/Users/josemosciaro/meta_pt/benchmarks/private/biocoach/`

The runtime, pinned source, approved base configuration, original weights, INT4
shards, fusion and encoder features are there. The approved609byte LLaMA config
was reconstructed from recorded contents and matched its earlier authenticated
SHA256byte-for-byte; no new token was requested. The public release supplied its
own trained tokenizer. Actual special IDs are vision32000, answer32005,
answer-end32006; these were read from the archive, never guessed.

Recovery required a separately recorded repeat download because no weight backup
was found. Every recovered part matches the first download's hash. The original
fusion55,074,676byte file matches its earlier hash and all9tensors are finite.
The regenerated real Healthfx feature array matches the first array byte-for-byte.
SHAPY149training/74benchmark subject rows were also restored; they are not
assigned to the unrelated Healthfx subject.

Readiness now checks the real manifest and all345shard files, so an old success
report cannot certify deleted assets. This reduces stale-status risk; it is not a
backup service or a guarantee against deletion of the persistent cache.

## Loader failure retained and fixed

The first cold reload failed before any model forward: the installedninja binary
was absent from the fresh processPATH. Earlier tests quantized before restoring,
which incidentally initializedPATH and concealed the startup defect.

The common runtime initializer now runs for both conversion and restore. A new
fresh-process test starts with `/usr/bin:/bin` only and successfully restores a
quantized shard. The subsequent full-core load and the one permitted forward pass.
`COLD_RESTORE_FIRST_FAILURE.json` preserves the0forward failure; the failed load
is not counted as a successful inference or hidden retry of a scored answer.

## Preserved scope and remaining work

All185protected source/test/report files and the original Git index remain
unchanged. Existing MediaPipe geometry, Reference Posture Model, coaching rules,
Michael audio and completed videos are not replaced. Model weights, raw videos
and runtime remain outside tracked Git content. No new coaching video rendered.

Still needed for a full BioCoach squat evaluation: the actual golden references,
a same-subject/same-video body/SHAPY/HSMR input bundle or authorized body-model
processing of the selected video, and the complete BioCoach wrapper integration.
The available original fusion was recovered but was not used in this core
forward. The bio-augmented checkpoint remains a distinct unverified/unreleased
artifact; no claim is made that this is the complete paper system.

Next action is reference/body-input admission, not automatic training, cloud
rental, another generic VLM or replacement of the working coach. This task has
established actual Mac execution of the trained core, beyond the earlier tiny
random-weight structural probe.

Raw evidence: `REAL_RECONNECT_VERIFICATION.json`, `DOWNLOAD_RESULT.json`,
`CORE_CONVERSION.json`, `FULL_CORE_CHECK.json`, `STORAGE_LOSS.json`,
`STORAGE_RECOVERY_RUN.json`, `BIOCOACH_INPUT_RECOVERY.json`,
`REAL_VIDEO_FEATURES.json`, `PRESERVATION_AFTER.json`, and the history directory.

Official source pin:
[BioCoach5ff175d9](https://github.com/VILab-Drexel/Biocoach/tree/5ff175d9eb615637450867c849dfc101fd41ecba).
Weights:
[Qualcomm Stream-VLMv1.0](https://github.com/Qualcomm-AI-research/FitCoach/releases/tag/v1.0).
The memory-mapped/meta loading approach follows
[PyTorch's loading recipe](https://pytorch.org/tutorials/recipes/recipes/module_load_state_dict_tips.html).
These primary-source methods informed the port; the timings and execution results
above were measured locally, not taken from paper scores.
