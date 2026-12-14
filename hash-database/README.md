# ORFix Repair Hash Database — 维护目录

本目录位于 `wonidie66/ORFix-Repair` 的 `main` 分支 `hash-database/` 下，为 V5.1.2 客户端的数据更新端点。第三方来源数据的再发布许可尚未核实；保留原始来源和 provenance 说明，不代表获得授权。仅向 ORFix Repair 提供角色身份证据；不会修改 MOD 中的 Hash 或模型缓冲区。当前 revision=2。

## 日常维护

1. 备份 `database.json`，从经核实的角色正常 INI 提取资源 Hash，确定真实游戏替换目标、角色/皮肤归属及类型。`hash,category,object,role` 为 CSV 表头。
2. 使用 `python maintain_database.py append database.json additions.csv --source "来源+核验过程"` 自动追加、去重、增加 revision 并重算 digest。
3. `python maintain_database.py validate database.json` 检查后，提交新的 `database.json` 到 GitHub。不要覆盖同一个 revision；需要恢复旧数据时发布更高 revision 的已核验数据。
4. 工具启动后最多每日检查一次，离线使用内嵌/缓存数据，不要求重新打包。立即检查可通过源码 `python main.py --update-hashes`，已构建 EXE 支持同名参数。

格式：`schema=1`、整数 `revision`、`entries` 为 `[8位小写hash, category, object, role]`，SHA-256 计算对象是 UTF-8/ASCII `json.dumps(entries,ensure_ascii=True,separators=(',',':'))`。category：PlayerCharacterData（可操控角色）、Characters（仅未类型化角色提示）、WeaponData、EnemyData、NPCData、MiscellaneousData、SkillData。role：position、draw、ib、face_diffuse、hint。只有经核实的 PlayerCharacterData 类型化记录能参与正向授权；hint 不授权。对同一角色/皮肤使用稳定的 object 路径 ID，不能把不同对象混成一组。数据库不是完整角色名单，不含 MOD 资产，不保存用户路径。原始提取源 `https://gamebanana.com/tools/16433`；版本、来源与限制见工具的 V5.1.2 技术文档。
