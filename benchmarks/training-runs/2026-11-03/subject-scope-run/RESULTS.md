# Subject/scope data-repair run — rejected

Actual152updates fromstep152+Adam to experimental304;only data intervention
changed versus the2e-5control:68reviewedrows,explicitneutralperson/intervalscope,
ambiguousrowsexcluded,2oldholdwindowsrestored. Not a single-component ablation.
Optimization/rank/frames/loss remained as prereported.

| Metric |152anchor|priorLR2e-5control|datarepair|
|---|---:|---:|---:|
|Olddev activity|23/32|21/32|21/32|
|School activity|28/40|32/40|32/40|
|School usable cue precision|1/6|2/8|2/8|
|School usable opportunity coverage|1/4|2/4|2/4|
|Newdev activity|5/12|11/12|12/12|
|Newdev usable cue coverage|0/6|2/6|3/6|
|Newdev lexical language consistency|7/12|9/12|10/12|

Newdev12responses=3windows×2tasks×2languages;School40=10windows×4responses;
not independent12/40videos. Reuseddevelopment/School only;allfinalsealed.
Newdev3usablecuesareEnglish;2SpanishrequestsproduceEnglishand1Spanishresponse
combines lowering/legflexion to raisehips,not one clear source-selected action.

Primary failure unchanged:Schoolnon-cuehold/demoopportunities still receive4/4
unwantedcues. RawSpanishexamples:"Flexiona las piernas y eleva las rodillas"
and"Flexiona la pierna izquierda y eleva la cadera". These are unsupported even
though correction=null;nullcorrectionfield doesnot make a cue grounded/safe.
School32/40 and lexicalcue4/4 would hide this failure;actualusable2/4opportunities
and2/8precision. Standing/no-cue7/8olddev vs8/8anchor,12/12School preserved;
pressureabstention16/16olddev,20/20School,6/6newdev.

Decision:rejectunderpreregisteredcriteria,keep152incumbent. Datarepairimproved
newdevrecognition/format and oneEnglishcue,not demonstrated reliablecoaching.
Interimoldactivity24/32,23/32,22/32at40/80/120updates;final21/32.Noearlystop
criteriontriggered,noselectionofbestinterimcheckpoint.

68rows,43windows,26videos;52rowstwice16thrice;53new/99replayactualupdates,11
holdupdates.Exactplannedorderverified;152updatesneverextended.294.84seconds
optimizer,591.26secondstotal,peak8.951GB;reloadexact/base+anchorunchanged.
No universitycalls. No arbitraryprojectwallcap afterlateruserinstruction;old
compiled1800secondguardwasnotreached. Preserveexecutedsource/frozeninputs.

Concrete next issue:School already has an explicit target-personidentifier. Its
held-demo intervals still have ordinary_bodyweight taskcontext;activitylabels
are listedwithout motion/hold definitions.154–158 allows BOTHholdandsquat while
expectingnocue,so category accuracyalonecannotgradeinstructionapplicability.
Do not retune oldlabels afterseeingoutputs. A bounded frozen-weight global
taxonomy/applicability probe can test thiswithoutfeedingper-windowanswers.
Do not launch anotheroptimizerbranchorstopprojectbecauseoneexperimentended.
