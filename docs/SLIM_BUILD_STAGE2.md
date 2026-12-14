# V5.0.0 第二阶段精简构建（实验候选）

基线：用户已成功构建的 Qt612 Fixed Source，58.58 MiB（61,427,906 字节），1,918 个归档条目。新构建不覆盖其 build/bin 目录。

## 构建
- 双击 Build.cmd：标准第二轮精简，输出 build/bin-slim2/ORFixRepair_v5_0_0.exe。
- 双击 Build_Ultra.cmd：可选极致精简，输出 build/bin-ultra/ORFixRepair_v5_0_0.exe。
- 无需删除 .venv；两种构建均保留 qsb 编译、pytest、源码与冻结 QML smoke、组件审计。独立报告 build/exe_size_report_slim2.txt 或 build/exe_size_report_ultra.txt。
- 旧 EXE 请保留。新包在普通玩家干净 Windows 环境下尚未验收；先验证启动、鼠标玻璃效果、文件夹选择器、中英切换、日志展开、预览/修复/回滚/Face Fix，才考虑发布。

## 策略
- 只裁剪未用的 QML 样式根（Basic、Controls/impl、Templates 保留）、QML Dialogs（实际是 QtWidgets QFileDialog）、部分未用 QML 工具/模块。保留 Qt Quick Effects、基础 QML、平台、图片和 IME 插件。
- 排除 QML 调试插件根，避免其引入额外 native DLL。保持既有 WebEngine/PDF/3D/虚拟键盘硬审计和 Quick3DUtils 特例。对其他 DLL 不做盲删；依赖分析需要时保留。
- Qt 翻译资源仅保留中英文（包括 zh_TW）；本程序中英字符串不依赖该翻译包。移除重复源码/缓存及 .frag 编译输入；保留运行时 QSB、知识库、专项 INI、图片资源。
- ultra 仅额外移除动态加载的软件 OpenGL opengl32sw.dll；检查 PE 普通及延迟导入表，发现显式依赖则拒绝构建。不能保证动态运行时不需要它。旧驱动、虚拟机、远程桌面可能受影响。标准版不移除。
- 不用 UPX，不改业务源码、规则、QML、Shader 或运行时依赖版本。

## 验证与体积边界
已在 Linux 环境运行 204 passed / 1 skipped（无 PySide6），包含两份私有真实 Mod 回归及新增策略测试。Windows PyInstaller 6.22.3 / Qt 6.12.0 实际构建、图形兼容性和最终体积仍待本机验证。Smoke 使用 offscreen/software，不证明 GPU Shader 真实渲染。旧报告四舍五入至 0.01 MiB，直接归类估算有误差，间接依赖留存取决于实际 Qt 版本。

参考：Qt Quick Controls Styles: https://doc.qt.io/qt-6/qtquickcontrols-styles.html ; Qt Windows graphics: https://doc.qt.io/qt-6.12/windows-graphics.html ; PyInstaller QML collection issue: https://github.com/pyinstaller/pyinstaller/issues/6447
