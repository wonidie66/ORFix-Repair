"""Build-only selection policy for ORFix's current Qt Quick imports.
Keep Basic controls, base QML stack, layouts and 2D effects.
Native QFileDialog is provided by QtWidgets, not QtQuick.Dialogs.
Do not collect unrelated QML modules just because the full Qt SDK is installed.
"""
from pathlib import PurePosixPath

ROOTS = frozenset({'qtqml', 'qtqml.2', 'qtquick', 'qtquick.2', 'qtcore'})
QUICK_UNUSED = frozenset({'virtualkeyboard', 'scene2d', 'scene3d', 'pdf', 'particles', 'particles.2', 'studio', 'timeline', 'tooling', 'dialogs', 'nativestyle', 'localstorage'})
LABS_KEEP = frozenset({'qmlmodels', 'settings', 'folderlistmodel'})
CONTROL_STYLES_UNUSED = frozenset({'imagine', 'material', 'fusion', 'universal', 'fluentwinui3', 'windows', 'native', 'designer', 'macos', 'ios'})
QML_UNUSED = frozenset({'designsupport', 'statemachine', 'xmllistmodel'})
# Qt 6.12 can pull this small utility library through retained Qt modules.
# It is NOT a QML 3D renderer. Permit only this exact DLL, not the 3D family.
COMPAT_DLLS = frozenset({'qt6quick3dutils.dll'})
OPTIONAL_PLUGIN_PREFIXES = ('qtvirtualkeyboard', 'qtvkb')

# Only exclude clearly unrelated Qt families, not the graphics fallback, network,
# shader runtime, or platform plugins. A dependency violation stops the build.
FORBIDDEN_PREFIXES = ('qt6webengine', 'qtwebengine', 'qt6webview', 'qtwebview', 'qt6pdf', 'qt6quick3d', 'qt63d', 'qt6graphs', 'qt6charts', 'qt6datavisualization', 'qt6multimedia', 'qt6spatialaudio', 'qt6location', 'qt6positioning', 'qt6virtualkeyboard', 'qtvirtualkeyboard', 'qtvkb')


def parts(value):
    return tuple(x.casefold() for x in PurePosixPath(str(value).replace('\\', '/')).parts)


def keep_qml(relative):
    p = parts(relative)
    if not p:
        return False
    if len(p) == 1 and '.' in p[0] and p[0] not in ROOTS:
        return p[0] in {'builtins.qmltypes', 'jsroot.qmltypes'}
    if p[0] in ROOTS:
        if p[0] in {'qtquick', 'qtquick.2'} and len(p) > 1 and p[1] in QUICK_UNUSED:
            return False
        if p[0] in {'qtquick', 'qtquick.2'} and len(p) > 2 and p[1] == 'controls' and p[2] in CONTROL_STYLES_UNUSED:
            return False
        if p[0] in {'qtqml', 'qtqml.2'} and len(p) > 1 and p[1] in QML_UNUSED:
            return False
        if 'designer' in p or 'designhelpers' in p:
            return False
        return True
    return len(p) >= 3 and p[:2] == ('qt', 'labs') and p[2] in LABS_KEEP


def forbidden(name):
    p = parts(name)
    if not p:
        return False
    base = p[-1]
    if base in COMPAT_DLLS and 'qml' not in p:
        return False
    if base in {'qpdf.dll', 'qpdfd.dll'} or base.startswith(FORBIDDEN_PREFIXES):
        return True
    if 'qml' in p:
        idx = p.index('qml')
        if idx + 1 < len(p) and not keep_qml('/'.join(p[idx + 1:])):
            return True
    if 'plugins' in p and ('qmltooling' in p or base.startswith('qmldbg_')):
        return True
    return any(x.startswith(('qtwebengine_', 'qtwebengineprocess')) for x in p)


def keep_hook_binary(source, destination):
    """Filter optional plugin roots before PyInstaller walks native imports.

    Preserve Windows IME, platform and image plugins other than explicitly
    rejected virtual-keyboard / PDF plugins. Never drop a required DLL here.
    """
    p = parts(source)
    base = p[-1] if p else ''
    return not (base in {'qpdf.dll', 'qpdfd.dll'} or
                base.startswith(OPTIONAL_PLUGIN_PREFIXES) or
                'qmltooling' in p or base.startswith('qmldbg_'))


def keep_translation(name):
    p = parts(name)
    if not p or 'translations' not in p or not p[-1].endswith('.qm'):
        return True
    # Application strings are handled by its own bilingual controller.
    # Keep Qt translations for Chinese/English only; retain non-Qt data.
    base = p[-1]
    if not base.startswith(('qt_', 'qtbase_', 'qtdeclarative_', 'qt_help_')):
        return True
    return base.endswith(('_en.qm', '_zh_cn.qm', '_zh_tw.qm'))


def software_gl(name):
    p = parts(name)
    return bool(p and p[-1] == 'opengl32sw.dll')
