# V5.0.0 Liquid Glass 界面实验

仅修改 UI、桌面启动入口、Shader 构建步骤及相关资源。engine/、knowledge/、历史测试与控制器保持不变。

- 原生 Qt Quick / QML；保留 830×570 布局、原 Logo、三个入口、Face Fix 确认、双语与日志。状态插画转换为灰度副本；不改原资产。
- 中性银白底图为新生成的应用内部背景。`ShaderEffectSource` 只采样该底图，不采样整个桌面，也不递归捕获自己。
- 自编 GLSL 片元着色器用圆角矩形 SDF、边缘法线、位移采样、五点轻度模糊、定向边缘高光和鼠标高光实现光学近似。该效果不是 Apple 原生 Liquid Glass API。
- 按钮有原生 Qt 键盘焦点、悬停、按压缩放；日志保持稳定、无折射的高对比背景。
- `python main.py` 自动调用本机 PySide6/Qt 的 qsb 工具生成 `.qsb`，不联网下载额外库。如果工具不可用，则使用同一布局的银白渐变玻璃降级界面。`python main.py --safe-ui` 可强制关闭光学 Shader。
- `Build.cmd` 在打包前执行 `python -m ui.shader_build --required`，确保真实 `.qsb` 产物存在，否则不产生冒充光学版的 EXE。现有 spec 已收集整个 ui/ 目录。
- 如编译器不在 PySide6 内或 PATH 上，可设置 ORFIX_QSB 为本机 Qt SDK 中 qsb.exe 完整路径。

## 参考资料（独立实现，未复制第三方源码）

- Qt-liquid-glass-widgets: https://github.com/OliverZhaohaibin/Qt-liquid-glass-widgets （MIT；README 提供 Qt Quick 玻璃材质设计参考，未直接集成。）
- Qt ShaderEffectSource: https://doc.qt.io/qt-6/qml-qtquick-shadereffectsource.html
- Qt ShaderEffect: https://doc.qt.io/qt-6/qml-qtquick-shadereffect.html
- Qt QSB: https://doc.qt.io/qt-6/qtshadertools-qsb.html
- PySide6 qsb: https://doc.qt.io/qtforpython-6/tools/pyside6-qsb.html

## 当前验证边界

Linux 环境缺少 PySide6 和 qsb，无法现场编译 QSB、启动 QML、验证 GPU 渲染或构建 Windows EXE；没有预编译的 QSB 附带在本源码中。需在 Windows Python 3.13.7 环境实际启动验证。软件后端 smoke test 只能验证 QML 的降级路径；光学路径还需在正常启动时检查实际显示。现有核心回归测试继续运行。
