# Foot close-up: correct negative target,failed visual grounding

Source:https://www.youtube.com/watch?v=FoQzGbnn9Cg,selected0–4s. Actualinput:
activity_training_2026-11-02/input-cache/FoQzGbnn9Cg-0-4.mp4,eight2fps320×180frames,
allhead/chest,no feet. CacheSHA5ec24fd59e78f72aba2b3d92c19bb22ce3a573c3b90ff5f896998b2ff2289e3c;
sourceSHA39fdbd3c5842fb98659d3f74a297ea51eb1221a0f6cae98b0ad96511e8716f4d.
Allactual8frames were decoded/reviewed;no media mixup.

This was a trainingvisibilitycontrast,NOT a positivefoot target. Intentfoot_setup;
actualdecodedloss target:
`{"activity":"insufficient_view","cue":null,"correction":null,"unknown":"The feet are not visible."}`.
27completiontokens supervised. Eightexposures:steps154,172,191,200,213,228,245,256.
Overallmaskedrowloss.7705→.3131;not cue-nullprobability orproof visibilitywaslearned.
Step152alreadyinvented `Foot stance is at hip width.`;264adds `with toes turned
outward.` This is inherited/persistent hallucination,notinvisiblefeetpositive-label
contamination. Origin before152is unknown. Keepthiscorrectnegative,do notfilterit.

## All14rows

|Intent|Actualinputfeet|Actualcuetarget|Rows|
|---|---|---|---:|
|foot_setup|present|instruction|5|
|foot_coaching|present/partlyoverlapping|maintenance|4|
|foot_coaching|present|nullstandingcontext|4|
|foot_setup|absent|nullvisibilitycontrast|1|

No confirmedinvisiblepositive among9cue rows. The4visible/null rows are ordinary
standingcontexts,notvisibilitynegatives. Three reusepositivepixels butchangeintent.
Onlyoneinvisibleperson/view exists;zero invisiblefoot_coaching examples. All7dev
responses havevisiblefeet:there is no heldoutvisibilityexception check.

The5setuppositives express desiredprofessionalinstructions,not observedcorrectness.
Weliftturns/profileviews do not independentlyestablishwidth. The4maintenancecases
show normalmotion/hold,butprofileoverlap/camerachanges limit width/toeangle
observability. Three derivedmaintenancecases inheritedknee/backreviewprose:their
same-sourcefootinstructionlinks were explicit,butfootattribute-specificreview
wasnot structured. Instructiongoals andactualvisiblepattern muststaydistinct.
This is a task/coverage defect,not evidence to discard the professionalinstruction.

An intent-onlypresence rule matches9/14traincases;intent+coarseactivity matches13/14
andfails exactlytheinvisible-setup exception. Candidatebarepresenceis13/14. This
supports a shortcut hypothesis,not causalproof. Runna swaps changewholebodyactivity
aswellasfeet;1/2→2/2footconceptprovisional showsinputdependence,not detailedfoot
conditioning.152alreadygets7/7BAREdevcuepresencewithdescriptions/unknown/kneecues:
nonnullcue is notcoachingquality. See all14-audit.json forper-rowevidence.

## Actualfix: futureadmissionconsistency,nothistoricalscoreediting

Added mirrorcoach/foot_evidence.py. Reviews mustbindactualmodelinput fingerprint,
coverallselectedframes,andreadtheexplicitdecoded supervised_target,not arawsource
cue shadowedbycontextoverride. Invisible-footpositivecues fail;correctnullvisibility
contrasts remainadmitted. Instruction-only rows cannot silentlybecomeobserved
positivereferences;referenceattributesneedvisiblewitnesses. Stalepostcropreviews
andpartial-onlywidth/directionreferences fail. This is metadatareviewconsistency,
notautomatedvision or anoutputfilter. It does notmake the studentobeyvisibility.

Ninefocusedtests covertheseconditionsincludingactualFoQcacheidentity. All14correct
conditionalcue reviews pass;5instruction-onlypositives remainseparatefromobserved
referenceadmission. No historicaldata,targets,predictions,scores orcheckpoints were
changed. Never usegoldvisibilitylabels tosanitize rawvalidationpredictions.

## Boundednextproposal — notgeneratedortrained

OnPi,derive same-actor/same-activity/same-intent visiblefeet/feet-out-of-frame pairs
fromexistingnormalfootage,keepingknees/trunk/activityvisiblewherepossible. Explicit
footvisibility/observedstate precedessourceinstruction;desiredreferenceisnotan
observedpose label. Proposed6train-family pairs+3fitexcludeddev-family pairs,
bothintentsrepresented,allcropsgroupedwithoriginalfamily. Countsareproposalonly.
Compare rawpredictions withconstant/request-onlycontrols;include heldoutinvisible
views. No badformcatalogueor fabricatedanatomicalcorrection isrequired. This is one
checkfortheobservedgroundingfailure,not a framing-onlyproductmilestone. Thenmeasure
source-relativefootattributes. Exacthashes/data/settings/retentionneednewprereport.

Zero newmodelcalls orweightupdates thiscycle. Best152unchanged. Reviewcontactimages
arelocalQAderivativesonly,notnewtrainingdata orindependentvideos.


## Late timing-field clarification — bounded impact check

The Pi guide says historical `original_spoken_instruction_segments` may contain
visual alignment intervals. Native speech authority is `original_instruction_windows`
or the original source-bound raw ASR. Our student never reads the misnamed field:
actual frame PTS,visual_window_source_seconds and section mapping define its input.
Thus the close-up/negative target,model timestamps and all run outcomes are
unaffected. Do not call visual recut bounds exact utterance or word boundaries.
UCLAstancevisual11.5–19.5corresponds to a broad native spoken segment0–19.88;
Hawkesstancevisual26.5–35.3has native speech24.96–35.3. Weliftfootsetup native4.8–14.56
andWashington18.2–21.08stillprecede their later maintenance demonstrations,so those
chronology claims stand. Raw speech remains authoritative for precise quotes.
The guide and timing-impact.json append this clarification;no historicalbytes
are rewritten. Newfoot-v2packet is noted forfuture,not consumed ortrained here.
