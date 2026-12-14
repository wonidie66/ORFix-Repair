"""Preserve Qt dependency discovery, omit unused QML debugger plugin roots."""
import sys
from pathlib import Path
from PyInstaller.utils.hooks.qt import add_qt6_dependencies
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from qml_policy import keep_hook_binary
finally:
    sys.path.pop(0)
hiddenimports, binaries, datas = add_qt6_dependencies(__file__)
binaries = [(src, dest) for src, dest in binaries if keep_hook_binary(src, dest)]
hiddenimports += ['PySide6.QtQuick']
