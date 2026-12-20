import json
import tempfile
import unittest
import subprocess
import sys
from pathlib import Path
from inspector import inspect_save, format_report

class M2Tests(unittest.TestCase):
    def test_attached_nested(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'save.json'
            u='https://example.com/a'
            p.write_text(json.dumps({'ObjectStates':[{'Name':'Bag','ChildObjects':[{'Name':'Custom_Model','CustomMesh':{'MeshURL':u,'DiffuseURL':u},'ContainedObjects':[{'Name':'Token'}]}],'States':{'2':{'Name':'Bag'}}}]}))
            before=p.read_bytes(); r=inspect_save(p)
            self.assertEqual(r['object_records'],4)
            self.assertEqual(r['object_locations'],{'top_level':1,'attached':1,'contained':1,'alternate_state':1})
            self.assertEqual(r['asset_categories'],{'model':1,'texture/image':1})
            self.assertEqual(r['asset_hosts'],{'example.com':2})
            self.assertEqual(r['repeated_references'],1)
            self.assertEqual(r['duplicate_urls'],{u:2})
            self.assertIn('normal reuse',format_report(r))
            self.assertEqual(before,p.read_bytes())
            out=subprocess.check_output([sys.executable,'app.py',str(p),'--json'])
            self.assertEqual(json.loads(out),r)
    def test_empty_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'save.json';p.write_text('{"ObjectStates":[]}')
            self.assertIn('Unique URLs: 0',format_report(inspect_save(p)))
    def test_bad_attached(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'save.json';p.write_text('{"ObjectStates":[{"ChildObjects":{}}]}')
            self.assertEqual(len(inspect_save(p)['issues']),1)
