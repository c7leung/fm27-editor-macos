# FM27 Editor for macOS

**FM27 Editor for Apple Silicon Mac (Steam)** · Free · 简体中文 / English

下载仓库里的预编译包即可打开，不必自行构建，也不必安装 Python。

专门给 M 系列 Mac 上 Steam Football Manager 27 玩家的轻量实时编辑器，自带简体中文和英文。主打日常快速改球员和俱乐部，不做国家、赛事、复杂转会条款等深度编辑，以降低误操作风险。

A lightweight real-time editor for Steam Football Manager 27 on Apple silicon Macs, with Simplified Chinese and English interfaces. Download the prebuilt zip, unzip it, and open the app. You do not need to build it yourself or install Python. It focuses on everyday player and club edits, not deep editing of nations, competitions, or complex transfer clauses, so there is less risk of accidental changes.

- **下载 / Download** · [FM27-Editor-1.1-macOS-arm64.zip](FM27-Editor-1.1-macOS-arm64.zip)
- **许可 / License** · 开源，采用 [GPL-3.0-or-later](LICENSE)
- **兼容 / Compatibility** · Apple 芯片 Mac；仅 Steam 桌面版 FM27。支持 Steam 默认库、自定义库和手动选择安装位置。目前内置 **27.0.1**（Steam 构建 `26385295`）和 **27.1.1**（`26797085`）的 arm64 配置。1.1 已在 27.1.1 的单人存档上验收。
- **不支持 / Not supported** · Intel Mac、Epic 版、Football Manager Touch、Windows。只建议用于单人存档。
- **签名 / Signing** · 发布包是本机构建的临时签名，尚未经过 Apple 公证。解压后首次打开时，系统可能提示无法验证开发者。
- **SIP** · 使用本编辑器不需要关闭 SIP。 / You do not need to turn off SIP.

[中文](#中文) · [English](#english)

![球员编辑界面 / Player editor](screenshots/main-window.png)

![俱乐部概览 / Club overview](screenshots/club-window.png)

## 中文

FM27 Editor 面向想快速修改球员 CA／PA、伤病、体能与士气、合同，以及俱乐部预算和设施的普通玩家，不用做复杂配置。选中球队和球员后，可以查看详细数据，或调整常用数值。

### 能做什么

- **查看球员** · 按球队浏览，在所选球队内按姓名或 UID 查找。可查看技术、精神、身体、门将和隐藏属性共 54 项（只读），以及出生资料、国家队数据、声望、性格、位置熟练度和合同信息。
- **查看俱乐部** · 查看球场、球队声望、财务和设施，并在不同梯队间切换。阵容中双击球员即可打开详情。商务设施、球场、声望、票价、合同类型为只读。
- **编辑球员** · 可调整 CA／PA、体能、锐度、疲劳、士气、周薪、合同到期年份（保留原月日）、满意度、出场满意和身价；也可清除该球员的伤病。
- **批量操作** · 对当前列表执行：把 CA 提升至 PA、恢复体能与士气、清除不满，或转会到指定球队。
- **编辑俱乐部** · 可调整结余、转会预算、总工资预算、下季工资预算、当前工资支出，以及训练设施、青训设施、青训教练、青训招募评分。下季工资预算可用于缓解低级联赛俱乐部在转会时合同工资受限制的问题。

修改先写入正在运行的游戏，必须在 FM27 里保存存档后才会保留。

### 运行要求

- Apple 芯片 Mac
- Steam 版 FM27。编辑器会查找 Steam 游戏库中的安装位置，也兼容 `/Applications/fm.app`。
- 目前内置 **27.0.1**（Steam 构建 `26385295`）和 **27.1.1**（`26797085`）的 arm64 配置。1.1 已在 27.1.1 的单人存档上验收。游戏更新后若构建号变化，编辑器可能提示当前构建未受支持。
- 使用预编译包时，不必安装 Python，也不必自行构建。

### 下载与使用

1. 下载 [`FM27-Editor-1.1-macOS-arm64.zip`](FM27-Editor-1.1-macOS-arm64.zip)，解压后得到 `FM27 Editor.app`。这个包已自带 Python 和 Tk。
2. 先为单人存档留一份备份。
3. 如果 FM27 已经在运行，请在游戏内正常退出。
4. 打开 `FM27 Editor.app`，由编辑器启动游戏。如果无法自动找到 FM27，会提示选择 Steam 安装的应用程序，通常是游戏文件夹里的 `fm.app`，并记住这次选择。
5. 在游戏中读档，等待编辑器载入球队列表后再修改。
6. 改完后务必在 FM27 里保存存档，否则修改不会保留。

在 macOS 菜单栏的 **Language / 语言** 中选择 **English** 或 **简体中文**。编辑器会重新打开，并记住上次的选择。默认是简体中文。球员、球队和球场等名称来自游戏。

只建议用于单人存档。

### 从源码构建

如果你想自己构建，需要 Xcode Command Line Tools，以及带 Tkinter 的 Python 3.11 或以上版本。建议使用 [python.org](https://www.python.org/downloads/) 的官方安装包；Homebrew 版的 Python 常常没有 Tkinter。

```sh
python3 -c 'import tkinter, tomllib; print(tkinter.TkVersion)'
python3 build.py
```

构建完成后，项目目录会出现 `FM27 Editor.app`。这个版本仍依赖本机已安装的 Python。如果该应用已存在，先删掉再构建，或用 `python3 build.py --output` 指定其他路径。

若要像发布包一样打出自包含应用（内置 Python 和 Tk），需要先安装 PyInstaller，然后运行：

```sh
python3 build.py --standalone
```

### 常见问题

**游戏更新补丁后怎么办？**  
目前按 Steam 构建号适配。如果游戏更新后构建号变了，编辑器可能会提示当前构建未受支持。这时先不要继续改档，等本项目补上对应构建的配置后再用。

**打开时提示“无法验证开发者”怎么办？**  
这个应用是本机构建、使用临时签名，尚未经过 Apple 公证，系统可能拦截。请先尝试打开，如果被拦截，再到「系统设置 → 隐私与安全性」里允许打开这个应用。仓库提供预编译 zip，但并不是已公证的安装包。

**需要关闭 SIP 吗？**  
不需要。使用本编辑器不必关闭或调整 SIP。

**不支持什么？**  
不支持 Intel Mac、Epic 版、Football Manager Touch 和 Windows。也不做国家、赛事、复杂转会条款等深度编辑。只建议用于单人存档。

**怎么备份存档？**  
使用前先为单人存档留一份备份。修改先写入正在运行的游戏，必须在 FM27 里保存存档后才会保留。

### 上游

字段布局和 Steam 构建配置来自 [FMLibreEditor](https://github.com/tozmoz/FMLibreEditor)。具体文件、固定提交和许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。自包含发布包还包含 Python、Tcl/Tk 和 PyInstaller 启动程序，许可文本在应用的 `Contents/Resources/Runtime Licenses`。

### 许可

本项目按 [GPL-3.0-or-later](LICENSE) 发布。Football Manager 及相关商标归各自权利人所有。本项目是独立社区项目，使用风险自负。

本项目目前完全依靠 vibe coding 完成，之后有时间会再把应用写完整。

## English

FM27 Editor is for everyday players who want to quickly change player CA/PA, injuries, condition and morale, contracts, and club budgets and facilities, without a complicated setup. After you select a club and a player, you can inspect detailed data or change common values.

### What it can do

- **View players** · Browse by team, and search the selected team by name or UID. You can inspect 54 technical, mental, physical, goalkeeping, and hidden attributes (read-only), plus birth details, national-team data, reputation, personality, position proficiency, and contract information.
- **View clubs** · Inspect the stadium, club reputation, finances, and facilities, and switch between related squads. Double-click a player in the squad to open their details. Corporate facilities, stadium, reputation, ticket price, and contract type are read-only.
- **Edit players** · You can change CA/PA, condition, sharpness, jadedness, morale, weekly wage, contract expiry year (the original month and day are kept), happiness, playing-time happiness, and transfer value. You can also clear that player's injuries.
- **Batch actions** · On the current list: raise CA to PA, restore condition and morale, clear unhappiness, or transfer players to a chosen team.
- **Edit clubs** · You can change balance, transfer budget, total wage budget, next-season wage budget, and current wage spending, plus the ratings for training, youth facilities, youth coaching, and youth recruitment. Next-season wage budget can help when a lower-division club is limited by contract wages during transfers.

Changes are written into the running game first, and only become permanent after you save inside FM27.

### Requirements

- Apple silicon Mac
- Steam FM27. The editor checks Steam library folders and still supports `/Applications/fm.app`.
- Currently ships arm64 profiles for **27.0.1** (Steam build `26385295`) and **27.1.1** (`26797085`). Version 1.1 was acceptance-tested on a 27.1.1 single-player save. After a game update, if the build number changes, the editor may report that the current build is not supported.
- The prebuilt zip can be used as is. You do not need to install Python or build the app yourself.

### Download and use

1. Download [`FM27-Editor-1.1-macOS-arm64.zip`](FM27-Editor-1.1-macOS-arm64.zip) and unzip it to get `FM27 Editor.app`. The package already includes Python and Tk.
2. Back up your single-player save first.
3. If FM27 is already running, quit it normally from inside the game.
4. Open `FM27 Editor.app` and let it launch the game. If the editor cannot find FM27 automatically, you will be asked to select the Steam-installed app, usually `fm.app` in the game folder. The editor remembers your selection.
5. Load a save in the game, wait until the editor has loaded the team list, then make your changes.
6. After editing, save the game inside FM27, or the changes will not be kept.

In the macOS menu bar, choose **Language / 语言**, then **English** or **简体中文**. The editor restarts and remembers your last choice. The default is Simplified Chinese. Player, club, and stadium names come from the game.

Use this only with single-player saves.

### Build from source

If you want to build it yourself, you need Xcode Command Line Tools and Python 3.11 or later with Tkinter. The official [python.org](https://www.python.org/downloads/) installer is recommended; Homebrew Python often lacks Tkinter.

```sh
python3 -c 'import tkinter, tomllib; print(tkinter.TkVersion)'
python3 build.py
```

When the build finishes, `FM27 Editor.app` appears in the project folder. That build still depends on the Python installed on your Mac. If the app already exists, delete it before building again, or pass another path with `python3 build.py --output`.

To build a self-contained app like the release zip, install PyInstaller first, then run:

```sh
python3 build.py --standalone
```

### FAQ

**What happens after a game update?**  
The editor is matched to Steam build numbers. If an update changes the build number, the editor may report that the current build is not supported. Do not keep editing that save until this project has a profile for the new build.

**What if macOS says it can't verify the developer?**  
The app is built locally with an ad-hoc signature and is not notarized by Apple, so macOS may block it. Try opening it, then allow it in System Settings → Privacy & Security if it is blocked. The repository ships a prebuilt zip, but it is not a notarized installer.

**Do I need to turn off SIP?**  
No. You do not need to turn off or adjust SIP to use this editor.

**What is not supported?**  
Intel Macs, the Epic version, Football Manager Touch, and Windows are not supported. The editor also does not offer deep editing of nations, competitions, or complex transfer clauses. Use this only with single-player saves.

**How do I back up my save?**  
Back up your single-player save before you start. Changes are written into the running game first, and only become permanent after you save inside FM27.

### Upstream

Field layouts and Steam build profiles come from [FMLibreEditor](https://github.com/tozmoz/FMLibreEditor). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the exact files, pinned commits, and licenses. The standalone release also includes Python, Tcl/Tk, and the PyInstaller bootloader; their license texts are in `Contents/Resources/Runtime Licenses` inside the app.

### License

This project is released under [GPL-3.0-or-later](LICENSE). Football Manager and related trademarks belong to their respective owners. This is an independent community project. Use at your own risk.

This project was put together entirely with vibe coding; I'll flesh the app out more thoroughly when I have time.
