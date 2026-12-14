# Windows single-file packaging; retain the full build SDK for qsb.
from pathlib import Path
import sys
import os
root = Path(SPECPATH).resolve()
sys.path.insert(0, str(root/'packaging'))
from qml_policy import forbidden, COMPAT_DLLS, keep_translation, software_gl
profile = os.environ.get("ORFIX_BUILD_PROFILE", "slim2").lower()
if profile not in {"slim2", "ultra"}:
    raise ValueError("Unknown ORFix build profile: " + profile)

# Collect runtime resources only, not Python sources, caches, or shader compiler inputs.
datas = [(str(p), str(p.relative_to(root).parent))
         for directory in ('ui', 'engine/known_fixes', 'knowledge')
         for p in sorted((root/directory).rglob('*'))
         if p.is_file() and '__pycache__' not in p.parts and p.suffix.lower() not in {'.py', '.pyc', '.pyo', '.frag'}]
# The project-specific QtQml hook limits QML collection before dependency analysis.
# No recursive collection of the entire QtQuick tree in the spec.
a = Analysis([str(root/'main.py')], pathex=[str(root)], binaries=[], datas=datas,
    hookspath=[str(root/'packaging/hooks')],
    hiddenimports=['PySide6.QtCore','PySide6.QtGui','PySide6.QtWidgets','PySide6.QtQml','PySide6.QtQuick','PySide6.QtQuickControls2','PySide6.QtNetwork'],
    excludes=['PyQt5','PyQt6','PySide2','PySide6.QtWebEngineCore','PySide6.QtWebEngineWidgets','PySide6.QtWebEngineQuick','PySide6.QtWebView','PySide6.QtPdf','PySide6.QtPdfWidgets','PySide6.QtQuick3D','PySide6.QtCharts','PySide6.QtGraphs','PySide6.QtMultimedia','PySide6.QtMultimediaWidgets','PySide6.QtLocation','PySide6.QtPositioning','PySide6.QtDataVisualization','PySide6.Qt3DCore','PySide6.Qt3DRender','PySide6.Qt3DExtras','PySide6.Qt3DInput'], noarchive=False)
# Fail closed instead of silently deleting DLLs required by retained modules.
# Report the narrow compatibility exception separately; the archive audit uses
# the same policy. No Quick3D QML modules or full renderer are allowed.
for name, src, kind in a.binaries:
    if name.replace(chr(92), "/").rsplit("/", 1)[-1].casefold() in COMPAT_DLLS:
        print(f"ORFix retained native compatibility utility: {name}")
violations = sorted({name for name, src, kind in list(a.binaries)+list(a.datas) if forbidden(name)})
if violations:
    raise RuntimeError('Unexpected Qt components after dependency analysis:\n'+'\n'.join(violations))
# Translation files are data, not linked DLLs; they can be pruned after analysis.
a.datas = [entry for entry in a.datas if keep_translation(entry[0])]
if profile == 'ultra':
    # Qt loads this software OpenGL implementation dynamically. Never remove
    # an import-table dependency: check all retained Windows native binaries.
    import pefile
    imported = set()
    for name, src, kind in a.binaries:
        if software_gl(name) or not str(src).lower().endswith(('.dll', '.pyd', '.exe')):
            continue
        pe = pefile.PE(src, fast_load=True)
        try:
            pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT'], pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT']])
            for field in ('DIRECTORY_ENTRY_IMPORT', 'DIRECTORY_ENTRY_DELAY_IMPORT'):
                imported.update(x.dll.decode('ascii', errors='replace').lower() for x in getattr(pe, field, []))
        finally:
            pe.close()
    if 'opengl32sw.dll' in imported:
        raise RuntimeError('Software OpenGL is a native dependency; use standard slim2 profile.')
    a.binaries = [entry for entry in a.binaries if not software_gl(entry[0])]
    print('ORFix ultra: software OpenGL fallback omitted; GPU compatibility is reduced.')
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,a.binaries,a.datas,[],name='ORFixRepair_v5_1_2',debug=False,bootloader_ignore_signals=False,strip=False,upx=False,console=False,icon=str(root/'ui/assets/icon.ico'))
