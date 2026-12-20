import json
import tempfile
import unittest
from pathlib import Path
from inspector import inspect_save

class InspectorTests(unittest.TestCase):
    def run_save(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'save.json'
            p.write_text(json.dumps(data), encoding='utf-8-sig')
            before = p.read_bytes()
            result = inspect_save(p)
            self.assertEqual(before, p.read_bytes())
            return result
    def test_empty(self):
        self.assertEqual(self.run_save({'ObjectStates': []})['object_records'], 0)
    def test_nested_and_states(self):
        r = self.run_save({'ObjectStates':[{'Name':'Bag','ContainedObjects':[{'Name':'Custom_Model'}],'States':{'2':{'Name':'Bag'}}}]})
        self.assertEqual(r['object_records'], 3)
        self.assertEqual(r['object_types'], {'Bag':2,'Custom_Model':1})
    def test_duplicates(self):
        u='https://example.com/model.obj'
        r=self.run_save({'ObjectStates':[{'CustomMesh':{'MeshURL':u,'DiffuseURL':u}}]})
        self.assertEqual(r['duplicate_urls'], {u:2})
    def test_optional_empty(self):
        self.assertEqual(self.run_save({'ObjectStates':[{'CustomMesh':{'DiffuseURL':''}}]})['issues'], [])
    def test_bad_url(self):
        self.assertEqual(len(self.run_save({'ObjectStates':[{'MeshURL':'https://[bad'}]})['issues']),1)
    def test_non_http(self):
        self.assertEqual(len(self.run_save({'ObjectStates':[{'MeshURL':'file:///local.obj'}]})['issues']),1)
    def test_bad_root(self):
        with self.assertRaises(ValueError): self.run_save({'ObjectStates':{}})
    def test_bad_object(self):
        self.assertEqual(len(self.run_save({'ObjectStates':[None]})['issues']),1)
    def test_bad_container(self):
        self.assertEqual(len(self.run_save({'ObjectStates':[{'States':[]} ]})['issues']),1)
    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.json'; p.write_text('{')
            with self.assertRaises(json.JSONDecodeError): inspect_save(p)
    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError): inspect_save(Path(tmp)/'missing.json')
