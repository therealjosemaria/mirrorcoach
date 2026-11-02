import unittest
from scripts.acquisition.pi_section_transfer import merge_ranges,check_partition,check_selection,transcript_segments
class Tests(unittest.TestCase):
 def test_padding_overlap_merge_and_bounds(self):
  r=merge_ranges([{'start':1,'end':3,'id':'a'},{'start':3.5,'end':6,'id':'b'},{'start':9,'end':10,'id':'c'}],10,.5)
  self.assertEqual([(x['start'],x['end']) for x in r],[(.5,6.5),(8.5,10)]);self.assertEqual(r[0]['selection_ids'],['a','b'])
 def test_duplicate_windows_not_duplicate_files(self):
  self.assertEqual(len(merge_ranges([{'start':2,'end':4},{'start':2,'end':4}],8,1)),1)
 def test_outside_source_rejected(self):
  with self.assertRaises(ValueError):merge_ranges([{'start':4,'end':9}],8)
 def test_reserved_source_rejected(self):
  with self.assertRaisesRegex(ValueError,'reserved'):check_partition({'source_id':'alMQkEhX0I8'},{'entries':{'alMQkEhX0I8':{}},'partition':'development_preparation_only'})
 def test_pending_source_allocation_rejected(self):
  with self.assertRaises(ValueError):check_partition({'source_id':'new'},{'entries':{},'partition':'development_preparation_only'})
 def test_newly_sealed_family_role_blocks_extraction(self):
  plan={'roles':[{'source_id':'ACE','source_family_id':'ACEfamily','publisher':'ACEfitness','assigned_role':'final_test'}]}
  with self.assertRaises(ValueError):check_partition({'source_id':'ACE'},plan)
  with self.assertRaises(ValueError):check_partition({'source_id':'newrelated','source_family':'ACEfitness'},plan)
 def test_training_pool_role_and_unassigned_family(self):
  plan={'roles':[{'source_id':'train','source_family_id':'trainfamily','publisher':'Trainer','assigned_role':'training_pool'}]}
  self.assertEqual(check_partition({'source_id':'train'},plan),'training_pool')
  with self.assertRaises(ValueError):check_partition({'source_id':'unassigned'},plan)
 def test_new_recording_in_training_family_still_needs_assignment(self):
  plan={'roles':[{'source_id':'old','source_family_id':'trainfamily','publisher':'Trainer','assigned_role':'training_pool'}]}
  with self.assertRaisesRegex(ValueError,'requires_versioned_split_assignment'):check_partition({'source_id':'new','source_family':'Trainer'},plan)
 def test_authoritative_source_hash_mismatch_blocks(self):
  plan={'roles':[{'source_id':'train','assigned_role':'training_pool','sha256':'expected'}]}
  with self.assertRaisesRegex(ValueError,'source_hash_mismatch'):check_partition({'source_id':'train','sha256':'different'},plan)
 def test_authoritative_source_hash_matches(self):
  plan={'roles':[{'source_id':'train','assigned_role':'training_pool','sha256':'expected'}]}
  self.assertEqual(check_partition({'source_id':'train','sha256':'expected'},plan),'training_pool')
 def test_teacher_cannot_invent_timestamps_or_support(self):
  packet={'segments':[{'id':'a','start':1,'end':2,'text':'knees follow toes'}]};teacher={'identity':{'packet':packet},'output':{'records':[{'segment_id':'a','start':1,'end':2,'support':'knees follow'}]}}
  self.assertEqual(len(check_selection(packet,teacher)),1);teacher['output']['records'][0]['start']=0
  with self.assertRaises(ValueError):check_selection(packet,teacher)
 def test_wrapped_asr_and_source_identity(self):
  raw={'source_video_sha256':'a','raw_asr':{'segments':[{'id':0,'start':1,'end':2,'text':'squat'}]}}
  self.assertEqual(len(transcript_segments(raw,'a')),1)
  with self.assertRaises(ValueError):transcript_segments(raw,'b')
 def test_timestamped_captions_without_video_copy(self):
  raw={'events':[{'tStartMs':1000,'dDurationMs':1500,'segs':[{'utf8':'knees follow toes'}]}]}
  self.assertEqual(transcript_segments(raw,'a')[0]['end'],2.5)
if __name__=='__main__':unittest.main()
