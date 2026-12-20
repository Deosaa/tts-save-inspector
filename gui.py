"""Desktop interface; inspection stays in the read-only engine."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from inspector import inspect_save, format_report


def export_report(report, source, destination, kind):
    """Never replace any existing file, including another TTS save."""
    target = Path(destination)
    if target.resolve() == Path(source).resolve():
        raise ValueError('Cannot overwrite the inspected save.')
    if kind == 'json':
        content = json.dumps(report, indent=2, ensure_ascii=True)
    elif kind == 'txt':
        content = format_report(report, limit=len(report['duplicate_urls']))
    else:
        raise ValueError('Unknown report format.')
    with target.open('x', encoding='utf-8') as stream:
        stream.write(content + '\n')


class InspectorWindow:
    def __init__(self, root):
        self.root = root
        self.source = self.report = None
        root.title('TTS Save Inspector — v1.0.0')
        root.geometry('1000x650')
        root.minsize(650, 400)
        bar = ttk.Frame(root, padding=10)
        bar.pack(fill='x')
        ttk.Button(bar, text='Open save…', command=self.open_save).pack(side='left')
        self.buttons = []
        for kind in ('txt', 'json'):
            b = ttk.Button(bar, text=f'Export {kind.upper()}…', command=lambda k=kind: self.export(k), state='disabled')
            b.pack(side='left', padx=5)
            self.buttons.append(b)
        self.status = tk.StringVar(value='Choose a Tabletop Simulator JSON save.')
        ttk.Label(root, textvariable=self.status, wraplength=900, padding=10).pack(fill='x')
        tabs = ttk.Notebook(root)
        tabs.pack(fill='both', expand=True, padx=10, pady=5)
        self.tables = {}
        for name, columns, widths in [
            ('Summary', ('Metric','Value'), (330,150)),
            ('Objects', ('Group','Type / location','Count'), (120,300,90)),
            ('Assets', ('Group','Category / host','Count'), (120,420,90)),
            ('All URLs', ('References','Categories','URL'), (90,180,650)),
            ('Shared URLs', ('References','Categories','URL'), (90,180,650)),
            ('Warnings', ('Warning',), (850,))]:
            frame = ttk.Frame(tabs)
            tabs.add(frame, text=name)
            tree = ttk.Treeview(frame, columns=columns, show='headings')
            for col, width in zip(columns,widths):
                tree.heading(col,text=col)
                tree.column(col,width=width, minwidth=60, stretch=False)
            y = ttk.Scrollbar(frame, orient='vertical', command=tree.yview)
            x = ttk.Scrollbar(frame, orient='horizontal', command=tree.xview)
            tree.configure(yscrollcommand=y.set,xscrollcommand=x.set)
            tree.grid(row=0,column=0,sticky='nsew'); y.grid(row=0,column=1,sticky='ns'); x.grid(row=1,column=0,sticky='ew')
            frame.rowconfigure(0,weight=1); frame.columnconfigure(0,weight=1)
            self.tables[name] = tree
        ttk.Label(root,text='Offline inspection only. Shared URLs are normal reuse, not errors. Remote availability is not checked.',padding=10,wraplength=900).pack(fill='x')

    def open_save(self):
        path = filedialog.askopenfilename(filetypes=[('TTS JSON saves','*.json'),('All files','*')])
        if path:
            try:
                self.load(path)
            except (OSError, ValueError, RecursionError) as exc:
                messagebox.showerror('Inspection failed', str(exc), parent=self.root)

    def load(self, path):
        report = inspect_save(path)
        self.source, self.report = Path(path), report
        for tree in self.tables.values():
            tree.delete(*tree.get_children())
        def add(tab, *values):
            self.tables[tab].insert('', 'end', values=values)
        for label,key in [('Top-level entries','top_level_objects'),('Object records','object_records'),('Asset references','asset_references'),('Unique URLs','unique_assets'),('Repeated references','repeated_references')]:
            add('Summary',label,report[key])
        add('Summary','Shared URLs',len(report['duplicate_urls']))
        add('Summary','Warnings',len(report['issues']))
        for tab,group,key in [('Objects','Type','object_types'),('Objects','Location','object_locations'),('Assets','Category','asset_categories'),('Assets','Host','asset_hosts')]:
            for name,count in report[key].items():
                add(tab,group,name,count)
        for tab,key in [('All URLs','asset_urls'),('Shared URLs','duplicate_urls')]:
            for url,count in sorted(report[key].items(),key=lambda pair:(-pair[1],pair[0])):
                add(tab,count,', '.join(report['asset_url_categories'][url]),url)
        for issue in report['issues']:
            add('Warnings',issue)
        self.status.set(str(self.source))
        for b in self.buttons:
            b.configure(state='normal')

    def export(self, kind):
        if self.report is None:
            return
        path = filedialog.asksaveasfilename(defaultextension='.'+kind, initialfile=self.source.stem+'.report.'+kind, filetypes=[(kind.upper()+' report','*.'+kind)], confirmoverwrite=False)
        if path:
            try:
                export_report(self.report,self.source,path,kind)
            except (OSError,ValueError) as exc:
                messagebox.showerror('Export failed',str(exc),parent=self.root)
            else:
                messagebox.showinfo('Export complete',path,parent=self.root)


def launch():
    root = tk.Tk()
    InspectorWindow(root)
    root.mainloop()
    return 0
