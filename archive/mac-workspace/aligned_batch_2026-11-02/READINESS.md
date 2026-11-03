# First aligned batch — preparation only, 2 November 2026

Read-only acquisition snapshot:collection-manifest-v7.json. The acquisition worker
owns newer inventories and all collectionmanifest updates. This batch did not
modify any collectionmanifest or train a model.

Seven qualified candidates were partitioned before teacher generation:five source
recordings prepared;SchoolofCalisthenics reserved for development-validation and
LanceGoyke reserved as a future final-test sourcefamily. Neither reserved source
received ASR,teacher extraction,alignment or derivatives in this batch. Channel
families are provenance groups,not proof of independent people;USMC2017sources
are linked conservatively. The9sfinaltestdemo alone cannot cover all future
standing/transition/variation tests. Reserve additional freshfamilies as collection
grows rather than reusing repeated-development evidence as a finaltest.

## Concrete data readiness

13distinct4svisualwindows across4development sourcegroups;each has recognition,
conditionalteaching and pressure-abstention targets. These are not39independent
videos. Five standing-instruction windows,2transitions,6squat-motion windows.
Four source-supported conditionalteaching cues;other9windows give no unsolicited
cue. Allcorrection fields remainnull:no necessary fault was established.

| Source | Prepared windows | Context |
|---|---:|---|
|GetStrongwithEmily,AjS8ibRzTiU|5|ordinarybodyweight:2standing,1transition,2descent|
|OMNIFUNCTION,mqYI2gZwHdg|4|finisher:2standing,1transition,1squat|
|DavidKimmerle,zawXRtyOTuA|2|paused-bodyweight motion; noexactpause/countlabel|
|USMC,551837|2|stationary-squat warmup:standing andmotion|

Strictordinary-mode subset is5windows fromonefamily,including only2activecue
windows. This is a usable bounded development batch,not enough evidence for a
source-diverse reliablecoach. Othercontexts may support context-conditioned
activity/abstention/selecteddrill learning;they must not silently become ordinary
squat tempo/depth goals.

Source-supported examples:
- Emily30–34s:visiblehip/kneeflexion duringlowering;sourceinstruction25.14–36.66s,
  withside-view reinforcement61.7–66.3s. Faithfulparaphrase:'Bend at the hips and
  knees as you lower.' Generalteaching,not an observed fault.
- Emily0–4s and14–18s:standing speech evenwhen narration describes squat intent.
  No active squat/no unsolicitedloweringcue. Emily58–62s:rising then repositioning
  is a transition,not an uninterrupted squat-cycle label.
- OMNI24–28s:visiblelowering/rising matches sitting-back instruction22.28–32.42s,
  conditional on selectedfinishercontext. Fastpace/optionalhop32.46–48.38s stays
  separate;not a universalcue or safetyclaim.

All13windows inspected as8correctly input-bounded frames at2fps,with source SHA256,
view-evidence hashes,source-time windows and uncertainty. Exactphaseboundaries,
footpressure,3Dkneerotation,spinalcurvature and clinicalcorrectness not established.
No finalmedia was duplicated:full videos remain at acquisition paths onPi;only
small audio/contact-sheet derivatives were used onMac. Earlierdense contact
sheets had an output-duration/tile-windowing issue;they are preserved but expressly
superseded for timestamp labels by input-bounded review-* evidence.

## Provenance, duplication and extraction quality

OfficialDVIDSpublicdomain notices/limitations and exactYouTubeCCAttribution metadata
are retained bypath/hash with attribution. CurrentofficialYouTubehelp identifies
CCBYreuse withcredit: https://support.google.com/youtube/answer/2797468 . Preserve
retrievedmetadata/versionuncertainty;do not pretend everyhistoricalupload originally
used thecurrentlicenseversion. Unknown-rights23lessons were notprocessed.
No School/Lancecontent was sent to university.

517502was excluded as a newindependentdemonstration:its14smotion sequence closely
matchesexistingMarine548443 at17soffset(meanabsolute64x36grayscale difference
0.690/255 over56frames). This is strong near-duplicate recording evidence,not a
personidentificationclaim. Fullsource/rawASR remain for provenance;acquisition
worker should review its distinct-recording count. Collectionmanifest unchanged.

Five local ASR jobs:65segments,15.676s ASRcompute. Rawwordtimestamps and uncertainty
preserved. No subjective-listening claim. Tail'You' inDavid and'Thankyouforattention'
in517502not admitted;Emily67–131serrorcontrasts andlaterrange/support/chairsit
modifications are excluded from ordinarypositive targets.

UniversityQwen:fixed4requests,3successfulresponses/7exact-span-validrecords,one
ValueError validationfailure forEmily. Three recordedresponses used2358tokens;
thefailedresponse usage/rawbody was notcaptured by theoldadapter,so totaltokenuse
isunknown andnotclaimed. Emilycriteria were explicitly assistant-curated directly
fromASR/sourceframes,not fakeQwensuccess. RawQwendrafts preserved. Semantics required
curation:David'maximumrange' overstrengthened theinstruction;optionalhop became
imperative;warmupcontext became'standard'. Ninefaithful instructioncriteria with
correction/provenance notes saved. Exactsource-spanvalidation is not a semanticjudge.

Adapter now preserves rejected responses,validationreason,model/usage and packet
provenance withoutcredentials. Oldadapter preserved in thisbatch;21relevanttests
passed onPi,noadditionalQwenrequests. No secrets stored,privateupload,newsoftware,
paidcompute,optimizerupdates,deletion or checkpointpromotion.

## Gates and cycle evidence

Dataset checks:unique source-boundedwindows,source hashes,ASRclocks,exactcriterion
support,nonmotioncue-null,duplicateexclusion andreserved-family isolation pass.
These are dataset checks,not modelqualitymetrics. DatasetSHA is in
 dataset-validation.json;cycle-ledger.json records baseline,hypothesis,change,
fixedfutureproductmetrics,regressions,cost,promotiondecision andnextstep.

Baseline remains unpromoted cleanbase60:usedBOSTstandingfalsemotion3/3 andcue1/1.
This step prepares evidence to address that gap;no claim it is fixed untiltraining
andconsistent source-family evaluation. Highest-impactnextstep:prepare additional
qualified ordinarybodyweight families fromnewer acquisition manifests,then freeze
a trainingrecipe and evaluatestandingfalsealarms,conditionalcueprecision and
unsupportedcorrections. Keep a separate untouchedfinaltest,not an endless score
increase on usedMarine/BOST development clips. No mandatorybad-formcatalogue,
extra humanjudge or Josemanualtimestamps.
