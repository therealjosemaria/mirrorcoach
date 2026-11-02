import unittest
from scripts.acquisition.transfer_sections_to_mac import ROOT,is_section_cache_path
class ReceiverPaths(unittest.TestCase):
 def test_checked_cache_containers_supported(self):
  for suffix in ['mp4','mkv']:
   self.assertTrue(is_section_cache_path(ROOT+'checked/cache/'+'a'*64+'.'+suffix))
 def test_original_source_and_other_paths_rejected(self):
  for path in [ROOT+'source.mp4',ROOT+'cache/source.mkv','/tmp/cache/'+'a'*64+'.mkv',ROOT+'cache/'+'a'*64+'.mov']:
   self.assertFalse(is_section_cache_path(path))
 def test_traversal_rejected_even_with_valid_name(self):
  self.assertFalse(is_section_cache_path(ROOT+'cache/../../original/'+'a'*64+'.mkv'))
if __name__=='__main__':unittest.main()
