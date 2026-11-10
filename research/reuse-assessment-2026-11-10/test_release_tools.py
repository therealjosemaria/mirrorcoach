import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('fusion_check',Path(__file__).with_name('check_fusion.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class FormTests(unittest.TestCase):
    def test_accepts_only_exact_provider_form_and_hidden_fields(self):
        p=module.DownloadForm();p.feed('<form id="download-form" action="https://drive.usercontent.google.com/download"><input type="hidden" name="id" value="public-file"><input name="ignored" value="x"></form>')
        self.assertEqual(p.fields,{'id':'public-file'})
    def test_rejects_unexpected_host(self):
        p=module.DownloadForm()
        with self.assertRaises(ValueError):p.feed('<form id="download-form" action="https://example.com/download">')
    def test_ignores_unrelated_forms(self):
        p=module.DownloadForm();p.feed('<form id="login"><input type="hidden" name="password" value="ignore"></form>')
        self.assertIsNone(p.action);self.assertFalse(p.fields)
if __name__=='__main__':unittest.main()
