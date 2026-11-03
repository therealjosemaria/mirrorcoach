# Focused failure localization — no new model calls or training

The terminal failure occurs even on the six fitted inputs and within the TRAINED
JSON interface. Both arms produce valid4fieldJSON6/6,correctactivity3/6,correctcue
3/6,correction=null6/6,and exactunknown5/6. Neither of the TWO null TRAINING rows
is learned after8exposures each. Both predict chest-up on all6fit inputs.

## Target frequency: theme plurality,not majority of all rows

- Exact“Keep your chest up.”:2/6,tied withnull2/6.
- “Keep your chest lifted.”:1/6;held-torso-steady:1/6.
- Chest theme altogether3/6=50% of ALL rows,not strictly more than half. It is
  3/4=75% of NONNULL cue rows. Each row has exactly8updates,so no sampler exposure
  imbalance among these six rows. A cue-family majority alone cannot explain why
  the null and hold conditions were ignored;it is a plausible shortcut,not cause.

Wodstar,Marine and requested Washington setup acquire chest wording. Emilyheld
target remains wrong:expectedhold+steady torso,predictedsquat+chestup. Emilyordinary
standing predicts hold+chestup;no-person animation predicts standing+chestup.
The null rows already had cue=null at baseline,but wrong activities;training made
both cue fields worse rather than merely failing to learn a new null response.
The incomplete-human visibility case exists ONLY in local development,not fitting;
the fit negative is animation. Do not describe training as teaching occluded-person
posture abstention. No further new labels or observations were manufactured.

## What token accounting shows—and cannot show

Offline local tokenizer only,no weight loading/inference. Across one6rowpass,
163plainJSONtokens+12assistant-ending/newline tokens=175supervised tokens. Token
allocation under the documented value-overlap convention(including quotation
delimiters):activity22,cue29,correction6,unknown48,keys/punctuation58,boundary12.
Activity+cue51/175=29.1%;other structure/unknown/correction124/175=70.9%.

Null cue fields contribute only2of29cue-value tokens per pass,despite representing
2/6rows. Chest3×6=18of29;Emilyheld9of29. Each null value is a single token versus
6for the short chest phrase and9for held instruction. Uniform-token completionCE
therefore provides unequal numbers of supervised positions per decision.

This is **not** measured loss or gradient attribution. Easy boilerplate may have
negligible remainingCE. We did not save per-fieldCE,and no new forward passes were
run here. We cannot claim structure dominated actualloss or caused regression.
Observed output errors concentrate in activity/cue,while formatting and the repeated
correction field survive;that is output-level evidence only.

## Important qualification of the neutral observation probe

The moving→held answers came from a DIFFERENT,untrained prompt/response interface:
it requested one free-English sentence about person presence,shoulder/pelvis
availability and moving/held/standing states. Training required the4fieldJSON
activity/cue/correction/unknown. Packet phase labels were **not** a separately
supervised output field. No torso-visibility or neutral-observation task was fitted.
No step152 baseline was run with this separate probe,so there is no before/after
measure for it.

Under the trained JSON interface,both arms correctly identify all4moving
development sections as squat. Under the free-sentence probe,they call all4held.
That establishes prompt/interface sensitivity;it does NOT establish universal
temporal inability or training-induced degradation of that observation task.
Actual sampled frames show motion,so the free-probe answers remain wrong,but
should be treated as out-of-training diagnostics,not a calibrated temporal test.

## One minimal next experiment—not launched

Use the same full-body control inputs,step152 start,order,exposure and evaluation;
change ONLY the completion objective to normalize the ACTIVITY and CUE value
losses separately per example(e.g.equal mean-per-field contributions). This makes
a one-token null decision receive the same cue-field weight as a six-token phrase,
without inventing defects or changing labels/crops. Leave the existingJSONAPI and
targets intact;record any deliberate exclusion of boilerplate gradients.

Hypothesis—not established cause:uniform-token training permits repeated wording
learning without reliable conditional decisions. A new numeric pre-run report
must specify the exact field masks/weights before execution. First success is
learning the SAME2/2fit null decisions and held-specific target,while preserving
the SAME6old correct cases;then evaluate the frozenlocalholdouts once. Failure
would reject that loss explanation rather than justify automaticextraepochs.
This is an objective ablation,not proof of posture diagnosis or a bigger model.
