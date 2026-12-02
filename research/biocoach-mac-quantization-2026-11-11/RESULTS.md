# Quantized BioCoach on this Mac — 11 November 2026

**Verdict: a Mac port is plausible, but full quantized BioCoach is not currently
runnable from our available artifacts and inputs.** We actually executed the
released fusion component in CPU INT8 and GPU FP16. We did not execute BioCoach
on a real video or generate advice. Working Mirror PT is unchanged.

## Actual tests

Hardware: Apple M1 Pro, 16 GiB unified RAM, MPS available; approximately 50 GiB
disk free at the start. Isolated environment:
`/private/tmp/mirrorpt-biocoach-mac-20261111`, PyTorch 2.11.0; no existing environment
or service modified. BioCoach pinned source:
`5ff175d9eb615637450867c849dfc101fd41ecba`.

The original QEVD-fit-coach fusion archive is the previously downloaded 55,074,676
byte file, SHA256 `33180d25fe4ee21d44981445270768f5f488f6c0eadf699bc24e207f52581efa`.
All nine tensors loaded strictly into the official `VisionSkeletonCrossAttention`
class. Its source Git blob was checked before execution. No weights or external
source are added to Git.

Fixed synthetic inputs: vision `[1,12,1280]`, morphometric embedding `[1,4096]`,
seed 20261111. These are interface/numerical probes, not real body features.
One warmup and one timed forward per successful route; two CPU threads.

| Route | Serialized state size | Timed warm forward | Relative output L2 error | Result |
|---|---:|---:|---:|---|
|CPU FP32 reference, retry process|55,074,185 bytes|3.34 ms|0|Reference|
|CPU dynamic INT8, QNNPACK|13,810,724 bytes|2.90 ms|0.0359%|Passes frozen component criteria|
|GPU MPS FP16, first process|27,538,825 bytes|2.26 ms|0.0499%|Passes numerical criteria|
|GPU MPS INT4, Quanto 0.2.7|Not validated|Not measured|Not measured|Failed|

INT8 replaced all four linear layers, produced finite `[1,12,1280]` output and
cosine similarity 0.99999964. Its saved state is approximately four times smaller
than FP32. This is not a fourfold reduction of the entire BioCoach runtime.
The original residual connection can dilute projection errors; this synthetic
end-output match is not a modality-sensitivity or coaching-quality test.

The first INT8 setup failed with `NoQEngine`; explicitly selecting the installed
QNNPACK backend fixed it. The first INT4 setup could not find `ninja`; adding the
isolated environment's bin directory fixed that setup issue. INT4 then failed:
`Cannot set version_counter for inference tensor`. The probe used
`torch.inference_mode`; this may be a probe-context/Quanto/PyTorch-version issue.
It does not establish that INT4 on this Mac is impossible. Both first results
and the retry are retained; no passing INT4 result is claimed.

Eight completed fusion forwards; conservative upper bound ten including failed
attempts. Zero full BioCoach generations, zero pose calls, zero training or cloud
compute. Approximately 17 MB of Python wheels downloaded, no new model weights.
Peak process RSS across the reported component processes was about 677 MB,
including reference copies/runtime; not a full-system memory estimate. Timings
are individual warm samples, not a statistically characterized latency result.

## Exact full-system blockers

1. **Required base inaccessible with current local authentication.** No local
   Hugging Face token was found. Fetching the required
   `meta-llama/Llama-2-7b-hf/config.json` returned HTTP 401 `GatedRepo`.
   This is an access result, not a claim that the user's account cannot obtain it.
2. **Full trained stack is not locally assembled.** The upstream Stream-VLM
   release totals 11,162,650,806 compressed bytes, plus a 157,849,600-byte video
   encoder. Neither was downloaded for this task. Plain LLaMA or the existing
   Qwen checkpoint cannot replace the trained custom multimodal layers.
3. **No complete compatible real-input bundle.** BioCoach uses EfficientNet video
   features, SHAPY morphometric context, HSMR/SKEL body reconstructions and
   references. Our MediaPipe landmarks are not equivalent. In the tested fusion,
   the 4096-wide input is the LLaMA embedding of morphometric text, not a raw
   4096-joint skeleton. No new body-model inference was run.
4. **A deliberate quantized loader port is needed.** The actual official custom
   decoder imports successfully under its pinned Transformers 4.57.1. Flash
   Attention is optional in that decoder. However, the published device expression
   selects CPU even when `mps` is requested if CUDA is unavailable. Its loader
   initializes custom cross-attention, resizes embeddings and loads the trained
   state after base-model construction; simply adding a quantization flag does
   not verify that those weights loaded correctly. Quantize the final trained
   state without a full-size duplicate in memory, and assert component coverage.
   The wrapper catches fusion-loading/forward errors and can retain unfused
   features, so a noncrashing launch cannot establish BioCoach is active.

No ready BioCoach-specific GGUF/MLX/INT4 port was verified from the official
release. The bio-augmented fusion link remains a placeholder; our tested weights
are the original released fusion, not that unreleased variant.

## Can 16 GiB be enough?

Possibly. The approximately 6.738B-parameter base alone would occupy an ideal
3.14 GiB at four bits, versus 12.55 GiB at FP16. Those figures omit scales,
unquantized tensors, additional cross-attention, encoder, activations, KV cache,
OS and conversion/checkpoint-loading peaks. They are arithmetic, not a measured
full-model fit. The upstream 48 GB GPU recommendation describes its stock setup;
it does not prove a quantized Mac port impossible.

The most credible next prerequisite is authorized base access plus one complete
compatible real-input bundle. Then an isolated loader port can load and quantize
the actual trained multimodal state and benchmark one clip. No neural training
is inherently required for that port. There is no reason to rent cloud compute
or replace the working pipeline on the evidence obtained here.

## Verification and preservation

Four probe-scoring checks pass: identical output accepted, sign reversal, NaN and
wrong shape rejected. The actual source hash/strict-load/output/size assertions
were exercised; the real custom decoder import was tested separately without
neural forwards. All 164 protected files, including existing coaching/test code,
prior assessment and the original Git index, retain their hashes. No incumbent
code was edited, so the unchanged full product suite was not rerun merely for
this isolated research probe. Existing trained bank, audio and videos preserved.

See `CONTRACT.json`, `FUSION_PROBE.json`, `FUSION_RETRY.json`, `DECODER_CHECK.json`,
`BASE_ACCESS.json`, `READINESS.json` and preservation manifests for raw results.

## Primary sources

- [BioCoach official loader](https://github.com/VILab-Drexel/Biocoach/blob/5ff175d9eb615637450867c849dfc101fd41ecba/src/model_helpers.py)
- [Official fusion](https://github.com/VILab-Drexel/Biocoach/blob/5ff175d9eb615637450867c849dfc101fd41ecba/src/vision_skeleton_cross_attention.py)
- [Official dynamic wrapper](https://github.com/VILab-Drexel/Biocoach/blob/5ff175d9eb615637450867c849dfc101fd41ecba/src/dynamic_skeleton_model_wrapper.py)
- [Official decoder](https://github.com/VILab-Drexel/Biocoach/blob/5ff175d9eb615637450867c849dfc101fd41ecba/src/customllama/modeling_llama.py)
- [Official requirements](https://github.com/VILab-Drexel/Biocoach/blob/5ff175d9eb615637450867c849dfc101fd41ecba/requirements.txt)
- [Upstream Stream-VLM release](https://github.com/Qualcomm-AI-research/FitCoach/releases/tag/v1.0)
- [Hugging Face Quanto integration](https://huggingface.co/docs/transformers/quantization/quanto)
- [Quanto source and MPS support](https://github.com/huggingface/optimum-quanto)

These are compatibility findings, not a source/checkpoint commercialization
licence assessment. No third-party source or weights are incorporated into the
product. Quanto is currently in maintenance mode; this probe does not select it
as a production dependency.
