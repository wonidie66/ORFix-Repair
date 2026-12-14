"""Project-specific override of the QtQml collection hook.
The Qt dependency helper is retained; QML plugin roots are deliberately limited.
"""
import sys
from pathlib import Path
from PyInstaller.utils.hooks.qt import add_qt6_dependencies, pyside6_library_info

# The build-only policy is adjacent to the hooks directory, not a runtime import.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from qml_policy import keep_qml, forbidden, keep_hook_binary
finally:
    sys.path.pop(0)

hiddenimports, binaries, datas = add_qt6_dependencies(__file__)
binaries = [(src, dest) for src, dest in binaries if keep_hook_binary(src, dest)]
location = pyside6_library_info.location
qmlroot = Path(location.get('QmlImportsPath') or location['Qml2ImportsPath']).resolve()
qml_dest = Path(pyside6_library_info.qt_rel_dir) / 'qml'
if not qmlroot.is_dir():
    raise RuntimeError(f'QML root not found: {qmlroot}')
# Collect only our chosen roots/subtrees. Do not call collect_qtqml_files(),
# which traverses all installed modules and follows unused plugin DLL dependencies.
for f in sorted(qmlroot.rglob('*')):
    if not f.is_file():
        continue
    rel = f.relative_to(qmlroot)
    if not keep_qml(rel) or forbidden(qml_dest / rel):
        continue
    if any(x in {'objects-debug', 'objects-relwithdebinfo'} for x in str(rel).lower().replace('\\','/').split('/')):
        continue
    if f.suffix.lower() in {'.pdb', '.lib', '.exp', '.obj', '.a', '.prl'}:
        continue
    dest = str(qml_dest / rel.parent)
    (binaries if f.suffix.lower() == '.dll' else datas).append((str(f), dest))
print(f'ORFix selective QML collection: {qmlroot}')
