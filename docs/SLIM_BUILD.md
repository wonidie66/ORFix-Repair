# V5.0.0 精简构建（候选）

基线：V5.0.0 Liquid Glass Hover Blue。仅修改 Windows 构建策略、构建脚本和新增打包测试；不修改 engine、knowledge、ui、main.py 或运行依赖。仍使用完整 PySide6 作为构建 SDK，确保 qsb 可用；最终 EXE 不需要安装 Python。没有使用 UPX，也没有删除 opengl32sw.dll。

## 使用

完整解压新 ZIP（或将精简构建补丁按原目录覆盖）。运行 Build.cmd；Python 3.13.7 x64 已支持。Build.ps1 继续执行 qsb 编译、pytest、源码 QML smoke、PyInstaller、冻结程序 smoke，并额外检查 Analysis TOC 和 EXE 实际内部归档。输出 build/bin/ORFixRepair_v5_0_0.exe。新报告 build/exe_size_report.txt；含实际字节数和完整组件列表、禁止组件检查结果。保留原版 EXE 备份，不要将失败构建留下的旧 EXE 当作新产物。

## 原因与决策

用户提供的实际归档报告显示 Qt6WebEngineCore.dll 单项 79.39 MiB。原 spec 手工递归 QtQuick/QtQml，且 PyInstaller 自带 QtQml hook 收集整套 QML，插件 DLL 间接依赖绕过 Python excludes。精简版在依赖分析之前通过项目 QtQml hook 收集实际使用的 QtQml/QtQuick/QtCore 和有限 Qt.labs 模块；保留 Controls（含各 style）、Layouts、Window、Templates、Dialogs、Effects 等原有控件依赖，排除 WebEngine、Quick3D、VirtualKeyboard、Multimedia、Graphs 等不相关模块。QtGui hook 排除 PDF imageformats 插件 qpdf.dll；保留其他正常 QtGui 依赖。若 Analysis 仍发现禁止组件，停止构建，不强行移除依赖导致崩溃。归档检查再次确认。保留 GPU 兼容 DLL、QtWidgets 原生文件夹选择器、QSB 和所有 UI 资源。

## 验收

本地 Python 测试 201 passed, 1 skipped（PySide6 不在当前环境）；含旧黄金样本 182 项、真实爱可菲/伊涅芙两个流程及新增构建策略测试。spec 语法检查通过。尚无实际 Windows 构建、实际 QML GPU 渲染或精简后 EXE 大小；估算不是实测。构建后需要确认界面、文件夹选择、双语、日志折叠、蓝色 hover 与指针高光、普通修复和回滚。当前 smoke 使用软件渲染，不能证明 GPU Shader 效果正常。

参考：PyInstaller QtQml hook https://github.com/pyinstaller/pyinstaller/blob/develop/PyInstaller/hooks/hook-PySide6.QtQml.py ；QtGui hook https://github.com/pyinstaller/pyinstaller/blob/develop/PyInstaller/hooks/hook-PySide6.QtGui.py ；全量 QML 收集问题 https://github.com/pyinstaller/pyinstaller/issues/6447 ；qpdf 依赖 https://github.com/pyinstaller/pyinstaller/issues/6924 。

## 2026-11-28 Qt 6.12 间接依赖修正
用户的日志确认 QSB 编译成功、199 项测试通过，依赖分析后审计因 Quick3DUtils、VirtualKeyboard 与 qtvirtualkeyboardplugin 三项终止。WebEngine 等未出现在拒绝清单。此次从 QtGui/QtQml hook 过滤虚拟键盘插件根，保留正常 Windows 输入法；仅放行 Qt6Quick3DUtils.dll 这一工具库，继续拒绝完整 3D 及 QML 3D 模块。没有删除分析后的依赖，也未关闭审计。Qt6Quick3DUtils 的实际引入链尚需 Windows 构建数据确认。源码加载时的 backend null 警告可能出自退出清理，尚未独立确认；本次不修改 UI。

本次本地回归：202 passed, 1 skipped（Qt 环境缺失），两份真实 Mod 回归通过。Windows 构建和 EXE 大小仍待用户验证。
