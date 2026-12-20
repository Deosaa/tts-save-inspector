import json, tempfile, unittest, subprocess, sys, os
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from inspector import inspect_save, format_report
from gui import InspectorWindow, export_report
import tkinter as tk

class QA(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.p=Path(t.name)/'save.json'
    def write(self, data):
        self.p.write_text(json.dumps(data), encoding='utf-8'); return inspect_save(self.p)
    def test_invalid_json(self):
        for raw in ['','{','[]','null','{"ObjectStates":{}}','{"ObjectStates":[NaN]}','{"ObjectStates":[Infinity]}']:
            with self.subTest(raw=raw):
                self.p.write_text(raw)
                with self.assertRaises(ValueError): inspect_save(self.p)
    def test_invalid_encoding(self):
        self.p.write_bytes(b'\xff\xfe\x00')
        with self.assertRaises(ValueError): inspect_save(self.p)
    def test_bom_unicode(self):
        self.p.write_text('{"ObjectStates":[{"Name":"龍"}]}',encoding='utf-8-sig')
        self.assertEqual(inspect_save(self.p)['object_types'],{'龍':1})
    def test_nested_counts(self):
        u='https://example.org/a'; r=self.write({'ObjectStates':[{'Name':'Bag','ContainedObjects':[{'Name':'Model','MeshURL':u,'ChildObjects':[{'Name':'Token','ImageURL':u}],'States':{'2':{'Name':'Model','MeshURL':u}}}]},None]})
        self.assertEqual(r['object_records'],4); self.assertEqual(r['top_level_objects'],2); self.assertEqual(r['asset_urls'],{u:3}); self.assertEqual(len(r['issues']),1)
        self.assertEqual(r['object_locations'],dict(top_level=1,contained=1,attached=1,alternate_state=1))
    def test_urls(self):
        r=self.write({'ObjectStates':[{'MeshURL':'https://example.org:99999/a','ImageURL':'https://example.org:abc/a','NormalURL':'','DiffuseURL':None,'ColliderURL':'file:///x','AssetbundleURL':'https://example.org/b','ImageURLSecondary':'https://example.org/c'}]})
        self.assertEqual(len(r['issues']),3); self.assertEqual(r['asset_categories'],{'asset bundle':1,'texture/image':1})
    def test_large(self):
        n=20000; r=self.write({'ObjectStates':[{'Name':'Model','MeshURL':'https://example.org/a','DiffuseURL':f'https://example.org/{i}'} for i in range(n)]})
        self.assertEqual(r['object_records'],n); self.assertEqual(r['asset_references'],2*n); self.assertEqual(r['unique_assets'],n+1); self.assertEqual(r['repeated_references'],n-1)
    def test_cli_error(self):
        self.p.write_text('{'); r=subprocess.run([sys.executable,'app.py',str(self.p)],capture_output=True); self.assertEqual(r.returncode,1); self.assertIn(b'Inspection failed',r.stderr)
    def test_export_safety(self):
        r=self.write({'ObjectStates':[]}); before=self.p.read_bytes(); alias=self.p.with_name('alias.json'); os.link(self.p,alias)
        with self.assertRaises(FileExistsError): export_report(r,self.p,alias,'json')
        self.assertEqual(self.p.read_bytes(),before)
        dest=self.p.with_name('new.txt'); export_report(r,self.p,dest,'txt'); self.assertTrue(dest.read_text(encoding='utf-8').startswith('TTS Save Inspector — v1.0.0'))
        with self.assertRaises(FileExistsError): export_report(r,self.p,dest,'txt')
        with self.assertRaises(ValueError): export_report(r,self.p,self.p.with_name('invalid'),'csv')
    def test_gui_reload_and_dialogs(self):
        try: root=tk.Tk()
        except tk.TclError: self.skipTest('No display')
        self.addCleanup(root.destroy); root.withdraw(); ui=InspectorWindow(root)
        self.write({'ObjectStates':[{'Name':'A','MeshURL':'https://example.org/a'}]})
        with patch('gui.filedialog.askopenfilename',return_value=str(self.p)): ui.open_save()
        self.assertEqual(len(ui.tables['All URLs'].get_children()),1)
        dest=self.p.with_name('report.json')
        with patch('gui.filedialog.asksaveasfilename',return_value=str(dest)),patch('gui.messagebox.showinfo'): ui.export('json')
        self.assertEqual(json.loads(dest.read_text()),ui.report)
        with patch('gui.filedialog.asksaveasfilename',return_value=str(self.p)),patch('gui.messagebox.showerror') as err: ui.export('json'); err.assert_called_once()
        self.write({'ObjectStates':[]}); ui.load(self.p); self.assertEqual(len(ui.tables['All URLs'].get_children()),0)
        with patch('gui.filedialog.askopenfilename',return_value=''): ui.open_save()
        self.assertEqual(ui.report['object_records'],0)
