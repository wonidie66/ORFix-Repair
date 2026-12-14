from pathlib import Path
import importlib.util

p=Path(__file__).resolve().parents[1]/'packaging/qml_policy.py'
spec=importlib.util.spec_from_file_location('orfix_qml_policy',p)
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


def test_preserve_core_imports():
    for path in ['QtQml/Models/qmldir','QtQuick/Controls/Basic/Button.qml','QtQuick/Layouts/qmldir','QtQuick/Templates/qtquicktemplates2plugin.dll','QtQuick/Effects/qmldir','QtQuick/Window/qmldir','QtQuick/Controls/impl/qmldir','QtCore/qmldir','Qt/labs/qmlmodels/qmldir']:
        assert mod.keep_qml(path),path
        assert not mod.forbidden('PySide6/qml/'+path),path
    for path in ['PySide6/opengl32sw.dll','PySide6/Qt6ShaderTools.dll','PySide6/plugins/platforms/qwindows.dll','PySide6/Qt6Quick.dll','PySide6/Qt6QuickControls2Basic.dll','ui/shaders/liquidglass.frag.qsb']:
        assert not mod.forbidden(path),path


def test_exclude_unrelated_modules():
    for path in ['QtWebEngine/qmldir','QtQuick3D/qmldir','QtQuick/Pdf/qmldir','QtQuick/VirtualKeyboard/Plugins/Pinyin/qtvkbpinyinplugin.dll','QtMultimedia/qmldir','QtQuick/Scene3D/qmldir','QtGraphs/qmldir']:
        assert not mod.keep_qml(path),path
        assert mod.forbidden('PySide6/qml/'+path),path
    for path in ['PySide6\\Qt6WebEngineCore.dll','PySide6/Qt6Pdf.dll','PySide6/plugins/imageformats/qpdf.dll','PySide6/Qt6Quick3DPhysics.dll','PySide6/Qt63DRender.dll','PySide6/Qt6Graphs.dll','PySide6/Qt6Multimedia.dll','PySide6/Qt6Location.dll']:
        assert mod.forbidden(path),path


def test_qt_612_indirect_dependencies():
    assert not mod.forbidden(r'PySide6\Qt6Quick3DUtils.dll')
    assert mod.forbidden(r'PySide6\Qt6Quick3D.dll')
    assert mod.forbidden(r'PySide6\qml\QtQuick3D\Qt6Quick3DUtils.dll')
    assert mod.forbidden(r'PySide6\Qt6VirtualKeyboard.dll')
    assert mod.forbidden(r'PySide6\plugins\platforminputcontexts\qtvirtualkeyboardplugin.dll')
    assert not mod.keep_hook_binary(r'C:\Qt\plugins\platforminputcontexts\qtvirtualkeyboardplugin.dll','PySide6/plugins/platforminputcontexts')
    assert not mod.keep_hook_binary(r'C:\Qt\plugins\imageformats\qpdf.dll','PySide6/plugins/imageformats')
    assert mod.keep_hook_binary(r'C:\Qt\plugins\platforminputcontexts\qwindowsinputcontextplugin.dll','PySide6/plugins/platforminputcontexts')
    assert mod.keep_hook_binary(r'C:\Qt\plugins\platforms\qwindows.dll','PySide6/plugins/platforms')


def test_second_stage_qml_and_plugins():
    for style in ['Imagine','Material','FluentWinUI3','Windows','Fusion','Universal','Native','designer']:
        path = f'QtQuick/Controls/{style}/qmldir'
        assert not mod.keep_qml(path)
        assert mod.forbidden('PySide6/qml/'+path)
    for path in ['QtQuick/Dialogs/qmldir','QtQuick/NativeStyle/qmldir','QtQml/DesignSupport/qmldir','QtQuick/LocalStorage/qmldir','Qt/labs/platform/qmldir']:
        assert not mod.keep_qml(path), path
    for name in ['qmldbg_quick3dprofiler.dll','qmldbg_preview.dll']:
        assert not mod.keep_hook_binary('C:/Qt/plugins/qmltooling/'+name, 'PySide6/plugins/qmltooling')
        assert mod.forbidden('PySide6/plugins/qmltooling/'+name)
    # Do not reject a native DLL if dependency analysis needs it.
    assert not mod.forbidden('PySide6/Qt6QuickControls2Imagine.dll')
    assert not mod.forbidden('PySide6/Qt6QuickDialogs2QuickImpl.dll')


def test_translation_and_software_gl_policy():
    for name in ['qtbase_zh_CN.qm','qtbase_zh_TW.qm','qt_en.qm','qtdeclarative_zh_CN.qm']:
        assert mod.keep_translation('PySide6/translations/'+name)
    for name in ['qtbase_pt_BR.qm','qtbase_de.qm','qt_help_fr.qm']:
        assert not mod.keep_translation('PySide6/translations/'+name)
    assert mod.keep_translation('ui/assets/logo.png')
    assert mod.software_gl(r'PySide6\opengl32sw.dll')
    assert not mod.software_gl(r'PySide6\Qt6OpenGL.dll')
