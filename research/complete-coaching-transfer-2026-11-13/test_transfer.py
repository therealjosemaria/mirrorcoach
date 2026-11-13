"""Mechanism and actual-artifact checks for this isolated complete replay."""
import hashlib,json,sys,unittest,wave
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT))
from replay import latest_worker,retained_regressions
from prepare import native_index
from activity_worker import parse
from gate import GatedCoach
from mirrorcoach.stance_response import assess

def read(name):return json.loads((HERE/name).read_text())
class TransferTests(unittest.TestCase):
    def test_latest_slot_drops_backlog_and_never_reads_future(self):
        rows=[dict(end=float(t),processing_seconds=2.4) for t in range(5)]
        run,dropped=latest_worker(rows,start=0.)
        self.assertEqual([r['end'] for r in run],[0.,2.,4.]);self.assertEqual(dropped,[1.,3.])
        for r in run:
            self.assertGreaterEqual(r['worker_start'],r['end'])
            self.assertAlmostEqual(r['available_at']-r['worker_start'],2.4)
    def test_native_frames_do_not_look_ahead(self):
        fps=23.976023976
        # A decoded frame is identified by its presentation timestamp, not the
        # end of the next frame's display interval.
        for t in [27.,27.2,49.,49.3409583]:self.assertLessEqual(native_index(t,fps)/fps,t+1e-7)
    def test_parser_never_guesses_invalid_responses(self):
        self.assertEqual(parse('B.'),'B');self.assertEqual(parse('B because knees bend'),'invalid');self.assertEqual(parse('A',True),'invalid')
    def test_received_pause_stops_speech_and_cancels_pending(self):
        g=GatedCoach('setup_aware',{'Good stance.':2.})
        for t in [0.,.2]:
            g.observe(t,context='test/front',activity='active',assessments=[assess(1.,reference_id='r',evidence_id=str(t),placement_confirmed=True)])
        self.assertEqual(len(g.starts),1)
        g.observe(.5,context='test/front',activity='inactive')
        self.assertEqual(g.starts[0]['effective_end'],.5);self.assertEqual(len(g.stops),1);self.assertFalse(g.queue.pending)
        g.observe(.6,context='test/front',activity='unknown');self.assertEqual(len(g.starts),1)
    def test_both_original_passes_reproduce_exactly(self):
        r=retained_regressions();self.assertTrue(r['exact_replay_preserved'])
        self.assertEqual(r['tabata_original']['correct_cases'],44);self.assertEqual(r['fittr_original']['correct_cases'],44)
        self.assertEqual(r['tabata_full']['matches'],214);self.assertEqual(r['fittr_full']['matches'],65)
    def test_actual_cues_are_causal_grounded_and_do_not_overlap(self):
        r=read('COACH_REPLAY.json');self.assertGreaterEqual(len(r['queue_starts']),2)
        for c in r['queue_starts']:
            e=c['evidence'];self.assertEqual(e['relation'],'inside');self.assertEqual(c['message'],e['affirmation'])
            self.assertLessEqual(e['pose_available_at'],c['start']);self.assertLessEqual(c['start']-e['native_time'],1.)
        for a,b in zip(r['queue_starts'],r['queue_starts'][1:]):self.assertGreaterEqual(b['start'],a['effective_end']+2.)
        self.assertTrue(all(x['seconds']==0 for x in read('SUMMARY.json')['reviewed_pause_speech_overlap']))
    def test_reference_family_excluded_and_stance_is_continuous(self):
        measurements=read('MEASUREMENTS.json');family=read('CONTRACT.json')['source']['family']
        inside=[a for r in measurements for a in r['assessments'] if a['component']=='stance' and a['relation']!='unavailable']
        self.assertEqual(len({a['value'] for a in inside}),1)
        for r in measurements:
            for n in r['geometry'].get('torso_bank',{}).get('neighbours',[]):self.assertNotEqual(n['family'],family)
    def test_audio_cache_matches_text_duration_and_hash(self):
        private=ROOT/'benchmarks/private/complete-coaching-transfer-2026-11-13/michael-audio'
        m=json.loads((private/'MANIFEST.json').read_text());self.assertEqual(m['voice'],'am_michael');self.assertEqual(len(m['phrases']),35)
        bank={x['message']:x for x in m['phrases']}
        for c in read('COACH_REPLAY.json')['queue_starts']:
            a=bank[c['message']];p=private/a['file'];self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),a['sha256'])
            with wave.open(str(p)) as f:self.assertAlmostEqual(f.getnframes()/f.getframerate(),a['duration_seconds'])
    def test_all_preexisting_files_and_index_are_unchanged(self):
        for name,digest in read('PROTECTED.json').items():
            p=ROOT/name;self.assertTrue(p.is_file(),name);self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),digest,name)
    def test_inference_caps_and_complete_input_coverage(self):
        self.assertEqual(read('POSE_RUN.json')['calls'],113);self.assertLessEqual(read('ACTIVITY_RUN.json')['calls'],72)
        self.assertEqual(len(read('INPUTS.json')['cases']),24);self.assertEqual(read('MEASUREMENT_SUMMARY.json')['pose_found'],113)
    def test_presentation_crop_keeps_all_detected_body_points(self):
        for r in read('MEASUREMENTS.json'):
            for x,y,_,_ in r['points']:
                self.assertTrue(160<=x*640<=440 and 60<=y*360<=340)
    def test_embedded_mix_has_speech_and_silence_in_reviewed_pause(self):
        import numpy as np
        from render import mix_audio,PRIVATE
        m=json.loads((PRIVATE/'michael-audio/MANIFEST.json').read_text());start,end=read('CONTRACT.json')['source']['window']
        audio,rate=mix_audio(read('COACH_REPLAY.json')['queue_starts'],m,end-start,start)
        p=read('SUMMARY.json')['reviewed_pause'];self.assertFalse(np.any(audio[round((p[0]-start)*rate):round((p[1]-start)*rate)]))
        self.assertGreater(float(np.max(np.abs(audio))),.01)
if __name__=='__main__':unittest.main()
