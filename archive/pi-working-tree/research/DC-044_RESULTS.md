# DC-044 results and strategic next-cycle proposal

## Actual result

Implemented a runnable, transcript-linked positive descent/bottom reference artifact. This is a representation/eligibility improvement, **not demonstrated better real coaching**.

- Bank:25cycles from4recordings:14previously accepted,11provisional. Query replay:32development cycles from5recordings;25queries overlap bank recordings but source/hash/derivative groups are excluded per query. This is not held-out accuracy.
- All32queries now expose separate knee/hip descent amplitude,bottom flexion,own-range coordination progress and torso context.
-15queries permit observed stance-signature conditioning;17lack sufficient foot evidence and remain explicitly unconditioned descriptions.
- Reused Jose's existing selected Marine reference by exact recording hash;no new mode/reference decision is needed. Its4positive exemplars retain a range envelope,not one nearest-rep threshold.
- Actual movement candidates/cues:0/0. First-blocking reasons:17unsupported stance context;11unconfirmed stance/view/body compatibility;4selected target excluded by source grouping. Numerical observation/action validation is additionally absent where preceding gates fail.
- Baseline DC039already provided phase RMS and joint excursions. New work separates amplitude from own-range progress and conditions reference selection on native-unit stance features;it is not the first phase-aware comparison.
-139portable tests passed;the final source-criterion revision reran30focused tests and reproduced all32actual rows exactly.15past-prefix checks and saved-model replay pass. Synthetic tests exercise both increase/reduce selected-range cues,two-cycle persistence,cooldown and uncertainty abstention;they are not human correction evidence.
- Median nearest descriptive residuals:knee descent10.928degrees,hip descent13.339degrees,bottom four-joint flexion18.811degrees,coordination progress0.05296dimensionless,torso/thigh descent16.183degrees. These different metrics are NOT accuracy gains or clinical tolerances.
- Frozen bank SHA e25baf4738706d14cd04d7cafdb709284cb2e25ffc111bcb0a1f029e004d1897.
- New model SHA41bfeeb7e63ebf0d9eb57c3c26bb631a51a58f61b4a7f47537e0481d633530cd.
- No new inference/optimizer/download/install/cost/upload/live/default/push/deletion. No w12outcome tuning.

Code:mirrorcoach/teaching_descent.py,scripts/teaching_descent_replay.py,tests/test_teaching_descent.py.
Artifact:runs/DC-044/final-descent-pilot/descent-reference-model.json.
Results:runs/DC-044/final-descent-pilot/{summary,development-results}.json.
Final source-criterion reproduction:runs/DC-044/source-criterion-verification/verification.json.
Initial packet-adapter result is preserved;it incorrectly treated an absent new goal field as missing user intent. The adapter now reads benchmarks/reviews/primary-squat-reference.json.

Run from isolated Pi workspace:
```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /home/jmos0905/meta_pt/.venv/bin/python -m scripts.teaching_descent_replay --root . --model runs/DC-044/final-descent-pilot/descent-reference-model.json --verify-results runs/DC-044/final-descent-pilot/development-results.json --output-dir runs/DC-044/new-verification
```

## User correction:source-derived criteria are the development judge

The trainers' explicit,applicable instructions and positive demonstrations supply the development rubric. No separate human judge is required to continue development or benchmark. The final policy uses applicable B02/B05source criteria,not a human-reviewed-action flag. Human review is optional later external validation.

Preserve instruction→context/phase→visible evidence→cue provenance,source-family weighting and ASR uncertainty. Seven teaching videos represent3source groups;5Nunzi clips are1style group. Repetition does not establish credentials,anatomical correctness or injury risk. Automated source alignment and perception consistency are not independently validated coaching accuracy. Observability checks still apply;do not infer knee3Ddirection,foot pressure,spinal shape or injury probabilities from unsupported inputs.

## Critical retrospective

**What improved for the user:**the software can now organize lowering/bottom differences around the themes instructors actually emphasize,retain several positive modes,and avoid forcing unrelated stance/tempo/ascent rules. It still has **0validated real corrective cues** in DC040–044. DC026produced2narrated reviews,but those proposals were not validated for corrective usefulness;DC030was explicitly rated no improvement. More tests and abstention are engineering reliability,not evidence of a better trainer.

**What we did wrong:**we repeatedly optimized measurable descriptors,guards and safe silence instead of testing whether a capable temporal model could turn positive video+instruction into supported useful guidance. We switched to standing-return because it was tractable,then returned to more similarity metrics. Measurement limits matter,but became the product milestone.

**Bottlenecks:**
1. Architecture/grounding:landmark exemplars describe resemblance;they do not acquire rich exercise-language/action understanding. A frozen2Bvisual observer with sparse frames and template compilation was insufficient evidence of trainer behavior.
2. Corpus diversity:25motion cycles/4recordings are tiny and correlated;only14are previously accepted and11provisional. Teaching corpus is7videos/3sourcegroups,and Nunzi motion remains rights-quarantined. We do not have hundreds of independent recommended examples.
3. Observability:17/32current cycles cannot support the foot-conditioning path;view/body-proportion transfer and3D/pressure claims are unresolved.
4. Evaluation:many development replays but no completed source-rubric head-to-head of grounded useful primary cues on fresh positive footage. Neither test count nor absence of speech establishes success.
5. Rights/hardware:task-specialized pretrained routes are not drop-in. Prior DC031audit found FitCoach's documented CUDA route recommends>=48GBVRAM and32GBRAM plusLLaMA2/StreamVLM/video features;BioCoach adds body-reconstruction assets and unresolved specific-weight/licence availability. These are not established Pi/Mac candidates. Reusing archived Qwen3-VL2B is a useful cheap control,not a substantially stronger model comparison.

**Stop:**automatic narrow feature/guard cycles,repeated distance reports as coaching milestones,source-quota collection,holding progress for a separate reviewer,and assuming a larger model is correct. Keep the tests/caches/abstention baseline and source-derived rubric.

## ONE next cycle — end-to-end source-grounded model comparison (proposal,not executed)

Question:can ONE stronger native-video candidate produce more source-grounded,observable,applicable primary coaching than the frozen current baseline,without unsupported correction claims?

Candidate:**Google Gemini Developer API paid tier,gemini-3.1-pro-preview**,not the old2Bobserver. Official [model card](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-pro-preview) lists video/audio/text/image input. It is a general multimodal candidate,not an exercise-certified model. Preview alias may change:record returned modelVersion,prompt/hash,date and abort if version changes during this bounded run. No silent substitute/model sweep.

Current official [standard pricing](https://ai.google.dev/gemini-api/docs/pricing):$2/million input tokens and$12/million output/thinking tokens when each prompt is<=200ktokens. Proposed **$5total API-cost ceiling**,12case requests plus at most2transport-failure attempts. Cap each at50kinput and8192output/thinking tokens;at published rates14worst-case attempts total<=approximately$2.78before tax,leaving margin. Reserve worst-case cost before each attempt,including uncertain failures;stop at the ceiling. No tools/search/caching/batch/fine-tuning/storage extras. Preflight token counts/config before paid generation;do not send over-limit requests or automatically increase budget.

Provider data approval is required before any request. Paid-tier pricing states data are not used to improve products,but [abuse monitoring](https://ai.google.dev/gemini-api/docs/usage-policies) retains prompts/context/output55days. This is NOT zero retention. Use no optional logging/dataset-sharing and prefer inline short media where supported;deleting a file does not erase monitoring retention. Secure provider authentication is not yet checked;no key in chat,no terms/account changes without approval.

**Data/protocol:**
- Freeze baseline DC044,one candidate prompt,source-derived rubric and case manifest before candidate outcomes.
- Positive reference packet:existing public-domain-notice Marine reference and short BOSTbodyweight instruction/demonstration windows,with faithful paraphrases and exact source IDs/times. Use the local7video audit as semantic criteria,not uploaded Nunzi media or unverified creator training data.
-6existing licensed development/control windows for feasibility,clearly development-only;6nonoverlapping short windows from official CC BY4.0MMFitw18,selected deterministically from activity metadata BEFORE decoding/outcomes. w18person7is fresh against recorded MMFit development groups;do not claim Marine identity disjointness or6independent people. No w12reuse/tuning.
- New media acquisition ceiling50MBbounded source ranges;no full1.3GBrecording. If intervals/decoding cannot fit,stop rather than outcome-based substitution. Existing Mac pose environment can process new windows;Pi orchestrates/storage. No new dependencies or cloudGPU assumed.
- Query video and positive-demo+instruction packet go to Google only after explicit transfer/cost approval;do not send project secrets,raw unrelated conversations or Nunzi files.
-Native video should preserve temporal evidence;predeclare sampling/clip timings before the run. The [video guide](https://ai.google.dev/gemini-api/docs/video-understanding) supports configurable sampling and warns default1FPScan lose fast motion. Verify the exact selected model/endpoint supports the frozen configuration before execution.
- One highest-supported applicable primary tip or abstention,with source instruction IDs,phase/time evidence and uncertainty. General teaching,reinforcement and claims of necessary correction are distinct output types. No universal knee/foot ordering,depth threshold or injury score.

**Automated source-derived rubric,not a new human-review gate:**
- Applicability:explicit exercise/loading/stance/range/phase conditions match the cited instruction. Weight each instructor/source family once;retain contradictions/ASR uncertainty.
- Grounding:timestamps/source identity valid;claimed observable movement/visibility agrees with fixed independent pose/2Dchecks and reference-demo context. Disagreement/occlusion remains unresolved;do not let the candidate judge its own unsupported perception as correct.
- Instruction consistency:cue meaning follows the cited positive instruction and selected task;no fabricated pressure/spine/anatomical claims.
- Priority/coverage:primary transcript-supported themes before incidental style when evidence is sufficient;no word-frequency score. Compare supported source-aligned teaching opportunities covered,unsupported claims and abstentions—not just number of utterances.
- Report raw counts per6development and6fresh windows,clustered by source/person. Do not manufacture correction opportunities from an exercise label. If fresh footage supplies no observable necessary-correction opportunity,real corrective ability remains untested.

**Decisive outcome:**adopt candidate only as an offline proposal generator if it materially increases supported,source-applicable primary guidance over the frozen baseline without unsupported necessity/anatomical claims. Predeclare a pilot decision threshold before execution (for example >=4/6fresh windows with a grounded applicable primary teaching response,zero unsupported mandatory corrections,and no more than1unresolved perceptual claim);this measures source-rubric alignment,not clinical accuracy. If available cases cannot measure that question,or the candidate cannot ground its tips,reject/inconclusive and name the specific data/representation gap—do not start another threshold sweep. Human feedback remains optional external validation. No deployment or injury-reduction claim.

Bound:one candidate,one frozen prompt,12cases,max14paid attempts,$5cap,<=50MBnew media,<=4active hours after access/approvals. Requested approvals are the named provider/media transfer+retention/cost and bounded fresh-source acquisition,not permission to resume ordinary local model work. No proposed benchmark calls,downloads,installs or account connections have executed.
