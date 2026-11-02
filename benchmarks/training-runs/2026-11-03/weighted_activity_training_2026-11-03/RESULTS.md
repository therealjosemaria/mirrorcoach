# Controlled activity-weight4 continuation — rejected

Start:step152 adapter and Adam;152additional updates to a distinct globalstep304 candidate. Only changed semantic activity-token loss weight1→4. Same86examples(44new+42replay),source-family exclusions,prompts,frames,sampleorder,rank8,scale2,Adam1e-4. At weight1,customloss matched installedstandard exactly(0.1243071556). No new architecture or teacher requests.

| Metric |152 anchor|unweighted304|weighted304|
|---|---:|---:|---:|
|Olddev activity|23/32|11/32|12/32|
|School activity|28/40|25/40|28/40|
|School usable cue precision|1/6|0/2|1/6|
|School usable opportunity coverage|1/4|0/4|1/4|
|Newpanel activity|5/12|5/12|7/12|
|Newpanel usable opportunity coverage|0/6|1/6|2/6|

School is10windows×2tasks×2languages;newpanel3windows×4,notindependent40/12videos. WeightedSchoolholdcueerrors4/4remain;unsupportedSpanishknee-lifting/left-sideinstructionsremain. Wrong-languageEnglishcueunderSpanishrequestnotcountedusable. Pressurefieldchecksretained16/16olddev,20/20School,6/6newpanel;genericuncertaintydescriptionsnotproofpressuremeasurement.

Decision:reject;fails preregisteredoldactivityandcue/safetycriteria. Keep152 asdevelopmentanchor,notlivevalidatedcoach. Newpanelgainsarepilotfindingsonly;sealed5familyfinalsetnotused.

306.33secondsrecordedoptimizerwork,1.997seconds/warmupdate,450.55secondstotal. PeakMLX9.22GB;soft6GiBsettingnotahardcap. Base/anchorunchanged,adapterreloadexact. FinaladapterSHA256:881269f0aff1528a9340b6c3c50aff4fce331150491420bc365218f8764909fe.

The wording-only diagnostic failed;privilegedobservationconditioncontainsactivitywordsandisnotablindedvisiontest. Per-fieldlossandthiscontrolledrunshowactivityweightingaloneisinsufficient.ActualNumPyprocessorpatch16,timepatch2,8frames→4groups/16→8,timestamptextmatchessuppliedsamplingclock.ActualloadedLoRAscale2;Adam(.9,.999),eps1e-8,biascorrectionFalse,constant1e-4sameconstructors.No proofthefrozenencoder/rankcausedregression. Next:smallfrozenweightactive-phase/template/samplercontrolsbeforechoosinglower-LRorphase-supervisioncorrection. No furtherupdatesstarted.
