# University preparation adapter — bounded result, 2 November 2026

Actual university inference: one authorized text-only synthetic packet, three segments.
3.0103 seconds,353 input/242 output tokens. The response model field reports
Qwen/Qwen3.8-27B-FP8, behind campus-qwen alias. Two faithful short-support cue
records (ordinary squat lowering; intentional low pulse), one marketing abstention.
All support substrings/timestamps/context records passed structural validation.
Second identical call hit cache without another request. This proves useful small
preparation mechanics, not corpus-scale extraction accuracy or coaching quality.
No private media or third-party transcript was uploaded; key remained in process
memory and was not copied into this project. No retail app/VPN changes.

Existing connection guides and project guidance were inspected: no explicit
course-only prohibition or numerical university quota found in that limited
material. Comprehensive institutional-use policy, retention and actual quota
remain unconfirmed; do not run bulk source processing on that assumption.
The standard /v1/models endpoint returned404; no private/admin endpoints probed.
The successful chat response provides model name, not pinned university revision.

## Delivered interface and exit plan

mirrorcoach/transcript_prep.py is opt-in text preparation, unrelated to production
camera/speech defaults and local gradient training. scripts/prepare_transcript_cues.py
accepts an existing JSON packet, provider URL/model,cache path and bounded request
budget; zero budget defaults to cache-only. Network calls require explicit CLI
--allow-text-upload. Credential is read from an existing environment variable;
no project dotenv/secret persistence. For the university use its existing
ELEC5620_API_KEY environment and campus-qwen alias. Never put secret values on CLI.

Records preserve original packet, raw segment text, source family, development
split, rights label, ASR uncertainty, instruction support, exact source times,
requested/response model, prompt version/hash,usage and latency. Parser rejects
invented support, missing coverage, duplicate segments and evaluation packets.
Source-family eligibility must still be established by the existing corpus
manifest: a caller-supplied development label is not proof against leakage.
Outputs remain proposals: exact-span checks cannot validate all semantic claims.
No model becomes an independent mandatory judge or invents biomechanics.

Cache/queue files are append-only. Completed results work offline, with no API
key. Pending packets remain intact when service/budget fails. Defaults are serial,
max2 attempts/invocation,max1200 output tokens; bounded retry only for temporary
HTTP failures, never fake success. Caller tracks total project budget before
repeated invocations; limits are not a lifetime quota. Preserve cache and module
version. An alias may change weights; use a new cache namespace for a newly
identified provider revision. Alternate OpenAI-compatible provider URL/model can
be configured after its permissions are established; no automatic hosted fallback.
Local ASR/pose/reference processing and our MLX LoRA training do not require Qwen.

## Model portability

Official public checkpoint matching reported model identifier:
https://huggingface.co/Qwen/Qwen3.8-27B-FP8
Official model card declares Apache2.0, FP8 Transformers-format weights, native
image/video capability. University image/video API acceptance was not tested.
Public metadata revision017b9c7af6b5689d5dd426a76e0bc077eb5ca20a:
66 safetensors files,30,866,866,928 bytes (~30.87GB),before runtime/KV/activation
memory. This FP8 release is unsuitable as a straightforward resident model for
our16GB Mac or8GB Pi. No weights downloaded. Public release may differ from a
custom university revision; API access offers no university weight export or
remote optimizer access. No documented custom-checkpoint export found in the
available guides; ask service administrator if that exact asset is needed.
Saving our prepared records and our own2B LoRA checkpoint is the practical exit.

## Actual local training continuity, separately verified

Restored step20 adapter and Adam state; step21 exactly matches uninterrupted
continuation (all adapter/optimizer arrays,maxdifference0.0). Representative
8-native-frame/546token/91supervised-token microbatch1 training ran10updates to
step31. Mean warm1.5069s,peakMLX4.552GB;original frozen base unchanged,save/reload
losses exact. Full details reside in runs/lora-resume-representative-2026-11-02/
training_smoke_2026-11-02/resume_representative_2026-11-02/RESULTS.json.
All20backup payload files,total8,456,029bytes,independentlySHA256verified onPi.
Original step20 and original archive untouched; step31 is latest neural checkpoint,
not a validated trained coach. No active training or acquisition process.

Focused tests:12passed on existingPi pytest9.2.0. No new dependencies installed.
No deletion/cleanup performed. Full100-video training/preparation not launched.
Next: source-rights/permitted-text packet admission and bounded real-source
extraction evaluation before bulk request work; proceed existing public collection
and local preprocessing independently. No new access approval is currently needed
forPi: normal SSH succeeded onthis attempt,so no freshauthlink was necessary.
