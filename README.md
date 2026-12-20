# Tabletop Simulator Save Inspector

A free, offline desktop utility for inspecting Tabletop Simulator JSON saves without modifying them.

## Features

- Count objects, including attached objects, contained objects and alternate states.
- Categorize models, textures, colliders and other detected asset references.
- Browse all asset URLs, shared references and structural warnings.
- Export TXT and JSON reports to new files.
- Inspect saves offline without uploading data or executing embedded scripts.

## Windows download

Download `TTSSaveInspector-Windows.zip` and `SHA256SUMS.txt` from the GitHub release assets when published. Verify the ZIP in PowerShell from the download folder:

```powershell
(Get-FileHash .\TTSSaveInspector-Windows.zip -Algorithm SHA256).Hash
Get-Content .\SHA256SUMS.txt
```

Compare the hashes (case-insensitive). A checksum verifies consistency, not safety. Extract the ZIP and launch `TTSSaveInspector.exe` inside the extracted folder. Keep `_internal` alongside the executable. No separate Python installation is required. The executable is unsigned; keep browser and Windows security protections enabled. If blocked, use the source alternative below rather than bypassing protections.

## Run from source

Python 3.12 or 3.13 with Tkinter is recommended. No third-party runtime packages are needed.

```powershell
python app.py
python app.py "C:\path\to\save.json"
python app.py "C:\path\to\save.json" --json
python -m unittest discover -v
```

Open a save using the toolbar. Browse Summary, Objects, Assets, All URLs, Shared URLs and Warnings. Export reports using a new filename; existing files are never overwritten. The TXT export includes all shared URLs; JSON includes all detected URLs. The portable executable is GUI-only; use source for CLI access.

## Limitations

Shared URLs are normal reuse, not errors. Alternate states are records, not simultaneously present pieces. Empty optional URLs are ignored. Non-HTTP references may be legitimate local assets. Detection uses object field names ending in URL or URLSecondary; global save-level assets, scripts and arbitrary strings are not scanned. No remote availability checks are performed. Large saves may temporarily block the GUI and require substantial memory.

## Build from source (Windows)

```powershell
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean --onedir --noupx --windowed --name TTSSaveInspector gui_entry.py
```

The application is in `dist/TTSSaveInspector`. GitHub Actions also provides a manually triggered Windows release build that runs tests, checks startup and creates a ZIP and checksum artifact. Publish those two inner files as release assets after manual verification.

## License

MIT. Bug reports and suggestions are welcome through GitHub Issues. Independent utility; not affiliated with Tabletop Simulator or its developers.
