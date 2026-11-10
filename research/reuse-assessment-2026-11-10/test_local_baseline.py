import importlib.util,sys,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('local_baseline',Path(__file__).with_name('run_local_baseline.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class RunnerTests(unittest.TestCase):
 def test_strict_actual_json(self):
  self.assertEqual(m.parse_answer('prefix {"activity":"standing","speak":false,"cue":null} suffix')['speak'],False)
  self.assertIsNone(m.parse_answer('{"activity":"standing","speak":"false","cue":null}'))
  self.assertIsNone(m.parse_answer('No JSON here'))
 def test_prompt_does_not_include_expected_labels(self):
  d={'prompts':{'raw':'Observe.','hybrid_suffix':' Measurements: '},'hybrid_evidence':{'x':{'value':1}}}
  case={'id':'x','expected_activity':'hidden-answer'}
  self.assertEqual(m.prompt_for(d,case,'raw'),'Observe.')
  self.assertNotIn('hidden-answer',m.prompt_for(d,case,'hybrid'))
 def test_process_timeout_and_success(self):
  r=m.bounded_command([sys.executable,'-c','print("ok")'],2);self.assertFalse(r['timed_out']);self.assertEqual(r['returncode'],0)
  r=m.bounded_command([sys.executable,'-c','import time;time.sleep(5)'],.1);self.assertTrue(r['timed_out']);self.assertLess(r['wall_seconds'],4)
if __name__=='__main__':unittest.main()
