"""Plot observed approved-reference timing, without assuming a bell curve."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mirrorcoach.tempo_reference import METRICS,TempoReference


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('profile','evaluation','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    profile=json.loads(args.profile.read_text());evaluation=json.loads(args.evaluation.read_text())
    if evaluation['tempo_model_sha256']!=hashlib.sha256(args.profile.read_bytes()).hexdigest():raise ValueError('Profile/replay mismatch')
    if evaluation['video_sha256'] in {s['video_sha256'] for s in profile['sources']}:raise ValueError('Evaluation recording entered training')
    model=TempoReference(profile).model
    samples=[s['cycles'] for s in model['sources']]+[[r['refined_durations_seconds'] for r in evaluation['records'] if r['fully_bounded_cycle']]]
    if len(samples)!=3:raise ValueError('This named plot expects two training sources plus one evaluation source')
    names=['Marine 14s (fit)','Black T-shirt 24s (fit)','White T-shirt 28s (evaluation)']
    fig,axes=plt.subplots(2,2,figsize=(10,7));colors=['#2563a6','#9c5628','#26835d']
    titles={'descent':'Lowering','bottom_hold':'Bottom pause','ascent':'Rising','total':'Whole repetition'}
    for key,ax in zip(METRICS,axes.flat):
        stats=model['statistics'][key];mean=stats['mean_seconds'];sd=stats['descriptive_sd_seconds']
        ax.axvspan(mean-sd,mean+sd,color='#cbd5e1',alpha=.6,label='Fit mean +/- descriptive SD')
        ax.axvline(mean,color='#475569',linestyle='--',linewidth=1)
        for i,cycles in enumerate(samples):
            jitter=[i+.2*(j/(len(cycles)-1)-.5) if len(cycles)>1 else i for j in range(len(cycles))]
            ax.scatter([c[key] for c in cycles],jitter,color=colors[i],s=27,alpha=.8,zorder=3)
        ax.set_yticks(range(3),names,fontsize=8);ax.set_ylim(2.4,-.4);ax.set_xlim(left=min(-.02,mean-sd-.02))
        ax.set_xlabel('Estimated duration (seconds)');ax.set_title(titles[key]);ax.grid(axis='x',alpha=.18)
    fig.suptitle('Accepted squat tempo: actual estimated samples, not an assumed bell curve',fontsize=12)
    fig.text(.5,.035,'Fit statistics give equal weight to each recording. Repetitions within a recording are correlated.\nShaded spread is descriptive, not an acceptance interval. Whole-clip approval; phase times are inferred.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.09,1,.95));args.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(args.output,dpi=160);plt.close(fig)
    args.output.with_suffix('.json').write_text(json.dumps({'sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),'profile_sha256':hashlib.sha256(args.profile.read_bytes()).hexdigest(),'evaluation_video_sha256':evaluation['video_sha256'],'cycles_by_source':[len(s) for s in samples],'limits':'Descriptive plot; no normality, safety or independent timing-accuracy claim.'},indent=2)+'\n')
    print(args.output.resolve())


if __name__=='__main__':main()
