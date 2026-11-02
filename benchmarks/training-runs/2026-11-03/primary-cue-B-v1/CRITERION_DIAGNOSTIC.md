# What B actually supervised and why its low overall loss was misleading

No weight updates. Same five training inputs and targets compared across untouched
base,step152 andB206;30teacher-forced target/alternative audits plus30runtime-loss
crosschecks,and five new base generations. Existing152/Bgreedy outputs reused.
86.38seconds,peak3.382GBMLX. All processes finished.

| Macro mean token CE (lower is better) | Base |152|B206|
|---|---:|---:|---:|
| Actual source-backed cue content |3.084|4.164|2.801|
| Old generic lowering alternative |1.846|.238|.275|
| Whole supervised completion |2.117|1.191|.811|
| Fixed unknown boilerplate |2.808|.027|.013|

All five actual targets have exactlyzero prompt mask andone on every completion
token,decode to the intended JSON,and their shifted per-token CE agrees with the
installed SFT runtime loss. Criterion content contains5–17tokens;none is maskedout.
No silent missing-cue supervision or zero learning was found. All5criterion losses
improve152→B,yet remain above the competing old generic cue. Each new criterion
was exposed exactlytwice(10updates);replay received44updates. These observations
support testing acquisition/exposure allocation,not asserting rank,vision orAdam
is broken. Low boilerplate loss does not establish faithful criterion generation.

Teacher-forced scores condition on gold earlier fields and preceding target words.
They are not probabilities of successful free generation,not comparable full-
sequence likelihoods across unequal cue lengths,and not independent evaluation.
Both macro and pooled token statistics are retained. The untouched base also
fails all five requested teaching criteria,with wrongschema/necessarycorrection
claims/genericinstruction orvisualdescription. Do not treat a clean-base reset as
a demonstrated solution. Step152's learned output-format behavior remains useful.

Proposed sanity test keeps the five sources/targets/frames and152weights/Adam,
LR2e-5,rank8scale2 andloss unchanged. Alternateone new-target update withone replay;
rotateall22replay rows. Check target exposure1,2,4,8,16(max160updates). This ceiling
is a bounded acquisition diagnostic,not an optimalepoch claim. Stop on attainment
or preservation failure;do not automatically train all160. Report exact settings
before any weights. Training-fit acquisition is not live coaching validation.

See acquisition-sanity-proposal-v1.json for allnumbers/stops andcriterion-diagnostic/
for rawper-tokenlosses,masks,base outputs,status andsummary. No newrun hasstarted.

Exact source-criterion acquisition is deliberately a training-fit diagnostic. More
than one general cue may be reasonable on an active demonstration;0/5newcriteria
is not a claim that every generic lowering instruction is inherently incorrect.
The setup/held-context violations and invented instructions are separate errors.

V2additions arrived after this diagnostic:14units/8publisherfamilylabels,112frame
hashes and exacttrainingroles verified read-only. No visuals/modeltargets admitted
yet. Combinedv1/v2has19units/11publisherfamilylabels,not verifiedperson-disjoint.
The5unitexposuresanityproposal is not silently replaced by a19unittrainingrun.
