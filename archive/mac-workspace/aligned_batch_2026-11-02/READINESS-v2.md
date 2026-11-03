# Aligned dataset v2 — 2 November2026, no training

Batch02 finished after checking the interrupted operation had not executed.
Five additional licensed source files,metadata/attribution and full-duration context
were reused read-only. Twelve bounded four-second windows were inspected at2fps;
full source videos remain onPi,no new fullvideo copies or acquisition writes.

Merged dataset:25unique windows from9recordings/9publisher groups. Groups are
provenance,not verified independent people/ownership. Counts are25windows,not25
independent videos or75independent examples from the3task targets perwindow.

| Coverage | v1 | v2 |
|---|---:|---:|
|Allalignedwindows|13|25|
|Strictordinarybodyweightwindows|5|11|
|Strictordinarypublisherfamilies|1|4|
|Additionalwider-stancebodyweightmotionwindows|0|1|
|Standing-instructionwindows|5|5|
|Transitions|2|3|
|Visibility-losswindows|0|1|

Overall16squat-motionwindows,5standing,3transition,1visibility-loss.
Ordinaryfamilies:Emily,NickKorderas,IlCoachtiSegue,GetFitDone.
Fitnessyard's widerstance stays explicitlyconditioned;PaulSandburg's cardio-air
context stays separate fromordinarytempo,alongsidepreviouspaused/warmup/finisher
contexts. General hip/knee-bending morphology can be shared without imposing a
specifictempo,depth,footangle,armpose or medical safetyverdict.

Seven new visual-only windows use the existingEmily hip/knee-bending criterion
as explicit cross-source generalteaching,not fictitious narration. Four short
sources yielded no reliablecoaching speech:Nick's thanksphrase,IlCoachpunctuation,
Fitnessyard's highnonspeech'you'fragment andGetFitDoneemptyASRarenot coachcriteria.
The existingASR isEnglish-only;these findings do notprove silence or accurately
transcribe anypossibleforeignspeech. Originalaudio/rawASR retained.

Paul's actualnarration explicitly selects a cardio-calisthenic goal. OneQwenrequest
returned3span-validrecords in4.907s,953tokens(511input/442output),cached. Onlybrief
licensedtext went to university,no media,reservedcontent orcredentials. Source
footpressure/torque/coreactivation statements remain instructionintent,not
measurements from2Dframes. Hip-lowering is supported during34–38s;pace/depthare
not universal prescriptions. RawQwenoutput and curation records preserved.

A real source disagreement is retained:Paul asks for feet forward,Emily allows
forward/slightlyout withcomfort. No majorityvote or single mandatorytoeangle was
fabricated. See batch02/conflicts-and-exclusions.json. Fitnessyard8–12sfades:
thatwindow gives no cue and marks lost visibility,not a complete squatjudgment.
Shortclips containbriefuprightphases betweenreps;these were not falsely labelled
as four-secondrest conversations. No exactrep counts or necessaryfaults asserted.

Twelveinstructioncriteria nowretained acrosssources. Same-video spokencriteria for
strictordinarymode still come fromonlyEmily:visualdiversity hasgrown,but independent
ordinaryinstructiondiversity remains a concrete data shortfall. The generalshared
criterion transfer is assistant-curated and needs evaluation,not claimed validated
coachaccuracy. Batch02 adds no longstandinginstructionwindows;earlier5standing
windows across3groups remain the rest/context evidence.

SchoolofCalisthenicsvalidation andLanceGoykefinaltest remainunchanged anduntouched:
noASR/teacher/alignment/derivatives for either family. Theirsmallreservedcoverage
is not a comprehensivefinaltest;futurefreshfamilies shouldextendit. No oldMarine
orBOSTusedresultsareadvertisedasuntouchedevaluation. No retraining on aonefamily
subset or anyother subset occurred. All31/51/cleanbase60checkpoints preserved.

Allfive remainingnonreserved qualifiedv1sources are prepared;517502remainslinked
totheexistingMarine motion andexcludedasindependent data. Acquisition worker owns
sourcecount corrections and newer manifests. This step made no acquisition,
collectionmanifestwrite,deletion,newinstall,paidcompute or optimizerupdate.

Artifacts:aligned-examples-v2.jsonl,readiness-summary-v2.json,
instruction-criteria-v2.json,cycle-ledger-v2.json andbatch02source/ASR/evidence.
Validation checks sourcebounds,hashes,criterionreferences,partitionisolation and
no-cuefornonmotion. These are data checks,not productperformance.

Next:source-diverse narrated ordinarysquat criteria and standing/rest coverage,
then one fixed training/evaluation recipe. Cycleledger keeps currentfalse-motion/
unsolicitedcuebaselines andpromotiondecision separate fromdatasetcounts.
