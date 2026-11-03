import tempfile,pathlib,unittest,concurrent.futures
from acquisition_registry import Registry,Blocked,canonical,migrate
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.tmp.name);self.r=Registry(self.p/'registry.json');self.url='https://youtu.be/abcdefghijk'
 def tearDown(self):self.tmp.cleanup()
 def preview(self):
  return {'result':'relevant_target_confirmed','evidence':'actual preview frames and movement reviewed','target_time_range':[10,25],'visibility':{p:{'feet_visible':True,'knees_visible':True,'trunk_visible':True,'evidence':'actual '+p+' preview frame reviewed'} for p in ['standing','bottom']},'constraint_review':{'ordinary_unloaded_unsupported':True,'wall_constraint':False,'box_support':False,'hand_support':False,'external_loading':False,'evidence':'actual target passage reviewed'}}
 def add(self,**extra):
  d=dict(url=self.url,preview=self.preview(),content_comparison={'compared_against_inventory':True,'result':'no_match_found','evidence':'timeline comparison; transformed overlap not ruled out'});d.update(extra);return self.r.add(d)
 def reserve(self,**kw):return self.r.reserve(self.url,self.p/'out.mp4',100,min_free_bytes=0,**kw)
 def test_url_variants(self):
  urls=[self.url,'https://www.youtube.com/watch?v=abcdefghijk&t=20&utm_source=x','https://youtube.com/shorts/abcdefghijk?feature=share']
  self.assertEqual(len({canonical(x)[0] for x in urls}),1)
  for u in urls:self.r.add({'url':u})
  with self.r.transaction() as rows:self.assertEqual(len(rows),1)
 def test_rejected_denied_trashed_downloaded_inprogress(self):
  for status in ['rejected','trashed','downloaded','inprogress']:
   with self.subTest(status=status):
    with self.r.transaction() as rows:rows.clear()
    self.add(status=status)
    with self.assertRaises(Blocked):self.reserve()
  with self.r.transaction() as rows:rows.clear()
  self.add(status='failed',access_denied=True,failure_kind='transient')
  with self.assertRaisesRegex(Blocked,'access_denied'):self.reserve(resume=True)
 def test_failed_and_partial_resume(self):
  self.add(status='failed',failure_kind='transient',partial_path=str(self.p/'out.mp4'));(self.p/'out.mp4').write_bytes(b'partial')
  with self.assertRaises(Blocked):self.reserve()
  self.assertTrue(self.reserve(resume=True));self.assertEqual((self.p/'out.mp4').read_bytes(),b'partial')
 def test_other_failure_cannot_resume(self):
  self.add(status='failed',failure_kind='other')
  with self.assertRaises(Blocked):self.reserve(resume=True)
 def test_existing_file(self):
  self.add();(self.p/'out.mp4').write_bytes(b'existing')
  with self.assertRaisesRegex(Blocked,'existing_file'):self.reserve()
 def test_concurrent_reservation(self):
  self.add()
  def go(_):
   try:return bool(self.reserve())
   except Blocked:return False
  with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:self.assertEqual(sum(pool.map(go,range(8))),1)
 def test_preview_and_content_gate(self):
  self.add(preview={})
  with self.assertRaisesRegex(Blocked,'preview'):self.reserve()
  with self.r.transaction() as rows:rows[0]['preview']=self.preview()
  with self.r.transaction() as rows:rows[0]['content_comparison']={}
  with self.assertRaisesRegex(Blocked,'content_comparison'):self.reserve()
 def test_content_duplicate(self):
  self.add(duplicate_of='youtube:other')
  with self.assertRaisesRegex(Blocked,'content_duplicate'):self.reserve()
 def test_phase_visibility_required_before_transfer(self):
  self.add()
  for phase in ['standing','bottom']:
   with self.r.transaction() as rows:rows[0]['preview']=self.preview();rows[0]['preview']['visibility'][phase]['feet_visible']=False
   with self.assertRaisesRegex(Blocked,'phase_visibility'):self.reserve()
 def test_external_constraints_rejected_before_transfer(self):
  self.add()
  for kind in ['wall_constraint','box_support','hand_support','external_loading']:
   with self.r.transaction() as rows:rows[0]['preview']=self.preview();rows[0]['preview']['constraint_review'][kind]=True
   with self.assertRaisesRegex(Blocked,'unconstrained'):self.reserve()
 def test_storage_and_explicit_restriction(self):
  self.add()
  with self.assertRaisesRegex(Blocked,'insufficient_storage'):self.r.reserve(self.url,self.p/'out.mp4',10**30)
  with self.r.transaction() as rows:rows[0]['explicit_use_restriction']='known research-only restriction'
  with self.assertRaisesRegex(Blocked,'explicit_use_restriction'):self.reserve()
 def test_success_requires_actual_saved_context(self):
  self.add();token=self.reserve()
  with self.assertRaisesRegex(Blocked,'verification'):self.r.finish(self.url,token,{'decode_ok':True,'audio_ok':True,'duration_complete':True,'sha256':'x'})
 def test_rebuilt_registry_preserves_deletion_tombstone(self):
  import json
  (self.p/'LATEST.json').write_text(json.dumps({'collection_manifest':'collection.json'}))
  (self.p/'collection.json').write_text(json.dumps({'entries':[{'source_id':'abcdefghijk','url':self.url,'count_as_stored_recording':False,'storage_status':'permanently_deleted_authorized_rubbish'}]}))
  rebuilt=migrate(self.p)
  with self.assertRaisesRegex(Blocked,'trashed'):rebuilt.reserve(self.url,self.p/'out.mp4',100,min_free_bytes=0)
 def test_landscape_and_portrait_video_formats(self):
  from acquire_registered_batch import candidate_video
  for w,h in [(640,360),(854,480),(360,640),(480,854)]:self.assertTrue(candidate_video({'width':w,'height':h,'vcodec':'avc1','protocol':'https'}))
  for w,h in [(1080,1920),(720,1280),(0,480),(240,426)]:self.assertFalse(candidate_video({'width':w,'height':h,'vcodec':'avc1','protocol':'https'}))
if __name__=='__main__':unittest.main()
