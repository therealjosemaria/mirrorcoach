import json,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT)]
from delivery import RecentHipCoach


def row(component,t,relation='inside'):
    return dict(component=component,relation=relation,value=12.,lower=0.,upper=None,distance=0.,
        reference_id='hip-start-source-guidance-v1' if component=='hips' else 'torso-ref',evidence_id=f'{component}:{t}',
        affirmation='Good, hips back.' if component=='hips' else 'Good, keep your chest up.',
        correction='As you lower, move your hips back.' if relation=='below' else None,
        phase='lowering',native_time=t-.05,pose_available_at=t)


class DeliveryTests(unittest.TestCase):
    def make(self):
        coach=RecentHipCoach({'Good, keep your chest up.':2.,'Good, hips back.':1.2,'As you lower, move your hips back.':2.})
        self.observe(coach,0.,[row('torso',0.)]);self.observe(coach,.2,[row('torso',.2)])
        self.observe(coach,.3,[row('hips',.3)]);self.observe(coach,.5,[row('hips',.5)])
        self.assertIn('hips',coach.queue.pending)
        return coach
    def observe(self,coach,t,rows=None,**changes):
        args=dict(context='test/squat/side',activity='active',assessments=rows if rows is not None else
            [dict(component='hips',relation='unavailable',reason='not_admitted_side_lowering',evidence_id=f'neutral:{t}')],
            current_pose_time=t-.05,current_pose_available_at=t,hip_observable=True)
        args.update(changes);return coach.observe(t,**args)
    def test_confirmed_hip_waits_for_prior_speech_and_gap_then_plays_once(self):
        c=self.make();original=c.queue.pending['hips']['evidence'].copy()
        for i in range(6,65):self.observe(c,i/10)
        hips=[s for s in c.starts if s['component']=='hips'];self.assertEqual(len(hips),1)
        self.assertAlmostEqual(hips[0]['start'],4.2);self.assertEqual(hips[0]['evidence'],original)
        self.assertIn(hips[0]['id'],c.session.acknowledged)
        self.assertFalse(c.queue.pending)
    def test_pause_cancels_waiting_hip_and_stops_current_speech(self):
        c=self.make();self.observe(c,.6,activity='inactive');self.assertFalse(c.queue.pending)
        self.assertEqual(c.starts[0]['effective_end'],.6)
        for i in range(7,70):self.observe(c,i/10)
        self.assertFalse(any(s['component']=='hips' for s in c.starts))
    def test_actual_contradiction_cancels_old_praise_on_first_observation(self):
        c=self.make();self.observe(c,.6,[row('hips',.6,'below')]);self.assertNotIn('hips',c.queue.pending)
        for i in range(7,70):self.observe(c,i/10)
        self.assertFalse(any(s['component']=='hips' for s in c.starts))
    def test_missing_current_leg_cancels_without_fault_or_new_praise(self):
        c=self.make();self.observe(c,.6,hip_observable=False);self.assertNotIn('hips',c.queue.pending)
        self.assertEqual(len(c.starts),1)
    def test_context_change_cancels_old_praise(self):
        c=self.make();self.observe(c,.6,context='other-person/squat/side');self.assertNotIn('hips',c.queue.pending)
    def test_long_queue_does_not_extend_original_observation(self):
        c=self.make();c.queue.available=20.
        for i in range(6,210):self.observe(c,i/10)
        self.assertFalse(any(s['component']=='hips' for s in c.starts));self.assertFalse(c.queue.pending)
    def test_nonhip_cues_keep_one_second_expiry(self):
        c=RecentHipCoach({'Good, keep your chest up.':2.});c.queue.available=20.
        self.observe(c,0.,[row('torso',0.)]);self.observe(c,.2,[row('torso',.2)])
        self.assertIn('torso',c.queue.pending)
        self.observe(c,1.3);self.assertNotIn('torso',c.queue.pending)
    def test_unknown_activity_cancels(self):
        c=self.make();self.observe(c,.6,activity='unknown');self.assertFalse(c.queue.pending)
if __name__=='__main__':unittest.main()
