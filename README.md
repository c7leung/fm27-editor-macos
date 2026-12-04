# FM27 Editor for macOS

[中文](#中文) · [English](#english)

![球员编辑界面 / Player editor](screenshots/main-window.png)

![俱乐部概览 / Club overview](screenshots/club-window.png)

## 中文

FM27 Editor 是面向 Steam 版 Football Manager 27、运行在 Apple 芯片 Mac 上的实时编辑器，支持简体中文和英文界面。选中球队和球员后，可以查看详细数据，或调整球员和俱乐部的常用数值。

本项目目前完全依靠 vibe coding 完成，之后有时间会再把应用写完整。

### 能做什么

- **查看球员** · 按球队浏览，在所选球队内按姓名或 UID 查找。可查看技术、精神、身体、门将和隐藏属性共 54 项（只读），以及出生资料、国家队数据、声望、性格、位置熟练度和合同信息。
- **查看俱乐部** · 查看球场、球队声望、财务和设施，并在不同梯队间切换。阵容中双击球员即可打开详情。商务设施、球场、声望、票价、合同类型为只读。
- **编辑球员** · 可调整 CA／PA、体能、锐度、疲劳、士气、周薪、合同到期年份（保留原月日）、满意度、出场满意和身价；也可清除该球员的伤病。
- **批量操作** · 对当前列表执行：把 CA 提升至 PA、恢复体能与士气、清除不满，或转会到指定球队。
- **编辑俱乐部** · 可调整结余、转会预算、总工资预算、工资预算，以及训练设施、青训设施、青训教练、青训招募评分。

修改先写入正在运行的游戏，必须在 FM27 里保存存档后才会保留。

### 运行要求

- Apple 芯片 Mac
- Steam 版 FM27，并且安装在 `/Applications/fm.app`
- 目前内置 **27.0.1**（Steam 构建 `26385295`）和 **27.1.1**（`26797085`）的 arm64 配置。1.1 已在 27.1.1 的单人存档上验收。游戏更新后若构建号变化，编辑器可能提示当前构建未受支持。
- 构建需要 Xcode Command Line Tools，以及带 Tkinter 的 Python 3.11 或以上版本。建议使用 [python.org](https://www.python.org/downloads/) 的官方安装包；Homebrew 版的 Python 常常没有 Tkinter。

### 构建

```sh
python3 -c 'import tkinter, tomllib; print(tkinter.TkVersion)'
python3 build.py
```

构建完成后，项目目录会出现 `FM27 Editor.app`。如果该应用已存在，先删掉再构建，或用 `python3 build.py --output` 指定其他路径。

### 使用

1. 先为单人存档留一份备份。
2. 如果 FM27 已经在运行，请在游戏内正常退出。
3. 打开刚刚生成的 `FM27 Editor.app`，由编辑器启动游戏。
4. 在游戏中读档，等待编辑器载入球队列表后再修改。
5. 改完后务必在 FM27 里保存存档，否则修改不会保留。

在 macOS 菜单栏的 **Language / 语言** 中选择 **English** 或 **简体中文**。编辑器会重新打开，并记住上次的选择。默认是简体中文。球员、球队和球场等名称来自游戏。

只建议用于单人存档。

### 上游

字段布局和 Steam 构建配置来自 [FMLibreEditor](https://github.com/tozmoz/FMLibreEditor)。具体文件、固定提交和许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

### 许可

本项目按 [GPL-3.0-or-later](LICENSE) 发布。Football Manager 及相关商标归各自权利人所有。本项目是独立社区项目，使用风险自负。

## English

FM27 Editor is a real-time editor for the Steam version of Football Manager 27 on Apple silicon Macs. It has Simplified Chinese and English interfaces. After you select a club and a player, you can inspect detailed data or change common player and club values.

This project was put together entirely with vibe coding; I'll flesh the app out more thoroughly when I have time.

### What it can do

- **View players** · Browse by team, and search the selected team by name or UID. You can inspect 54 technical, mental, physical, goalkeeping, and hidden attributes (read-only), plus birth details, national-team data, reputation, personality, position proficiency, and contract information.
- **View clubs** · Inspect the stadium, club reputation, finances, and facilities, and switch between related squads. Double-click a player in the squad to open their details. Corporate facilities, stadium, reputation, ticket price, and contract type are read-only.
- **Edit players** · You can change CA/PA, condition, sharpness, jadedness, morale, weekly wage, contract expiry year (the original month and day are kept), happiness, playing-time happiness, and transfer value. You can also clear that player's injuries.
- **Batch actions** · On the current list: raise CA to PA, restore condition and morale, clear unhappiness, or transfer players to a chosen team.
- **Edit clubs** · You can change balance, transfer budget, total wage budget, wage budget, and the ratings for training, youth facilities, youth coaching, and youth recruitment.

Changes are written into the running game first, and only become permanent after you save inside FM27.

### Requirements

- Apple silicon Mac
- Steam FM27, installed at `/Applications/fm.app`
- Currently ships arm64 profiles for **27.0.1** (Steam build `26385295`) and **27.1.1** (`26797085`). Version 1.1 was acceptance-tested on a 27.1.1 single-player save. After a game update, if the build number changes, the editor may report that the current build is not supported.
- Building requires Xcode Command Line Tools and Python 3.11 or later with Tkinter. The official [python.org](https://www.python.org/downloads/) installer is recommended; Homebrew Python often lacks Tkinter.

### Build

```sh
python3 -c 'import tkinter, tomllib; print(tkinter.TkVersion)'
python3 build.py
```

When the build finishes, `FM27 Editor.app` appears in the project folder. If that app already exists, delete it before building again, or pass another path with `python3 build.py --output`.

### Usage

1. Back up your single-player save first.
2. If FM27 is already running, quit it normally from inside the game.
3. Open the `FM27 Editor.app` you just built, and let the editor launch the game.
4. Load a save in the game, wait until the editor has loaded the team list, then make your changes.
5. After editing, save the game inside FM27, or the changes will not be kept.

In the macOS menu bar, choose **Language / 语言**, then **English** or **简体中文**. The editor restarts and remembers your last choice. The default is Simplified Chinese. Player, club, and stadium names come from the game.

Use this only with single-player saves.

### Upstream

Field layouts and Steam build profiles come from [FMLibreEditor](https://github.com/tozmoz/FMLibreEditor). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the exact files, pinned commits, and licenses.

### License

This project is released under [GPL-3.0-or-later](LICENSE). Football Manager and related trademarks belong to their respective owners. This is an independent community project. Use at your own risk.
