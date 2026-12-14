# ORFix Repair V5.1.2 — 角色识别与 Hash 只读保护

本工程从 V4.2.1 第一阶段 Go 源码迁移正常修复、独立面部确认、预览、回滚及已验证专项规则。正式运行时不使用 Go、Wails、HTML、React、WebView2 或本地 HTTP 服务。Python 核心可独立于 Qt 执行，GUI 为 PySide6 + 原生 QML。

**V5.1.1：以正式 V5.0.0 源码为基线，不合并 V5.1.0。新增 SAFE-002，仅保护增强材质规则的跨调用链写入候选。详见 `docs/V5.1.1_SAFE-002.md`。**

**交付状态：V5.1.2 正式发布基线（2026-12-14）。** 发布采用维护者上传的 Windows x64 EXE；当前环境复验 Python 核心 267 通过、3 跳过，静态核对内嵌数据库及 QML 一致，未执行 Windows EXE 或游戏内全量验收。Qt 界面按 V4.2.0 的原布局、尺寸、图标与插画实现，但玻璃效果改用原生渐变与高光，未进行像素级/实机视觉比对。

## Windows 运行与构建

1. 安装 64 位 Python 3.11 或 3.12（脚本也接受 3.13）。首次安装依赖需要网络。建议从 https://www.python.org/downloads/windows/ 获取。
2. 完整解压源码。双击 `Run.cmd` 即可创建本地 `.venv`、安装 PySide6 并运行源码 GUI。也可以直接执行 `python -m pip install -r requirements.txt` 后 `python main.py`。
3. 双击 `Build.cmd` 或在 PowerShell 运行 `./Build.ps1`。脚本安装依赖、运行 pytest、检查 QML 源码加载、用 PyInstaller 打包单 EXE，再检查打包后的 QML 加载。
4. 成功产物为 `build/bin-slim2/ORFixRepair_v5_1_2.exe`。日志保存在 `build/logs`，实际安装的依赖版本保存在 `build/requirements-lock-built.txt`，构建输出会显示 SHA-256。
5. 如果构建或冻结程序的烟雾测试失败，脚本返回非零退出码，不得将生成的文件当作已验收正式版。已生成的旧产物可能仍存在，请结合当次日志及 smoke JSON 判断。

运行打包后的 EXE 不需要单独安装 Python；仍需受支持的 Windows x64 系统和 Qt 所需系统 DLL。单文件启动会先解包内部运行环境到临时目录，不是网页。

## 无 Qt 核心验证（当前可直接运行）

Python 3.11+，无需第三方库：

```powershell
python main.py preview "D:\Mods\Test"
python main.py normal "D:\Mods\Test"
# 只有在游戏中确认面部异常后才执行；--merge-latest 仅用于同一正常修复会话。
python main.py face "D:\Mods\Test" --confirm-face --merge-latest
python main.py rollback "D:\Mods\Test"
```

如果正常阶段没有实际修改或最新 manifest 属于更早的会话，**不要**使用 `--merge-latest`。桌面界面自动持有本会话正常阶段记录，不依赖手工猜测。请在 Mod 副本上测试；预览只写诊断报告，不改 INI/DDS/模型。

## 日志与规则

- 界面：简洁双语摘要。路径、Hash、区块名不翻译；未知中文诊断保留在原始详细报告，英文界面提示查日志。
- `ORFixRepair_<time>_<phase>.log`：详细 TXT 日志（扩展名 .log），包括规则编号、定位、判断依据、原理、候选差异、保护范围、证据边界、执行状态和备份路径。
- 同名 `.json`：结构化诊断数据。候选、已写入、跳过、后续规则命中分开记录。无修改不等于游戏已经正常。
- `ORFixRepair_latest_rollback.json`：兼容 V4 的 format=1 manifest；V5 路径和冲突检查更严格。回滚整批预检，任一文件 Hash/路径不符则整批保留，防止联动资源部分恢复。

## 开发者入口

`engine/parser.py` 共享行号、Section、Resource 和调用图；`controlflow.py` 有限分支域和互斥/绘制分析；`rules/material.py` 普通/增强/TexFx，`rules/complex.py` V4.2.1 复杂/动态规则；`rules/face.py` 面部；`rules/recipe.py` 精确材质配方（须通过资格与 Hash 只读保护）；`tests/legacy_migration.py` 仅供历史对照，未进入运行引擎；`service.py` 统一计划和流程；`transaction.py` 写入/回滚；`diagnostics.py` 统一诊断；`ui` 为原生 QML。不要让规则直接写入文件。

`knowledge/rules.json` 与 `docs/修复原理与维护.md` 是规则证据档案。增加规则必须添加正例、反例、预期输出及验证边界。`docs/FrameAnalysis_研发路线.md` 明确独立高级诊断的下一阶段计划；V18 实验代码未合并。

## 测试

安装 pytest 后 `python -m pytest -q`。182 个去重的 Go 黄金输出数据来自旧版 synthetic tests，不包含用户真实 Mod。若有原始私有样本，将 `ORFIX_V421_REAL_INI` 与 `ORFIX_V421_INEFFA` 分别指向原始 INI 完整路径（同目录需含对应资源），可运行两项完整实样本测试。无样本时明确跳过；没有 Qt 时界面测试明确跳过。当前结果见 `docs/V5.1.2_TEST_REPORT.txt`；`docs/TEST_REPORT.txt` 为历史记录。

重要限制：当前新引擎保留历史材质规则算法并在现有黄金样本上对照，V5.1.2 停用历史 Hash/Blend 迁移，不能声称所有未见过的 Mod 均安全或修好；静态语义不等于运行时 Shader 语义。实验性 TexFx 拆分（旧版无公开 GUI 入口）未迁移为自动规则。V4.3.0/V18 跨场景透明算法也未合并。禁止未知 include/ShaderRegex/重复区块等复杂配置自动修改，文件路径检查更严格，部分行为比旧版保守。详见技术手册。


## V5.0.0 银白 Liquid Glass 界面实验

直接运行 `python main.py`（已有 Python 3.13.7 和 PySide6 即可）；首次尝试使用已安装的 Qt qsb 编译 GLSL。若编译失败自动降级，不影响修复功能。若 GPU 界面显示异常，使用 `python main.py --safe-ui`。构建 EXE 前须成功生成 QSB；可通过 `python -m ui.shader_build --required` 单独检查编译。详细见 `docs/Liquid_Glass_界面说明.md`。

## V5.1.2 Hash 只读正式版

基于 V5.1.1 UTF-8 修正版，新增前置角色资格审查 SAFE-003、Hash 不变硬保护 SAFE-004 与 GitHub JSON 数据更新机制。Hash 仅用于身份匹配，不修改游戏 Hash，不执行骨骼迁移。数据库 Revision 2 已上线，覆盖范围及第三方再发布许可仍待补充核实。详见 `docs/V5.1.2_Character_Database.md`。Windows 构建仍使用 `Build.cmd`，目标 `build/bin-slim2/ORFixRepair_v5_1_2.exe`。
