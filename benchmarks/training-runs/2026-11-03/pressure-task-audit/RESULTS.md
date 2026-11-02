# Pressure-task audit and controlled removal A — prepared, not started

The synthetic question asks for exact foot-pressure distribution from videos
without validated calibrated pressure labels. It was chosen as an auxiliary
unsupported-claim/abstention check,not professional-trainer teaching priority.
Each question ALSO supervises activity in the sameframes;these are not measured
force targets. Duplication at50%of originalupdates had no empirical justification.
Visible foot positioning/stance is a separate relevant coaching target.

| Run |Pressure rows|Pressureupdates|Sampled supervisedtargettokens|
|---|---:|---:|---:|
|Original152|38/76|76/152=50%|2336/4980=46.91%|
|Expandedunweighted304|21/86|38/152=25%|1129/4774=23.65%|
|Activityweighted304|21/86|38/152=25%|1129/4774=23.65%|
|LowerLR304|21/86|38/152=25%|1129/4774=23.65%|
|Subject-scope304|22/68|49/152=32.24%|1509/4955=30.45%|

Tokenvolume includesJSONanduncertaintytext;per-exampleCEisnormalized over its
supervisedtokens. These percentages are NOT measured gradient contribution or
proof of causality. Activityweight4branch has different lossweight units.

Important metric audit:coaching-only oldactivity remains12/16for152and repaired
304;Schoolcoachingactivity14/20→16/20;newpositive3clipcoachactivity1/6→6/6.
Thus the historical all-task23/32→21/32olddev drop comes from activity answered
inside auxiliarypressurequeries(11/16→9/16),not a drop in the coach-task subset.
Historicalscores/rejectionarenotrewritten:unsupportedSpanishcuesand4/4unwanted
held-demo cues remain real failures. No retroactivepromotion or claim oflivecoach.

A:from SAME152adapter+Adam,remove49pressureoptimizerstepsfromactual152stepcontrol
order. Keep exactremaining103coachupdates,46unique taskrows,43windows,26videos,
24new+22replayrows. Samecoachlabels/prompts/frames/losshyperparameters;nomore
coachpractice added.35rowstwice11thrice;53new/50replayupdates;7hold updates.
Finalglobalstep255. Botharmsinheritpressurelearninginoriginal152;thetestisolates
additionalpressuregradientsteps,not all history. Choosing152newcoachupdates would
confound removal with extra practice,so103is deliberate,not an arbitraryspeedcap.

Primaryevaluation prospectively uses unchangedcoaching-taskcases/prompts/rubric:
old16responses,School20,new6;comparecached152andcompletedcontrol on exactlysame
cases. Preserve oldall-taskscoredefinitions as history. A smallfixedlimitation
regression uses4existingdevwindows×2languages=8checks,not all42pressurequeries:
zawXRtyOTuA2–6,xsjkOnpLuFg3–7and28–32,MtCmspiA6Pc8–12. These are repeated
regressions,notfreshheldouttests;allsealedfinalsourcesremainsealed.

Two requested trainings run SEQUENTIALLY on16GBMac;one measured~9GBpeak.
A controlled removal;B improve source-supportedstance/feet,knee/trunk cue content
withoutpressuretasks,independent152start. Bpreparation mayrunlightlywhileAusesGPU.
Brequiresactualpreparedsources/targets andits ownnumericreport,not inventedready
counts or anotherpermissionrequest. No newweightupdateshave begun inthiscycle.
