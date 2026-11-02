# Step304 continuation — rejected, retain step152 development anchor

Actual training continued from step152 weights AND exact Adam state. After disconnection, durable step232 adapter/state hashes and first80example order were verified;remaining72updates completed. Final global step304,152 additional updates. No base reset, architecture change or optimizer reset.86examples:44newadmittedranges/tasks+42replaytasks(21oldwindows),31publishergroups.3newpublisherfamilies excluded from fitting before generation;prepared/teacher-assisted development data,not untouched externaltest. School is reused monitoring;Lance remains sealed.

| Outcome | Step152 | Step304 |
|---|---:|---:|
|Old development activity|23/32|11/32|
|Old development usable cue precision|2/8|1/1|
|Old development usable opportunity coverage|2/2|1/2|
|School activity|28/40|25/40|
|School usable cue precision|1/6|0/2|
|School usable opportunity coverage|1/4|0/4|
|School inappropriate hold cues,coach only|4/4|2/4|
|School clearly standing recognized with null cue|12/12|12/12|
|School pressure-abstention field check|20/20|20/20|
|New development structured JSON|7/12|11/12|
|New development activity|5/12|5/12|
|New development usable opportunity coverage|0/6|1/6|
|New development Spanish lexical consistency|3/6|2/6|

Responses repeat tasks/languages:School40=10windows×2tasks×2languages,not40independentvideos;new12=3windows×4. Cue precision counts parseable nonnullcue fields;malformedoutputs are separate failures. Usable responses require source applicability and null correction,not merely keywords. Pressure field checks do not establish measured pressure or high-quality uncertainty explanations. No necessary-correction groundtruth exists.

Remaining unsupported cues atSchool154–158s:EN`Bend at the hips and knees as you lower.` duringhelddemonstration;ES`Flexiona la pierna izquierda y lleva la cadera hacia la izquierda.` invents unilateral/leftward action. Correct new example:kLm35–47s EN`Move the hips back and down.` matches source. This narrow success does not offset regressions.

## Diagnosis from saved evidence

- Actual exposure:76new+76replayupdates;78squat,52standing,10transition,10insufficient-view,2hold targets. Onlyoneuniqueholdtarget in86examples. Nullcue targets51/86. Standing is not the majority target,so classimbalance alone cannot explain predictions shifting8/32→27/32standing.
- New intent/variant templates and16framevariable ranges changed the data domain;42replayexamples retained exactoldtemplates. New tokens815–847,old411–474. Mixed-phase full-repetition clips often begin/end standing,while targets describe the whole sequence. Explicit current-phase/action eligibility remains weak.
- Tensor-only test found old8frame inputs identical whether prepared fresh or after16frame input:IDs,mask,grid,pixelvalues all exact. This rules out that processor-state carryover on the checked input. Base/anchor hashes,exactAdam restoration,completion masks and adapter reload passed. Rank/frozenvision are not established causes.
- Before training,fixed an explicit activity-normalization bug where phase names beginningstanding_descent had been treated as staticstanding. Frozenv2 audit preservesv1;the correctedlabels—notv1—were trained.

152 recorded optimizerupdates:363.25s,2.378s/warm update. PeakMLX9.223GB;minimum observed systemfree50%. Nominal6GiBMLXmemory setting was not a hard allocation ceiling. Resumeprocess279.32s is not totalcyclewall;optimizer timing includes80saved+72resumedsteps and excludes disconnected downtime.

Final adapter reload bit-exact;frozen base and step152 anchor unchanged;dataset/rubric hashes unchanged. Step304 adapter SHA256:ce30e231b91fe6c0a0d865113bdd7305cdd312c3d6d6b44830e5b63c8cf8dde5. One rejected candidate copy retained;no permanent deletion. No additional university requests. No active training.

Do not extend epochs blindly or switch architecture based on this result. Smallest next check:paired same-source movement/standing/hold inputs under identical prompt plus separately authored observation control,to distinguish perception from cue mapping. Then at mostone corrective candidate from152 with a phase-alignment/sampling change justified by that check and explicit rarephase replay. Step152 remains a narrow activity/abstention development anchor,not a validated live coach.
