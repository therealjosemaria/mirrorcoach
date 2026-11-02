# Coaching-data and trained-model research reset

Jose rates DC030 advice as no improvement: similar to the previous version and
not good enough. This supersedes any implication that quieter delivery improved
coaching usefulness. Record: benchmarks/reviews/dc030-coaching-language-jose-review.json.

Exa discovery:40results across two workstreams (trainer instruction and trained
exercise-feedback models),37unique URLs. Primary pages fetched for NASM, WSU,
NerdFitness, IU Health, BioCoach, Fitness-AQA and MotionExpert. Source discovery
is not completed video acquisition, licence admission or model benchmarking.

## Proposed first corpus

30distinct source videos from at least10instructors:10bodyweight-squat teaching
demonstrations,10actual coach/trainee interactions,10continuous demonstrations
with relevant posture/phase/tempo instruction. Categories describe desired
coverage, not a mandatory fault catalogue. Search for replacement sources when
the category is not visible; don't fill a quota with irrelevant clips.

Target about150usable time-aligned coaching moments, preserving speaker, trainee,
exercise variation, phase, preceding visual evidence, raw transcript, corrected
transcript, concrete desired action and visible response when available. A general
instruction list is not a diagnosed fault, a narrated example is not automatically
the execution shown, and pressure/spinal claims need evidence beyond current pose.
Check negation, anatomy and phase words against audio; don't accept ASR confidence
as correctness. Keep disagreement between trainers and valid variations explicit.

20source videos development,10reserved; partition by instructor/demonstrator/source
before clipping. Cross-posts stay together.30is a curation/benchmark pilot, not a
statistical guarantee or a sufficient-from-scratch visual-model training set.
Select a task-trained baseline first, then decide whether the aligned examples
support instruction tuning or a supervised motion head. No new training run here.

Jose can contribute5–10links showing the coaching style he wants; no download,
trimming or manual timestamp marking required. We can search the rest. Public
access supports discovery, but download/training eligibility must be checked.
No credential request or account access is needed for the research shortlist.

## Verified high-value sources

- NASM Master Instructors Marty Miller/Wendy Batts, three squat webinars52/52/54min:
  https://www.nasm.org/resources/deconstructing-squats-webinar-thank-you
  Official linked videos: https://youtu.be/7HP9UjFVss0,
  https://youtu.be/zIpMmbT6650, https://youtu.be/JtHsQnjn50Y.
  Use targeted relevant passages, not an indiscriminate full-series download.
- Washington State University, Ramon Sodano/Natalie Reetz, Train Smart movement
  coaching and official transcript including squat demonstration/instruction:
  https://videovault.wsu.edu/documents/2017/06/train-smart-7-principles-of-movement-transcript.pdf/
  Transcript verified; underlying video download not yet established.
- NerdFitness, Staci Ardison/Jim, bodyweight instruction and embedded demonstrations:
  https://www.nerdfitness.com/blog/strength-training-101-how-to-squat-properly/
- IU Health Sports Performance, Bodyweight Squat, athletic trainer/strength coach
  demonstration, accessible transcript returned by discovery:
  https://www.youtube.com/watch?v=8uoaYwS6iFM
- Squat University, cue context and limits of knee/foot instruction:
  https://squatuniversity.com/2016/01/14/the-squat-fix-knee-stability-pt-2/
- ACE bodyweight squat reference, phase-specific written instruction:
  https://www.acefitness.org/resources/everyone/exercise-library/135/bodyweight-squat/

These pages are candidates/references, not30videos already secured. Educational,
weighted, rehab and competitive-squat contexts remain distinct. Some source claims
conflict; popularity or repeated wording is not an independent safety label.

## Trained-model findings

- BioCoach: https://github.com/VILab-Drexel/Biocoach
  Relevant biomechanics-conditioned video/language architecture, based on FitCoach.
  Raw README confirms a linked QEVD-fit-coach cross-attention checkpoint and linked
  body/reference assets. QEVD-bio-fit-coach weights explicitly coming soon with a
  placeholder URL. Availability of a link is not a completed/verified checkpoint
  download. Requires LLaMA2-7B/Stream-VLM base and compatible preprocessing; not an
  established RaspberryPi runtime. Audit weights/terms and benchmark as an offline
  teacher before selecting, deploying or claiming it solves our squat task.
- FitCoach: https://github.com/Qualcomm-AI-research/FitCoach
  Released base checkpoints and exercise-coaching benchmark, already researched.
  Existing QEVD rights/hardware constraints remain; not a new turnkey solution.
- Fitness-AQA: https://github.com/ParitoshParmar/Fitness-AQA
  Expert-labelled form assessment includes barbell back squats, overhead press and
  barbell row. Dataset request and non-commercial restrictions; not unrestricted
  bodyweight-squat language supervision. Source/weights/data rights are distinct.
- CoachMe/MotionExpert: https://github.com/MotionXperts/MotionExpert
  Reference-motion-conditioned instruction with checkpoint links, but documented
  boxing/skating motion contexts. Not a ready squat coach. Code Apache2 does not
  automatically settle all training assets. Do not mistake sports breadth for
  demonstrated bodyweight-squat feedback quality.

## Decision

Stop another template-only wording iteration. First build a materially better
coach-grounded corpus and benchmark the most relevant compatible trained model.
Use a small high-level style review from Jose before fine-tuning, then assess
whether the model chooses an appropriate specific action on held-out visual motion.
Both language usefulness and visual grounding must improve; ASR, tests passed,
video counts, model size and fewer utterances are not substitute success metrics.
