# Focused back trial — partial acquisition, rejected for preservation/validation

The exact17:45UTC prereport was delivered before weights. Start152+exactAdam,
Englishonly,9trainexamples/8ranges/6families;5prospective localdevelopmentwindows/
3fitexcludedfamilies. No finaltest,no knee/foot/armcuetargets or pressuretraining.
Sourceprofessionalinstruction/positiveheldandmovingreferences,notbadformcatalog.

The run stopped at the predeclared preservation gate after36updates→step188,
not the144ceiling. At1/2/4exposures,complete training responses were4/9,4/9,6/9.
OldEnglishactivity was6/8,6/8,then4/8. Both new errors are the two paused-bodyweight
zawwindows:they change squat→insufficient_view andsquat→transition. Other six old
activity predictions are unchanged;standingno-cue2/2is preserved. The gate and
rejection remain as prereported;we do not reclassify these failures away posthoc.

| Paired result |152|188|
|---|---:|---:|
| Source-grounded back cue coverage,fit-excluded families |0/3|2/3|
| Validation standing/no-cue |2/2|2/2|
| Complete validation responses(activity+cue/schema) |2/5|3/5|
| Validation cue eligibility balancedaccuracy |.50|.833|
| Matched swapped-pixel controls,complete responses |2/4|2/4|
| Swapped-pixel controls,cue eligibility only |2/4|3/4|
| Training back cue coverage |0/4|3/4|
| Training no-cue context correctness |5/5|4/5|
| Complete training responses |4/9|6/9|
| Old English activity |6/8|4/8|

This is evidence of actual source-aligned wording acquisition across source
families,but fails all5validation responses,preservation,and fullswapcontrol gates.
UCLAactive receives `Keep your chest up.`;Hawkesheld also receives thatmaintenance
cue but is wronglyclassifiedsquat ratherthanhold. Canberra is wronglystanding/
no-cue. The cropped Fernando trainingview receives `Keep your back straight and
knees slightly bent.` despite no fulltorso view and no knee objective. Wodstar's
mixedstanding/descent/hold trainingwindow still gets no cue. No back rerun follows.

All three localvalidationfamilies were fitexcluded;UCLA/Canberra/Hawkes were absent
from152fitting. They remain development data,not pristine finaltest. The swapped
controls are synthetic input-dependence diagnostics,preserving original prompt/
timing while exchanging actual same-family pixels;they are not newreal footage.
Alwayscue andnevercue baselines havebalancedaccuracy.5. Correct cue selection is
not an independentlyvalidated back-error classifier or spinal/injury judgment.

Training57.27seconds,total186.20seconds,peakMLX5,137,017,800bytes.36finite-gradient
updates;gradientL2min/median/max.143/2.439/5.635. AdamLR2e-5,rank8/scale2qv24–27,
vision/basefrozen,completionlossweights1,batch1/noaccum,8realreviewedframes unchanged.
Checkpointreloadexact;base/152unchanged. Adapter188SHA
5a8029ad7c8aaa3bd8ddf998422a6281b47348e474bb29cfb7fd8a3d8d03c444;
AdamSHAccd9108f806071f50e6ccff32530471559580fcc386d4edb1de7345b46e2af5a.
No activeprocess. Candidate is a retained local rejected artifact;no deletion.

Decision:keep152developmentincumbent. Followuserconditionalinstruction:foot-only
trial next after its numbers are delivered. Do not resume188 or launch another
backLR/epoch branch. Foot data must include real moving/held contexts to avoid
becoming only a static-setup language task. No claim this guarantees retention.

run.py hasprovisionallexical checks;score.py separatelyaudits cueeligibility versus
complete-response accuracy with exact per-rowoutputs. Rawpairedoutputs,exposure
steps,mask/timeaudit,split/hashes and lineage are retained. No validation-based
mid-run tuning;baseline andterminal only. Prior histories are unchanged.
