# Local native-video LoRA smoke test — 2 November 2026

**Succeeded: real neural adapter weight updates, not reference fitting or an inference demonstration.** This is a two-example mechanics test, not a trained coaching-quality result.

- Hardware: Mac Apple silicon,16GiB unified memory. Pi supplied existing archived assets/data over SSH;training ran on Mac GPU. Memory was not pooled.
- Existing runtime:MLX-VLM0.7.11,MLX0.32.4. No dependency change,third-party download,paid compute or upload.
- Restored14existing archived model files,1,798,016,912bytes;all matched immutable migration SHA256s. Source archive unchanged.
- Qwen3-VL2B4bit base,frozen vision and frozen original weights. Rank8adapters on q_proj/v_proj in last4language layers;229,376trainable parameters.
- Two existing CC BY4.0MMFit clips,w02/w19,converted to4frames over2s each. Native Qwenvideo processor/model fields pixel_values_videos and video_grid_thw were used;no multi-image fallback. Grid[2,4,8],70/71total tokens,13/14supervised tokens. This very small visual-token budget is not representative of full-detail coaching inputs.
- Targets are faithful assistant observable movement descriptions,not trainer quotes,fault labels or injury/correction targets. No rights-unverified Nunzi material.
-20microsteps with Adam1e-4,microbatch1,no accumulation. Every step had finite loss,nonzero adapter-gradient norm and changed adapter weights.
- Untuned training-example losses3.149886/2.231809;after20updates0.281200/0.305557. Reduction demonstrates fitting these two repeated examples,not generalization.
- Last18steps:median1.0367s,mean1.1144s,microstep range0.3324–2.4293s. First step4.1133s. Complete successful process44.545s including loading,hashing,baseline evaluation,training,save/reload verification;restoration/setup time is additional.
- Peak MLX allocation2,123,544,425bytes;process peak RSS2,234,728,448bytes.6GiB allocator limit,256MiB cache limit. System free-memory indication before steps never below39%;post-process53%.Post-run swap3,436.44MiB used of5,120MiB;pre-run swap was not recorded,so no claim about training-attributable swap growth.
- Original base arrays matched exact byte-view hashes before/after training and after reload;all14base files still matched original SHA256.
- Adapter saved/reloaded with exact parameter equality;reloaded losses exactly equal0.2812002897262573/0.30555662512779236. Adam state also saved. Optimizer-state resume has not been exercised.
- Two harness preparation failures were preserved:installed memory-limit API has no relaxed keyword;NumPy needed an exact uint16view to hash bfloat16base values. Neither performed optimizer updates or altered dependencies.

## Checkpoint

adapter-run-03/adapters.safetensors —919,462bytes
adapter-run-03/adapter_config.json
adapter-run-03/optimizer_state.safetensors —1,839,146bytes
adapter-run-03/checkpoint.json
adapter-run-03/status.json

The pretrained base remains separate and unchanged;this adapter plus its base is the genuinely fine-tuned smoke-test model. It is not merged into production or claimed useful for squat correction. Existing DC044reference memory remains separate.

## Honest100video extrapolation

Training workload is examples×epochs,not video count. At THIS exact4frame/70token/last4layer profile:
-100videos×3aligned examples/video×3epochs=900microsteps.
-900×1.1144s≈1,003s≈16.7minutes of measured-profile compute,plus preprocessing,evaluation,checkpoint/I/O and runtime overhead.
-100videos×1example×3epochs≈5.6minutes;×5examples×3epochs≈27.9minutes at the same tiny profile.

These are conditional arithmetic,not a full100video training estimate. Longer clips,more frames/higher resolution,longer transcript context,more adapter layers or different batch accumulation need a representative measured benchmark. No full100training was launched. Pi can prepare/store resumable batches while Mac updates weights;Pi lacks the MLXtraining runtime and does not add GPUmemory.

Next useful work is rights/context-admitted video+trainer-instruction examples and source-family-disjoint evaluation using the source-derived rubric. A separate human judge is not a prerequisite. This test resolves local native-video forward/backward/update/save/reload feasibility only.
