# 第三方来源与许可

## FMLibreEditor

以下三个 TOML 文件来自 [FMLibreEditor](https://github.com/tozmoz/FMLibreEditor)。感谢维护者 **tozmoz** 和上游贡献者。上游以 GPL-3.0-or-later 发布。这三份文件保留了原始内容和注释，并已和下列提交逐字节核对。

| 本仓库文件 | 上游固定版本 |
| --- | --- |
| `source/layout-macos.toml` | [macOS 字段布局，提交 d059774](https://github.com/tozmoz/FMLibreEditor/blob/d05977441b392359e5d0034ef0816bf20dd5f461/profiles/fm27/layout-macos.toml) |
| `source/profiles/steam-26385295-macos-arm64.toml` | [Steam 26385295 配置，提交 d059774](https://github.com/tozmoz/FMLibreEditor/blob/d05977441b392359e5d0034ef0816bf20dd5f461/profiles/fm27/steam-26385295-macos-arm64.toml) |
| `source/profiles/steam-26797085-macos-arm64.toml` | [Steam 26797085 配置，提交 705a0f0](https://github.com/tozmoz/FMLibreEditor/blob/705a0f0c74265140f0ced0f476813e0bf7d5b1a6/profiles/fm27/steam-26797085-macos-arm64.toml) |

构建脚本从上游配置生成用于本项目 C 组件的版本表。完整许可证和上游声明见以下链接。[LICENSE](LICENSE) · [FMLibreEditor 许可声明](https://github.com/tozmoz/FMLibreEditor#license)

「阵容深度」的战术读取参照了上游公开的 FM27 战术结构资料，包括当前战术索引、位置掩码和两阶段槽位对应关系。阵容评分、分配、球探筛选和界面在本项目实现。[战术结构研究](https://github.com/tozmoz/FMLibreEditor/blob/main/docs/recon/fm27-tactics-and-value.md) · [战术管理器字段说明](https://github.com/tozmoz/FMLibreEditor/blob/main/crates/fmlibre-core/src/tactical_areas.rs)

「释放为自由身」参照 Libre 的 `plan_release` 核对合同归属、清理俱乐部名单和队长引用并清空球员的球队及合同链接。此项目在 C 桥接中实现这套写入顺序，保留原合同记录，并在解约前检查当前执教球队的比赛名单。[Libre 转队及解约实现](https://github.com/tozmoz/FMLibreEditor/blob/main/crates/fmlibre-core/src/transfer.rs)

「签入自由球员」参照 Libre 的签约、对象池和名单扩容流程，在本项目的 C 桥接中创建原生合同并加入目标球队的一线队。[签约实现](https://github.com/tozmoz/FMLibreEditor/blob/main/crates/fmlibre-core/src/signing.rs) · [对象池实现](https://github.com/tozmoz/FMLibreEditor/blob/main/crates/fmlibre-core/src/object_pool.rs) · [名单扩容](https://github.com/tozmoz/FMLibreEditor/blob/main/crates/fmlibre-core/src/own_memory.rs)

## 自包含发布包 / Standalone release

自包含发布包包含 Python、Tcl/Tk 和 PyInstaller 启动程序。各组件的许可随 App 放在 `Contents/Resources/Runtime Licenses`。

The standalone bundle includes Python, Tcl/Tk, and the PyInstaller bootloader. Their license texts are included in `Contents/Resources/Runtime Licenses`.
