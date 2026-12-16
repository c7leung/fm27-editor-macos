# FM27 Editor for macOS

**FM27 Editor 1.4 for Apple Silicon Mac** · Free · 简体中文 / 繁體中文 / English

下载仓库里的预编译包即可打开，不必自行构建，也不必安装 Python。

下載倉庫裡的預先編譯包即可打開，不必自行構建，也不必安裝 Python。

专门给 M 系列 Mac 上 Football Manager 27 玩家的轻量实时编辑器，自带简体中文和英文。主打日常快速改球员和俱乐部，不做国家、赛事、复杂转会条款等深度编辑，以降低误操作风险。

專門給 M 系列 Mac 上 Football Manager 27 玩家的輕量即時編輯器，自帶簡體中文和英文。主打日常快速改球員和俱樂部，不做國家、賽事、複雜轉會條款等深度編輯，以降低誤操作風險。

A lightweight real-time editor for Football Manager 27 on Apple silicon Macs, with Simplified Chinese and English interfaces. Download the prebuilt zip, unzip it, and open the app. You do not need to build it yourself or install Python. It focuses on everyday player and club edits, not deep editing of nations, competitions, or complex transfer clauses, so there is less risk of accidental changes.

- **下载 / 下載 / Download** · [FM27-Editor-1.4-macOS-arm64.zip](FM27-Editor-1.4-macOS-arm64.zip)
- **更新日志 / 更新日誌 / Changelog** · [CHANGELOG.md](CHANGELOG.md)
- **许可 / 許可 / License** · 开源，采用 [GPL-3.0-or-later](LICENSE) / 開源，採用 [GPL-3.0-or-later](LICENSE)
- **兼容 / 相容 / Compatibility** · Apple 芯片 Mac；仅 Steam 桌面版 FM27。支持 Steam 默认库、自定义库和手动选择安装位置。目前内置 **27.0.1**（Steam 构建 `26385295`）、**27.1.1**（`26797085`）和 **27.2.0**（`27154886`，游戏版本 27.2.0.2531741）的 arm64 配置。阵容深度、签入自由球员和释放自由身适用于 **27.1.1** 和 **27.2.0**。
  Apple 晶片 Mac；僅 Steam 桌面版 FM27。支援 Steam 預設庫、自訂庫和手動選擇安裝位置。目前內建 **27.0.1**（Steam 構建 `26385295`）、**27.1.1**（`26797085`）和 **27.2.0**（`27154886`，遊戲版本 27.2.0.2531741）的 arm64 設定。陣容深度、簽入自由球員和釋放自由身適用於 **27.1.1** 和 **27.2.0**。
- **不支持 / 不支援 / Not supported** · Intel Mac、Epic 版、Football Manager Touch、Windows。只建议用于单人存档。 / 只建議用於單人存檔。
- **签名 / 簽名 / Signing** · 发布包是本机构建的临时签名，尚未经过 Apple 公证。解压后首次打开时，系统可能提示无法验证开发者。
  發布包是本機構建的臨時簽名，尚未經過 Apple 公證。解壓後首次打開時，系統可能提示無法驗證開發者。
- **SIP** · 使用本编辑器不需要关闭 SIP。 / 使用本編輯器不需要關閉 SIP。 / You do not need to turn off SIP.

[简体中文](#简体中文) · [繁體中文](#繁體中文) · [English](#english)

![球员编辑界面 / 球員編輯介面 / Player editor](screenshots/main-window.png)

![俱乐部概览 / 俱樂部概覽 / Club overview](screenshots/club-window.png)

![阵容深度 / 陣容深度 / Squad depth](screenshots/squad-depth.png)

## 简体中文

FM27 Editor 面向想快速修改球员 CA／PA、伤病、体能与士气、合同，以及俱乐部预算和设施的普通玩家，不用做复杂配置。选中球队和球员后，可以查看详细数据，或调整常用数值。

### 能做什么

- **查看球员** · 按球队浏览，在所选球队内按姓名或 UID 查找。可查看技术、精神、身体、门将和隐藏属性共 54 项（只读），以及出生资料、国家队数据、声望、性格、位置熟练度和合同信息。
- **查看俱乐部** · 查看球场、球队声望、财务和设施，并在不同梯队间切换。阵容中双击球员即可打开详情。商务设施、球场、声望、票价、合同类型为只读。
- **编辑球员** · 可调整 CA／PA、体能、锐度、疲劳、士气、周薪、合同到期年份（保留原月日）、满意度、出场满意和身价；也可清除该球员的伤病。
- **批量操作** · 对当前球队列表提升 CA、恢复体能与士气或清除不满。
- **转会** · 球员详情中的「转会此球员」同步更新原队和目标队的一线队名单，并核对球员与合同归属。「球员」菜单的批量转会只处理筛选后可见的球员。编辑器会跳过租将。
- **编辑俱乐部** · 可调整结余、转会预算、总工资预算、下季工资预算、当前工资支出，以及训练设施、青训设施、青训教练、青训招募评分。下季工资预算显示「未设定」时也可填写，用于下赛季规划。董事会在谈判时显示的单份合同上限需在游戏内确认。
- **读档定位** · 载入或切换存档后，自动选择当前执教的俱乐部；同一存档内手动浏览其他球队时保留你的选择。未找到执教俱乐部时，显示全部球员。

修改先写入正在运行的游戏，必须在 FM27 里保存存档后才会保留。

### 阵容深度与补强筛选

**27.1.1**（构建 `26797085`）或 **27.2.0**（`27154886`）读档后，在主界面点击「阵容深度」（需要已载入有执教球队的存档）。窗口读取执教球队当前战术的有球／无球站位和槽位对应关系，按位置熟练度与关键属性给出「建议首发」「建议替补」，并标出「缺首发」或「缺专职替补」。每名球员只分配一次，伤员不参与分配。这些是编辑器内的推荐，不会改写游戏里的首发阵容。

阵容深度窗口分为两个标签页。「阵容深度」保留按位置列出的建议首发和建议替补；「首发 / 替补 / 轮换」把同一套分配整理成整队建议：

- **建议首发（首发 11 人）** · 当前战术 11 个位置各自的建议首发，按阵型顺序排列，并显示适配分、体能和锐度。
- **替补席** · 先列出各位置的建议替补，再按各位置的最佳适配分补上其余未受伤的本队球员，最多 9 人。如果有可用门将而替补席里没有门将，会尽量补上一名。
- **轮换首发** · 从建议首发以外的未受伤球员中，用同样的方法选出另一套 11 人，并在下方列出轮换时休息的建议首发。

![首发 / 替补 / 轮换 / 首發 / 替補 / 輪換 / Starting XI, subs and rotation](screenshots/lineup-suggestions.png)

体能和锐度只作参考，不参与排序；停赛和近期表现未计入。这些建议只显示在编辑器里，不会写入游戏的首发或替补名单。

在游戏中布置战术，或从网上下载战术并在游戏里应用后，离开战术页面，再点「读取当前战术」刷新。选中一个位置后，可用「为所选位置找人」按「最高转会费参考 (£)」或「只看自由身」从当前存档筛选候选人；双击候选人可打开其球员详情。默认开启「现实优先」，参考本队实力和球员所属俱乐部的声望，较低声望的球队优先显示本国候选人。选中候选球员后，可点「复制姓名」或按 `⌘C`。转会费参考游戏标价或身价，实际加盟意愿请在游戏中确认。

**按战术找人。** 作者用 AI 对照核对了球员数据，并亲自用一支球队试用过：就算只用自由球员，找到的候选人对每个战术位置的匹配程度都很高，球队胜率也提高了不少。

### 签入和释放自由球员

- 在自由球员详情点击「签入自由球员」，选择俱乐部，输入英镑周薪和合同到期日（`YYYY-MM-DD`）。确认后创建合同并直接加入目标一线队。请在游戏暂停时操作。
- 在你执教的一线队球员详情点击「释放为自由身」。若球员仍在游戏中的首发或替补名单，先撤下再释放。

### 运行要求

- Apple 芯片 Mac
- Steam 版 FM27。编辑器会查找 Steam 游戏库中的安装位置，也兼容 `/Applications/fm.app`。
- 目前内置 **27.0.1**（Steam 构建 `26385295`）、**27.1.1**（`26797085`）和 **27.2.0**（`27154886`）的 arm64 配置。阵容深度、签入自由球员和释放自由身适用于 **27.1.1** 和 **27.2.0**。游戏更新后若构建号变化，编辑器可能提示当前构建未受支持。
- 使用预编译包时，不必安装 Python，也不必自行构建。

### 下载与使用

1. 下载 [`FM27-Editor-1.4-macOS-arm64.zip`](FM27-Editor-1.4-macOS-arm64.zip)，解压后得到 `FM27 Editor.app`。这个包已自带 Python 和 Tk。
2. 先为单人存档留一份备份。
3. 如果 FM27 已经在运行，请在游戏内正常退出。
4. 打开 `FM27 Editor.app`，由编辑器启动游戏。如果无法自动找到 FM27，会提示选择 Steam 安装的应用程序，通常是游戏文件夹里的 `fm.app`，并记住这次选择。
5. 在游戏中读档，编辑器会自动选择存档里你执教的俱乐部。未找到执教的俱乐部时，会显示全部球员。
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
目前按 Steam 构建号适配。如果游戏更新后构建号变了，编辑器可能会提示当前构建未受支持。这时先不要继续改档，等本项目补上对应构建的配置后再用。双阶段阵容深度、签入自由球员和释放自由身适用于 **27.1.1**（`26797085`）和 **27.2.0**（`27154886`）。其他已支持构建仍可做日常球员和俱乐部编辑。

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

## 繁體中文

修改器本身目前只有簡體中文和英文介面，尚未支援繁體中文。未來可能會支援廣東話版本。

FM27 Editor 面向想快速修改球員 CA／PA、傷病、體能與士氣、合約，以及俱樂部預算和設施的普通玩家，不用做複雜設定。選中球隊和球員後，可以查看詳細數據，或調整常用數值。

### 能做什麼

- **查看球員** · 按球隊瀏覽，在所選球隊內按姓名或 UID 查找。可查看技術、精神、身體、門將和隱藏屬性共 54 項（唯讀），以及出生資料、國家隊數據、聲望、性格、位置熟練度和合約資訊。
- **查看俱樂部** · 查看球場、球隊聲望、財務和設施，並在不同梯隊間切換。陣容中雙擊球員即可打開詳情。商務設施、球場、聲望、票價、合約類型為唯讀。
- **編輯球員** · 可調整 CA／PA、體能、銳度、疲勞、士氣、週薪、合約到期年份（保留原月日）、滿意度、出場滿意和身價；也可清除該球員的傷病。
- **批量操作** · 對當前球隊列表提升 CA、恢復體能與士氣或清除不滿。
- **轉會** · 球員詳情中的「轉會此球員」同步更新原隊和目標隊的一線隊名單，並核對球員與合約歸屬。「球員」選單的批量轉會只處理篩選後可見的球員。編輯器會跳過租借球員。
- **編輯俱樂部** · 可調整結餘、轉會預算、總工資預算、下季工資預算、當前工資支出，以及訓練設施、青訓設施、青訓教練、青訓招募評分。下季工資預算顯示「未設定」時也可填寫，用於下賽季規劃。董事會在談判時顯示的單份合約上限需在遊戲內確認。
- **讀檔定位** · 載入或切換存檔後，自動選擇當前執教的俱樂部；同一存檔內手動瀏覽其他球隊時保留你的選擇。未找到執教俱樂部時，顯示全部球員。

修改先寫入正在運行的遊戲，必須在 FM27 裡保存存檔後才會保留。

### 陣容深度與補強篩選

**27.1.1**（構建 `26797085`）或 **27.2.0**（`27154886`）讀檔後，在主介面點擊「陣容深度」（需要已載入有執教球隊的存檔）。視窗讀取執教球隊當前戰術的有球／無球站位和槽位對應關係，按位置熟練度與關鍵屬性給出「建議首發」「建議替補」，並標出「缺首發」或「缺專職替補」。每名球員只分配一次，傷員不參與分配。這些是編輯器內的推薦，不會改寫遊戲裡的首發陣容。

陣容深度視窗分為兩個標籤頁。「陣容深度」保留按位置列出的建議首發和建議替補；「首發 / 替補 / 輪換」把同一套分配整理成整隊建議：

- **建議首發（首發 11 人）** · 當前戰術 11 個位置各自的建議首發，按陣型順序排列，並顯示適配分、體能和銳度。
- **替補席** · 先列出各位置的建議替補，再按各位置的最佳適配分補上其餘未受傷的本隊球員，最多 9 人。如果有可用門將而替補席裡沒有門將，會盡量補上一名。
- **輪換首發** · 從建議首發以外的未受傷球員中，用同樣的方法選出另一套 11 人，並在下方列出輪換時休息的建議首發。

![首发 / 替补 / 轮换 / 首發 / 替補 / 輪換 / Starting XI, subs and rotation](screenshots/lineup-suggestions.png)

體能和銳度只作參考，不參與排序；停賽和近期表現未計入。這些建議只顯示在編輯器裡，不會寫入遊戲的首發或替補名單。

在遊戲中佈置戰術，或從網上下載戰術並在遊戲裡應用後，離開戰術頁面，再點「讀取當前戰術」刷新。選中一個位置後，可用「為所選位置找人」按「最高轉會費參考 (£)」或「只看自由身」從當前存檔篩選候選人；雙擊候選人可打開其球員詳情。預設開啟「現實優先」，參考本隊實力和球員所屬俱樂部的聲望，較低聲望的球隊優先顯示本國候選人。選中候選球員後，可點「複製姓名」或按 `⌘C`。轉會費參考遊戲標價或身價，實際加盟意願請在遊戲中確認。

**按戰術找人。** 作者用 AI 對照核對了球員數據，並親自用一支球隊試用過：就算只用自由球員，找到的候選人對每個戰術位置的匹配程度都很高，球隊勝率也提高了不少。

### 簽入和釋放自由球員

- 在自由球員詳情點擊「簽入自由球員」，選擇俱樂部，輸入英鎊週薪和合約到期日（`YYYY-MM-DD`）。確認後建立合約並直接加入目標一線隊。請在遊戲暫停時操作。
- 在你執教的一線隊球員詳情點擊「釋放為自由身」。若球員仍在遊戲中的首發或替補名單，先撤下再釋放。

### 運行要求

- Apple 晶片 Mac
- Steam 版 FM27。編輯器會查找 Steam 遊戲庫中的安裝位置，也相容 `/Applications/fm.app`。
- 目前內建 **27.0.1**（Steam 構建 `26385295`）、**27.1.1**（`26797085`）和 **27.2.0**（`27154886`）的 arm64 設定。陣容深度、簽入自由球員和釋放自由身適用於 **27.1.1** 和 **27.2.0**。遊戲更新後若構建號變化，編輯器可能提示當前構建未受支援。
- 使用預先編譯的壓縮包時，不必安裝 Python，也不必自行構建。

### 下載與使用

1. 下載 [`FM27-Editor-1.4-macOS-arm64.zip`](FM27-Editor-1.4-macOS-arm64.zip)，解壓後得到 `FM27 Editor.app`。這個壓縮包已內建 Python 和 Tk。
2. 先為單人存檔留一份備份。
3. 如果 FM27 已經在運行，請在遊戲內正常退出。
4. 打開 `FM27 Editor.app`，由編輯器啟動遊戲。如果無法自動找到 FM27，會提示選擇 Steam 安裝的應用程式，通常是遊戲資料夾裡的 `fm.app`，並記住這次選擇。
5. 在遊戲中讀檔，編輯器會自動選擇存檔裡你執教的俱樂部。未找到執教的俱樂部時，會顯示全部球員。
6. 改完後務必在 FM27 裡保存存檔，否則修改不會保留。

在 macOS 選單列的 **Language / 語言** 中選擇 **English** 或 **簡體中文**。編輯器會重新打開，並記住上次的選擇。預設是簡體中文。球員、球隊和球場等名稱來自遊戲。

只建議用於單人存檔。

### 從原始碼構建

如果你想自己構建，需要 Xcode Command Line Tools，以及帶 Tkinter 的 Python 3.11 或以上版本。建議使用 [python.org](https://www.python.org/downloads/) 的官方安裝包；Homebrew 版的 Python 常常沒有 Tkinter。

```sh
python3 -c 'import tkinter, tomllib; print(tkinter.TkVersion)'
python3 build.py
```

構建完成後，專案目錄會出現 `FM27 Editor.app`。這個版本仍依賴本機已安裝的 Python。如果該應用已存在，先刪掉再構建，或用 `python3 build.py --output` 指定其他路徑。

若要像發布包一樣打出自包含應用（內建 Python 和 Tk），需要先安裝 PyInstaller，然後運行：

```sh
python3 build.py --standalone
```

### 常見問題

**遊戲更新補丁後怎麼辦？**  
目前按 Steam 構建號適配。如果遊戲更新後構建號變了，編輯器可能會提示當前構建未受支援。這時先不要繼續改檔，等本專案補上對應構建的設定後再用。雙階段陣容深度、簽入自由球員和釋放自由身適用於 **27.1.1**（`26797085`）和 **27.2.0**（`27154886`）。其他已支援構建仍可做日常球員和俱樂部編輯。

**打開時提示「無法驗證開發者」怎麼辦？**  
這個應用是本機構建、使用臨時簽名，尚未經過 Apple 公證，系統可能攔截。請先嘗試打開，如果被攔截，再到「系統設定 → 隱私與安全性」裡允許打開這個應用。倉庫提供預先編譯的 zip，但並不是已公證的安裝包。

**需要關閉 SIP 嗎？**  
不需要。使用本編輯器不必關閉或調整 SIP。

**不支援什麼？**  
不支援 Intel Mac、Epic 版、Football Manager Touch 和 Windows。也不做國家、賽事、複雜轉會條款等深度編輯。只建議用於單人存檔。

**怎麼備份存檔？**  
使用前先為單人存檔留一份備份。修改先寫入正在運行的遊戲，必須在 FM27 裡保存存檔後才會保留。

### 上游

欄位佈局和 Steam 構建設定來自 [FMLibreEditor](https://github.com/tozmoz/FMLibreEditor)。具體檔案、固定提交和許可見 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。自包含發布包還包含 Python、Tcl/Tk 和 PyInstaller 啟動程式，許可文本在應用的 `Contents/Resources/Runtime Licenses`。

### 許可

本專案按 [GPL-3.0-or-later](LICENSE) 發布。Football Manager 及相關商標歸各自權利人所有。本專案是獨立社群專案，使用風險自負。

本專案目前完全依靠 vibe coding 完成，之後有時間會再把應用寫完整。

## English

FM27 Editor is for everyday players who want to quickly change player CA/PA, injuries, condition and morale, contracts, and club budgets and facilities, without a complicated setup. After you select a club and a player, you can inspect detailed data or change common values.

### What it can do

- **View players** · Browse by team, and search the selected team by name or UID. You can inspect 54 technical, mental, physical, goalkeeping, and hidden attributes (read-only), plus birth details, national-team data, reputation, personality, position proficiency, and contract information.
- **View clubs** · Inspect the stadium, club reputation, finances, and facilities, and switch between related squads. Double-click a player in the squad to open their details. Corporate facilities, stadium, reputation, ticket price, and contract type are read-only.
- **Edit players** · You can change CA/PA, condition, sharpness, jadedness, morale, weekly wage, contract expiry year (the original month and day are kept), happiness, playing-time happiness, and transfer value. You can also clear that player's injuries.
- **Batch actions** · Raise CA to PA, restore condition and morale, or clear unhappiness for the current team's list.
- **Transfers** · Transfer This Player updates both first-team rosters and checks the player and contract links. Batch Transfer Visible Players uses the filtered list on screen. The editor skips loanees.
- **Edit clubs** · You can change balance, transfer budget, total wage budget, next-season wage budget, and current wage spending, plus the ratings for training, youth facilities, youth coaching, and youth recruitment. You can enter a next-season budget when no amount has been set. Check individual contract limits in the game's negotiation screen.
- **Save focus** · After you load or switch saves, the editor selects the club you manage. Manual browsing of other teams is kept within the same save. If no managed club is found, it shows all players.

Changes are written into the running game first, and only become permanent after you save inside FM27.

### Squad Depth and recruitment

On **27.1.1** (build `26797085`) or **27.2.0** (`27154886`), load a save that has a managed club and open **Squad Depth**. The window reads the active tactic's in-possession and out-of-possession shapes and the pairing between them. It uses positional familiarity and key attributes to suggest a starter and a backup for each of the 11 slots, marks **No Starter** / **No Dedicated Backup** gaps, assigns each player only once, and leaves injured players out of the assignment. These are recommendations inside the editor; they do not rewrite the in-game starting XI.

The Squad Depth window has two tabs. **Squad Depth** keeps the per-slot suggested starter and backup. **Starting XI / Subs / Rotation** turns the same assignments into suggestions for the whole team:

- **Suggested Starting XI** · The suggested starter for each of the 11 slots of the current tactic, in formation order, with fit score, fitness, and sharpness.
- **Substitutes** · The suggested backups for each slot first, then other uninjured squad players ranked by their best fit across the slots, up to 9 players. If a goalkeeper is available and the bench has none, one is added when possible.
- **Rotation XI** · Another eleven chosen the same way from the uninjured players outside the suggested starting XI. The suggested starters who rest in the rotation are listed below.

![首发 / 替补 / 轮换 / 首發 / 替補 / 輪換 / Starting XI, subs and rotation](screenshots/lineup-suggestions.png)

Fitness and sharpness are for reference only and do not affect the picks; suspensions and recent form are not included. These suggestions are shown only in the editor and are not written to the in-game starting XI or bench.

After you set a tactic in FM, or download a tactic and apply it in-game, leave the tactics screen and click **Read Current Tactic** to refresh. Select a slot, then use **Find Players for Selected Slot** with **Max. Indicative Fee (£)** or **Free Agents Only** to shortlist candidates from the current save. Double-click a candidate to open their player details. Realistic Targets is enabled by default. It uses your first-team level and the candidate club’s reputation. Lower-reputation clubs see local candidates first. Select a candidate and click **Copy Name** or press `⌘C`. Fee estimates use asking prices or values. Check willingness to join in FM27.

**Find players for your tactic.** I cross-checked the player data with AI and then tried it myself with a team: even when using only free agents, the candidates matched each tactical slot very well, and my team's win rate went up noticeably.

### Signing and releasing free agents

- Open a free agent and click **Sign Free Agent**. Choose a club, enter the weekly wage in pounds, and set the expiry date (`YYYY-MM-DD`). Confirm to create a contract and add the player directly to the destination first team. Pause FM27 before signing.
- Open a player in the first team you manage and click **Release as Free Agent**. If the player is in the starting XI or on the bench, remove them from the match selection in FM27 first.

### Requirements

- Apple silicon Mac
- Steam FM27. The editor checks Steam library folders and still supports `/Applications/fm.app`.
- Currently ships arm64 profiles for **27.0.1** (Steam build `26385295`), **27.1.1** (`26797085`), and **27.2.0** (`27154886`, game version 27.2.0.2531741). Squad Depth, free-agent signing, and release are available on **27.1.1** and **27.2.0**. After a game update, if the build number changes, the editor may report that the current build is not supported.
- The prebuilt zip can be used as is. You do not need to install Python or build the app yourself.

### Download and use

1. Download [`FM27-Editor-1.4-macOS-arm64.zip`](FM27-Editor-1.4-macOS-arm64.zip) and unzip it to get `FM27 Editor.app`. The package already includes Python and Tk.
2. Back up your single-player save first.
3. If FM27 is already running, quit it normally from inside the game.
4. Open `FM27 Editor.app` and let it launch the game. If the editor cannot find FM27 automatically, you will be asked to select the Steam-installed app, usually `fm.app` in the game folder. The editor remembers your selection.
5. Load a save in FM. The editor selects the club you manage. If it cannot find a managed club, it shows all players.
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
The editor is matched to Steam build numbers. If an update changes the build number, the editor may report that the current build is not supported. Do not keep editing that save until this project has a profile for the new build. Dual-phase Squad Depth, free-agent signing, and release are available on **27.1.1** (`26797085`) and **27.2.0** (`27154886`). Everyday player and club editing is available on the other supported builds.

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
