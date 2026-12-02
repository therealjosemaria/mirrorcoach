# Local activity full-panel test — 12 November 2026

**Completed:** one fixed VideoChat3-based candidate passed the full original panel, the exposed FITTR development panel, and a different recording held out from this cycle until the candidate was locked. No training or cloud inference; incumbent coaching pipeline unchanged.

## Accepted bounded result

| Recording | Decisions | Event result | Warm mean per decision | First request |
|---|---:|---|---:|---:|
| healthfx | 21/21 | active → inactive at 46s; inactive → active at 56s; no extra flips | 0.833s | 10.465s |
| fittr | 44/44 | inactive → active at 28s; active → inactive at 42s; inactive → active at 45s; no extra flips | 0.876s | 8.947s |
| puregym | 17/17 | inactive → active at 2s; no extra flips | 0.805s | 10.301s |

82/82 admitted decisions: 71 settled decisions plus 11 transition decisions allowing either adjacent state. All six required event edges satisfy their frozen windows. This is a complete panel pass, not an estimate of population accuracy. Original Healthfx 45–47s stop is explicitly tested and detected at 46s; restart at 56s. FITTR starts 28s, pauses 42s, restarts 45s. Fresh PureGym starts 2s and stays active through brief top positions and the close-up.

## Exact system tested

- **MCG-NJU/VideoChat3-4B**, revision `9f6107bdfee9686dfe493444022f5cf79a1a6acf`, unquantized FP16 on Apple M1 Pro, 16 GiB. Frozen pretrained weights; no adapters or training.
- Local **Apple Vision VNDetectHumanRectanglesRequest**, revision2, CPU, largest-person framing,3% padded square union of observed endpoints; full-frame fallback keeps every case. No pose landmarks are requested.
- VideoChat3 sees each position image in a separate conversation. The first request batches available past positions; later requests process only fresh frames. Raw answers remain in the ledgers.
- A small explicit causal policy establishes its initial state only from observations, confirms upright rest after 2 seconds, and confirms renewed lower-position evidence after 1 second. Brief upright tops and low holds retain ongoing exercise context. Unknown/other outputs are not silently accepted as correct.
- Inputs are source-native frames strictly before each decision. Four potential one-second-spaced observations provide initial history. Existing pre-admitted source intervals exclude animation; no activity criteria or deadlines are relaxed.
- The candidate settings and implementation hashes were locked in `CANDIDATE-vc3-independent.json` before PureGym review. Prompt/precision/history rules did not change for the fresh test. Only source-native FPS and the visible-source interval differ.

## Both models and retained failures

**microsoft/xclip-base-patch16-zero-shot** (revision `6746d6a5202bf24300cd9bf36f457f174483d41b`, FP32) was tested locally. Uniform standing-synonym pooling passed 21/21 Healthfx; it then failed FITTR 28/44. Person framing kept Healthfx 21/21 and improved FITTR 32/44, still failing. Rewording setup improved FITTR 34/44 but regressed Healthfx 11/21. No single tested X-CLIP configuration passed both; it is not selected.

Raw VideoChat3 clip decisions also failed: baseline 19/21, shorter-window 16/21, dense-video 19/21, 16 timestamped images in one conversation 17/21, activity-context prompt 19/21. A single-position tracker missed opening activity 18/21 because it lacked observed warm-up. Joint multi-image position answers repaired Healthfx 21/21 but FITTR 39/44 exposed intro contamination and cross-image position confusion. All failures and original labels are preserved. The successful repair uses independent per-image observations plus causal history; it does not establish that raw neural clip classification is now perfect.

## Fresh verification and limits

PureGym (`l83R5PblSMA`, SHA256 `7633b74e992de6f1e02efd990238f97d2012bb073e3886d30eaf6984ea308fcd`) was reserved before primary testing. After both retained panels passed, its full 16.48-second source was visually reviewed and 17 cases frozen before inference. Six full-frame fallbacks remain included. No fixes followed its17/17 pass. It verifies a different recording in this cycle, not an entirely unseen person across the project: this source appeared in older pose work. FITTR is exposed development evidence after repair and is not called held-out validation.

PureGym has no sustained rest/restart, water break, walking exit or absent person; those are not newly validated. Known squat context and the largest visible person are supplied assumptions. This is an activity-context prototype, not autonomous exercise identification, natural speech timing, or technique accuracy. No live app route is enabled. Exact posture and form are still assessed by the incumbent MediaPipe Pose Full/measurement/reference/coaching pipeline.

Speed includes processor preparation, host/device transfer and inference on cached frames/crops. It excludes runtime decode, person detection, network transport, concurrent pose/TTS and live delivery. Warm means 0.805–0.876seconds; observed warm maximum 1.776seconds. First requests 8.947–10.465seconds; model load 30.653seconds for the selected worker. No steady 1 Hz end-to-end claim follows.

## Verification and cost

- 20 helper tests passed, including actual processor batching and CPU/Metal equivalence to the author attention. The independent model runs exercise the complete new history path.
- All 2257 pre-existing protected files, incumbent code, earlier reports and Git index are unchanged. Saved job/panel/source/input/crop hashes verified; all scores independently recomputed; no future frames; same candidate code hashes across all three selected jobs.
- Entire repair series: 510 local activity forward/generation calls and 311 local person-detector calls including 3 preflight. Selected final candidate: 82 requests / 86 independent image observations. No unlogged neural training, new pose inference, cloud inference, new internet video downloads, video/audio renders, Git staging or commits.
- All raw media, image caches and model weights remain private/out of Git. Working files are confined to this isolated research directory and its private cache directory. Worker stopped after completion.

## Method review

What improved: keep the neural task small and observable; separate current body position from exercise continuity; preserve observed warm-up; apply source admission to every input; test a different video early; keep raw failures separate from filtered decisions. More frames in one prompt did not fix cross-image confusion. Independent image requests plus bounded history gave both better transfer and faster warm inference.

Next bounded product step is a separately scoped cached replay connecting these activity decisions to the existing coaching queue, checking that pause cancels pending guidance and resumed activity permits new evidence-backed cues. No new experiment or integration was started here.

Full case answers: [DECISIONS.md](DECISIONS.md). Machine audit: [FINAL_AUDIT.json](FINAL_AUDIT.json). All attempted settings, raw responses and scores are retained below this directory.
