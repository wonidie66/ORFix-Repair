"""Retain QtGui dependencies except optional PDF and virtual keyboard plugins."""
import sys
from pathlib import Path
from PyInstaller.utils.hooks.qt import add_qt6_dependencies

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from qml_policy import keep_hook_binary
finally:
    sys.path.pop(0)

hiddenimports, binaries, datas = add_qt6_dependencies(__file__)
# Exclude optional plugin roots, not their DLLs after native dependency analysis.
# QtGui's platforminputcontexts group can pull in Qt6VirtualKeyboard.dll.
removed = [(source, dest) for source, dest in binaries if not keep_hook_binary(source, dest)]
binaries = [(source, dest) for source, dest in binaries if keep_hook_binary(source, dest)]
for source, _ in removed:
    print(f'ORFix skipped optional QtGui plugin: {source}')
