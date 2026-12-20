import json
import tempfile
import unittest
from pathlib import Path
from inspector import inspect_save
from gui import export_report, InspectorWindow
import tkinter as tk

class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name)/'save.json'
        self.source.write_text('{"ObjectStates": []}',encoding='utf-8')
        self.report = inspect_save(self.source)
    def test_json(self):
        p = self.source.with_name('report.json')
        export_report(self.report,self.source,p,'json')
        self.assertEqual(json.loads(p.read_text()),self.report)
    def test_txt(self):
        p = self.source.with_name('report.txt')
        export_report(self.report,self.source,p,'txt')
        self.assertIn('Object records: 0',p.read_text())
    def test_source_protected(self):
        before = self.source.read_bytes()
        with self.assertRaises(ValueError):
            export_report(self.report,self.source,self.source,'json')
        self.assertEqual(before,self.source.read_bytes())
    def test_existing_protected(self):
        p = self.source.with_name('other.json'); p.write_text('original')
        with self.assertRaises(FileExistsError):
            export_report(self.report,self.source,p,'json')
        self.assertEqual(p.read_text(),'original')
    def test_gui_load(self):
        try: root = tk.Tk()
        except tk.TclError: self.skipTest('No display')
        self.addCleanup(root.destroy)
        root.withdraw(); ui = InspectorWindow(root)
        self.assertEqual(str(ui.buttons[0]['state']),'disabled')
        ui.load(self.source); root.update_idletasks()
        self.assertEqual(len(ui.tables['Summary'].get_children()),7)
        self.assertEqual(str(ui.buttons[0]['state']),'normal')
        with self.assertRaises(ValueError):
            p = self.source.with_name('bad.json'); p.write_text('{}'); ui.load(p)
        self.assertEqual(ui.source,self.source)
