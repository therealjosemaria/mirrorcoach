import json
import unittest
from mirrorcoach.pi_squat_session import Observation, PiSquatSession

class MotionDiagnosticsTest(unittest.TestCase):
    def setUp(self):
        self.s = PiSquatSession(phone_tracking=True)
        self.s.preview('synthetic')
        self.s.begin(0, require_ready=False)
        self.s.take_motion_diagnostics()
        self.seq = 0
        self.t = 0.0

    def feed(self, angle, *, framed=True, step=.1, view_changed=False):
        self.seq += 1
        self.t += step
        return self.s.receive('synthetic',self.seq,self.t,self.t,
             Observation(angle,framed,replay_view_changed=view_changed))

    def reset_reasons(self):
        return [e for e in self.s.take_motion_diagnostics()['events'] if e['type']=='motion_reset']

    def test_records_arming_lowering_and_count_without_landmarks(self):
        for a in [179]*8+[65]*17+[179]*12:self.feed(a)
        self.assertEqual(self.s.current,1)
        d=self.s.take_motion_diagnostics()
        changes=[e['changes'] for e in d['events'] if e['type']=='state_change']
        self.assertTrue(any(c.get('armed') is True for c in changes))
        self.assertTrue(any(c.get('lowered') is True for c in changes))
        self.assertTrue(any(c.get('count') == 1 for c in changes))
        self.assertNotIn('landmark',json.dumps(d))
        self.assertNotIn('image',json.dumps(d))

    def test_explains_capture_and_arrival_gap(self):
        self.feed(179);self.s.take_motion_diagnostics()
        self.feed(100,step=.6)
        self.assertEqual([e for e in self.reset_reasons() if e['reason']=='frame_gap'],[])
        self.assertEqual(self.s.delivery_gaps,(.6,.6))
        self.feed(100,step=1.)
        event=next(e for e in self.reset_reasons() if e['reason']=='frame_gap')
        self.assertAlmostEqual(event['timing']['capture_gap_s'],1.)
        self.assertAlmostEqual(event['timing']['arrival_gap_s'],1.)
        self.assertEqual(event['timing']['limit_s'],.9)

    def test_explains_unframed_and_view_change(self):
        self.feed(179);self.s.take_motion_diagnostics()
        self.feed(None,framed=False)
        self.assertIn('not_framed',[e['reason'] for e in self.reset_reasons()])
        self.feed(179,view_changed=True)
        self.assertIn('view_changed',[e['reason'] for e in self.reset_reasons()])

    def test_ring_is_bounded_and_reports_dropped(self):
        for i in range(140):self.s._reset_motion('synthetic')
        d=self.s.take_motion_diagnostics()
        self.assertEqual(len(d['events']),128)
        self.assertEqual(d['dropped'],12)
        self.assertEqual(self.s.take_motion_diagnostics(),{'events':[], 'dropped':0})

    def test_service_emits_bounded_transition_metadata_with_sample(self):
        import base64, io
        from contextlib import redirect_stdout
        from mirrorcoach.pi_squat_service import SquatDevelopment
        from mirrorcoach.pi_squat_guided import FRAME_CHECKS
        quality={n:{"state":"green","reason":"visible"} for n in FRAME_CHECKS}
        class Pose:
            live_continuity=True
            browser_counting=True
            def reset(self): pass
            def __call__(self, data, **kwargs):
                return Observation(179, True, quality=quality, diagnostic_sample={"synthetic":True})
        class Clock:
            now=1.0
            def __call__(self): return self.now
        clock=Clock()
        app=SquatDevelopment(Pose(),clock=clock,phone_tracking=True,split_voice=True,
                             manual_counting=True,continuous_counting=True)
        generation='00000000-0000-4000-8000-000000000001'
        app.dispatch('/v1/preview',{'generation':generation})
        app.dispatch('/v1/control/begin',{'generation':generation,'revision':app.status()['workout']['revision']})
        sink=io.StringIO()
        with redirect_stdout(sink):
            result=app.dispatch('/v1/frame',{'generation':generation,'sequence':1,'seconds':.1,
                                 'jpeg':base64.b64encode(b'synthetic').decode()})
        row=json.loads(sink.getvalue().strip())
        self.assertTrue(result['started'])
        self.assertIn('motion_diagnostics',row)
        self.assertEqual(row['gaps_s'],[None,None],'the first frame has no prior delivery')
        self.assertTrue(any(e['type']=='state_change' for e in row['motion_diagnostics']['events']))
        self.assertEqual(row['motion_diagnostics']['dropped'],0)
        self.assertEqual(app.session.take_motion_diagnostics(),{'events':[], 'dropped':0})

if __name__=='__main__':unittest.main()
