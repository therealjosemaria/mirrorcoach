# Controlled lower-learning-rate continuation — rejected

Restored step152 adapter and Adam state exactly,then changed constantLR1e-4→2e-5.
Same86examples,152updates,seed/order,frames,prompts,rank8/scale2 and standardloss.
Order matches rejected unweighted control exactly;no fourth branch this cycle.

| Metric |152anchor|unweighted1e-4|weightedactivity4|lowerLR2e-5|
|---|---:|---:|---:|---:|
|Olddev activity|23/32|11/32|12/32|21/32|
|School activity|28/40|25/40|28/40|32/40|
|School usable cue precision|1/6|0/2|1/6|2/8|
|School usable opportunity coverage|1/4|0/4|1/4|2/4|
|Newdev activity|5/12|5/12|7/12|11/12|
|Newdev usable cue opportunity coverage|0/6|1/6|2/6|2/6|

School40responses=10windows×2tasks×2languages;newdev12=3windows×4tasks/languages,
not independent40/12videos. Reused development/validation only;allfinal sources
sealed. No live/safety/generalization claim.

Interim olddev activity at40/80/120updates:21/32,23/32,21/32. No two consecutive
>=4netdrops,so the preregistered early stop did not fire. Final21/32 fails23/32
preservationfloor;oldstanding/no-cue7/8vs8/8. Schoolstanding/no-cue12/12 and
pressure-abstention20/20 preserved;holdcueerrors4/4persist. UnsupportedSpanish
knee-lifting/unilateralhip cues remain and appear at more speaking opportunities.
Schoollexicalcue4/4 would overstate actual source support:usable2/4.

Newdev has5parseable nonnull cues:2usableEnglish hip/knee lowering responses,
2wrong-languageEnglish cues underSpanish request,and1addedparallel-thighdepth
goal. The last copies actualBupaon-screentext,but fulltextwas not in frozen
selectedcriterion;do not retroactively enlarge scoring or call it personalized
depthvalidation. OneSpanish answer is truncated invalidJSON. Newlanguagelexical
9/12vs7/12anchor;this still fails reliableSpanishcoaching.

Decision:rejectpromotion,retain152developmentincumbent. LowerLR significantly
mitigated loss of oldactivity relative1e-4 and improved heldout-familydevelopment
recognition/generalcuecoverage,but did not preserve all older capability or solve
unsupportedcuebehavior. This supports learning-dynamics sensitivity,not unique
proof that LR was the entire cause. Step152 itself remains poor at cue relevance.

311.66secondsoptimizer,606.42secondstotalincluding interim/finalevaluation,
peakMLX9.223GB;swap4.197→6.848GB. Adapterreloadexact,base/anchorunchanged.
152updates from152→304;76new+76replay actualupdates;no universitycalls.
See cycle-ledger.json for checkpoint/dataset hashes and semantic-audit.

Next:stop optimizer-branch hunting. A concrete source-grounding loss is recorded
in learning-dynamics/subject-grounding-audit.json:review names grey-shirtedperson
standing whileblack-clothedcoach bends,but generictrainingpromptdrops subjectID.
Keep target person and intended temporal scope explicit in the next data pass.
No data changed mid-run;no checkpointdeleted or furthertrainingstarted.
