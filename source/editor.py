#!/usr/bin/env python3
"""FM27 Editor —— macOS 风格的本地编辑器"""
import os
import sys
from datetime import date
import tkinter as tk
from tkinter import ttk, messagebox
import threading, traceback
from attributes import GROUPS, GROUP_NAMES_EN, LABELS_EN
import fmapi
from depth_view import DepthView
from localization import LANGUAGE, save_language, tr

# ---- 主题 ----
BG      = "#f5f5f7"
PANEL   = "#f5f5f7"
PANEL2  = "#ffffff"
ACC     = "#007aff"
ACC2    = "#007aff"
TXT     = "#1d1d1f"
DIM     = "#6e6e73"
GOOD    = "#248a3d"
WARN    = "#b36b00"
BAD     = "#d70015"

# 官方顺序：GK,SW,DL,DC,DR,DM,ML,MC,MR,AML,AMC,AMR,ST,WBL,WBR
POS_CN = ["门将","清道夫","左后卫","中后卫","右后卫","后腰",
          "左前卫","中前卫","右前卫","左翼","前腰","右翼","前锋","左翼卫","右翼卫"]
PERS_CN = ["适应力","雄心","忠诚","抗压","职业素养","体育精神","脾气","争议"]

SAVE_NOTICE = "只改内存，游戏内存档才永久生效"
RANGE_MESSAGE = "{label} 必须在 {low} ~ {high} 之间\n你输入的是 {value}"
FIELD_LABELS = {
    "ca": "CA", "pa": "PA", "cond": "体能", "sharp": "锐度", "jaded": "疲劳",
    "morale": "士气", "wage": "周薪", "happiness": "满意度",
    "playing_happiness": "出场满意",
}
BATCH_LABELS = {"maxca": "CA 提升至 PA", "heal": "恢复体能与士气", "clear": "清除不满"}


def fmt_money(v):
    if v is None: return "-"
    if v < 0: return "-"
    if v >= 1_000_000: return f"£{v/1_000_000:.2f}M"
    if v >= 1_000: return f"£{v/1_000:.0f}K"
    return f"£{v}"

class App:
    def __init__(self, root):
        self.root = root
        self.rows = []
        self.sel = None
        self.team = 0
        self._opts = []
        self._vis = []
        self._managed_teams = []
        self._save_identity = None
        self.sort_col = None
        self.sort_desc = True
        self.list_request = 0
        self.loading_player = None
        root.title("FM27 Editor 1.3")
        root.geometry("1280x840")
        root.minsize(1160, 620)
        root.configure(bg=BG)
        self._style()
        self._language_menu()
        self._build()
        root.bind("<Command-f>", lambda e: self.search.focus_set())
        root.bind("<Command-r>", lambda e: self.reload(self.team))
        self.connect()

    def _language_menu(self):
        menubar = tk.Menu(self.root)
        menu = tk.Menu(menubar, tearoff=False)
        self.language_choice = tk.StringVar(self.root, value=LANGUAGE)
        for code, label in (("en", "English"), ("zh", "简体中文")):
            menu.add_radiobutton(label=label, variable=self.language_choice, value=code,
                                 command=self._change_language)
        menubar.add_cascade(label="Language / 语言", menu=menu)
        players = tk.Menu(menubar, tearoff=False)
        players.add_command(label=tr("转会可见球员（批量）…"), command=self.do_transfer_visible)
        menubar.add_cascade(label=tr("球员"), menu=players)
        self.root.config(menu=menubar)

    def _change_language(self):
        code = self.language_choice.get()
        if code == LANGUAGE:
            return
        try:
            save_language(code)
            if getattr(sys, "frozen", False):
                os.environ["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
                os.execv(sys.executable, [sys.executable])
            else:
                os.execv(sys.executable, [sys.executable, *sys.argv])
        except OSError as error:
            self.language_choice.set(LANGUAGE)
            messagebox.showerror(tr("错误"), tr("无法切换语言: {error}", error=error), parent=self.root)

    def _style(self):
        s = ttk.Style()
        try: s.theme_use("aqua")
        except tk.TclError: s.theme_use("default")
        s.configure("TButton", font=(".AppleSystemUIFont", 11), padding=0,
                    background=PANEL)
        s.configure("Detail.TButton", background=PANEL2, padding=0)
        s.configure("TCombobox", font=(".AppleSystemUIFont", 11))
        s.configure("Treeview", background="#ffffff", fieldbackground="#ffffff",
                    foreground=TXT, rowheight=32, borderwidth=0,
                    font=(".AppleSystemUIFont", 12))
        s.configure("Treeview.Heading", font=(".AppleSystemUIFont", 11))
        s.map("Treeview", background=[("selected", ACC2)],
              foreground=[("selected", "#ffffff")])

    def _button(self, parent, text, command, width=None):
        # Aqua ttk buttons paint a white rectangular backing on Tk 9.
        # Classic Aqua buttons honor the surrounding highlight background.
        options = dict(text=text, command=command,
                       font=(".AppleSystemUIFont", 11),
                       bg="#e8e8ed", activebackground="#dcdce2",
                       fg=TXT, activeforeground=TXT, relief="flat",
                       highlightbackground=parent.cget("bg"),
                       highlightthickness=0, borderwidth=0, padx=10, pady=2)
        if width is not None:
            options["width"] = width
        return tk.Button(parent, **options)

    # ---------------- UI ----------------
    def _build(self):
        # 顶栏
        top = tk.Frame(self.root, bg=PANEL)
        top.pack(fill="x")
        tk.Label(top, text="FM27", bg=PANEL, fg=ACC,
                 font=(".AppleSystemUIFont", 18, "bold")).pack(side="left", padx=(16,4), pady=10)
        tk.Label(top, text=tr("编辑器"), bg=PANEL, fg=DIM,
                 font=(".AppleSystemUIFont", 13)).pack(side="left", pady=14)
        self.lbl = tk.Label(top, text=tr("初始化…"), bg=PANEL, fg=DIM, font=(".AppleSystemUIFont", 11),
                            wraplength=150 if LANGUAGE == "en" else 0, justify="right")
        self.lbl.pack(side="right", padx=14)

        self._button(top, text=tr("刷新"), command=lambda: self.reload(self.team),
                   width=None if LANGUAGE == "en" else 7).pack(side="right", padx=(6, 16), pady=12)
        self._button(top, text=tr("阵容深度"), command=self.open_depth).pack(side="right", padx=4, pady=12)

        self.search = tk.Entry(top, width=13 if LANGUAGE == "en" else 17, bg=PANEL2, fg=TXT, insertbackground=TXT,
                               relief="flat", highlightthickness=1,
                               highlightbackground="#d2d2d7", highlightcolor=ACC2, font=(".AppleSystemUIFont", 12))
        self.search.pack(side="right", padx=6, pady=12, ipady=3)
        self._ph = tr("搜索球员名或 UID…")
        self.search.insert(0, self._ph); self.search.config(fg="#86868b")
        def _fi(ev):
            if self.search.get() == self._ph:
                self.search.delete(0, "end"); self.search.config(fg=TXT)
        def _fo(ev):
            if not self.search.get():
                self.search.insert(0, self._ph); self.search.config(fg="#86868b")
        self.search.bind("<FocusIn>", _fi)
        self.search.bind("<FocusOut>", _fo)
        self.search.bind("<Return>", lambda e: self.apply_filter())
        tk.Label(top, text=tr("搜索"), bg=PANEL, fg=DIM, font=(".AppleSystemUIFont", 11)).pack(side="right")

        self.teamvar = tk.StringVar()
        self.combo = ttk.Combobox(top, textvariable=self.teamvar, width=18 if LANGUAGE == "en" else 23, state="readonly",
                                  font=(".AppleSystemUIFont", 11))
        self.combo.pack(side="right", padx=(4,10), pady=12)
        self.combo.bind("<<ComboboxSelected>>", self.on_team)

        # 球队搜索（输入即过滤下拉）
        self.tsrch = tk.Entry(top, width=12 if LANGUAGE == "en" else 11, bg=PANEL2, fg=TXT, insertbackground=TXT,
                              relief="flat", highlightthickness=1,
                              highlightbackground="#d2d2d7", highlightcolor=ACC2,
                              font=(".AppleSystemUIFont", 11))
        self.tsrch.pack(side="right", padx=2, pady=12, ipady=3)
        self._tph = tr("筛选球队…")
        self.tsrch.insert(0, self._tph); self.tsrch.config(fg="#86868b")
        def _tfi(ev):
            if self.tsrch.get() == self._tph:
                self.tsrch.delete(0,"end"); self.tsrch.config(fg=TXT)
        def _tfo(ev):
            if not self.tsrch.get():
                self.tsrch.insert(0, self._tph); self.tsrch.config(fg="#86868b")
        self.tsrch.bind("<FocusIn>", _tfi)
        self.tsrch.bind("<FocusOut>", _tfo)
        self.tsrch.bind("<KeyRelease>", self.filter_teams)
        tk.Label(top, text=tr("球队"), bg=PANEL, fg=DIM,
                 font=(".AppleSystemUIFont", 11)).pack(side="right")
        self._button(top, text=tr("俱乐部"), command=self.open_club,
                     width=None if LANGUAGE == "en" else 7).pack(side="right", padx=(6,2), pady=12)

        # 主体
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=(8,12))

        # 左：列表
        left = tk.Frame(body, bg=PANEL)
        left.pack(side="left", fill="both", expand=True)
        cols = ("name","ca","pa","cond","jaded","mor")
        heads = {"name":tr("名字"),"ca":"CA","pa":"PA",
                 "cond":tr("体能"),"jaded":tr("疲劳"),"mor":tr("士气")}
        widths = {"name":260,"ca":52,"pa":52,"cond":70,"jaded":62,"mor":60}
        self.tree = ttk.Treeview(left, columns=cols, show="headings", selectmode="browse")
        for c in cols:
            self.tree.heading(c, text=heads[c], command=lambda cc=c: self.sort_by(cc))
            self.tree.column(c, width=widths[c], anchor="w" if c=="name" else "center")
        sb = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.tag_configure("alternate", background="#f5f5f7")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", lambda e: self.focus_edit())

        # 右：详情
        right = tk.Frame(body, bg=PANEL, width=500 if LANGUAGE == "en" else 470)
        right.pack(side="right", fill="y", padx=(16,0))
        right.pack_propagate(False)
        cvs = tk.Canvas(right, bg=PANEL, highlightthickness=0)
        vsb = ttk.Scrollbar(right, orient="vertical", command=cvs.yview)
        cvs.configure(yscrollcommand=vsb.set)
        cvs.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.detail = tk.Frame(cvs, bg=PANEL)
        self._cvs = cvs
        self._win = cvs.create_window((0,0), window=self.detail, anchor="nw")
        def _cfg(e):
            cvs.configure(scrollregion=cvs.bbox("all"))
            cvs.itemconfig(self._win, width=cvs.winfo_width())
        self.detail.bind("<Configure>", _cfg)
        cvs.bind("<Configure>", lambda e: cvs.itemconfig(self._win, width=e.width))
        def _wheel(e):
            # Toplevel bindings also receive child events. Only the detail
            # canvas and its descendants should scroll the detail pane.
            widget = e.widget
            while widget is not None and widget != cvs:
                widget = getattr(widget, "master", None)
            if widget == cvs and e.delta:
                cvs.yview_scroll(-1 if e.delta > 0 else 1, "units")
                return "break"
        self.root.bind("<MouseWheel>", _wheel, add="+")
        self.placeholder = tk.Label(self.detail, text=tr("← 选择一名球员查看详情"),
                                    bg=PANEL, fg=DIM, font=(".AppleSystemUIFont", 13))
        self.placeholder.pack(expand=True, pady=40)

        # 底栏
        bot = tk.Frame(self.root, bg=PANEL)
        bot.pack(fill="x")
        tk.Label(bot, text=tr("批量操作"), bg=PANEL, fg=DIM,
                 font=(".AppleSystemUIFont", 11)).pack(side="left", padx=(16, 8))
        for text, command in ((tr("CA 提升至 PA"), self.do_maxca),
                              (tr("恢复体能与士气"), self.do_heal),
                              (tr("清除不满"), self.do_clear)):
            self._button(bot, text=text, command=command).pack(side="left", padx=4, pady=10)
        self.status = tk.Label(bot, text="", bg=PANEL, fg=DIM, font=(".AppleSystemUIFont", 11))
        self.status.pack(side="right", padx=14)

    # ---------------- 启动 ----------------
    def boot(self):
        try:
            profile = fmapi.arrays()
            if not profile or not profile["players"][2]:
                self.set_lbl(tr("请在游戏里读档"))
                if self._save_identity is not None:
                    self.root.after(0, self._clear_save)
                return

            identity = fmapi.save_identity(profile)
            if identity == self._save_identity:
                return

            self.set_lbl(tr("已连接 · 载入球队列表…"))
            managed = fmapi.managed_club_teams(profile)
            teams = fmapi.build_team_list(save_key=identity)
            known = {row[0] for row in teams}
            for ptr in managed:
                if ptr not in known and (name := fmapi.club_name(ptr)):
                    rows, _ = fmapi.list_players(ptr)
                    teams.append((ptr, name, len(rows or ()), fmapi.is_women_team(ptr), 0))

            latest = fmapi.arrays()
            if latest and latest["players"][2] and fmapi.save_identity(latest) == identity:
                self.root.after(0, self._open_save, identity, teams, managed)
        except Exception as error:
            self.set_lbl(tr("连接失败: {error}", error=error))
        finally:
            self.root.after(3000, self.connect)

    def _clear_save(self):
        self._save_identity = None
        self._opts = []
        self._vis = []
        self._managed_teams = []
        self.team = 0
        self.teamvar.set("")
        self.combo["values"] = ()
        self.list_request += 1
        self.rows = []
        self.sel = None
        self.loading_player = None
        self.tree.delete(*self.tree.get_children())
        self.clear_detail()
        self.status.config(text="")

    def _open_save(self, identity, teams, managed):
        self._clear_save()
        self._save_identity = identity
        self._opts = teams
        self._managed_teams = managed
        known = {row[0] for row in teams}
        team_ptr = next((ptr for ptr in managed if ptr in known), 0)
        self.show_player(team_ptr, None)
        self.set_lbl(tr("已连接 · {count} 队", count=len(self._vis)))

    def connect(self):
        threading.Thread(target=self.boot, daemon=True).start()

    def set_lbl(self, t):
        self.root.after(0, lambda: self.lbl.config(text=t))
    def set_status(self, t):
        self.root.after(0, lambda: self.status.config(text=t))

    def filter_teams(self, ev=None):
        kw = self.tsrch.get().strip().lower()
        if kw == getattr(self, "_tph", "").lower(): kw = ""
        vis = [t for t in self._opts if not t[3] or t[0] in self._managed_teams]
        if kw:
            vis = [t for t in vis if kw in t[1].lower()]
        self._vis = vis
        self.combo["values"] = [tr("{name}  ({count}人)", name=nm, count=c) for _, nm, c, _, _ in vis]
        if vis:
            self.combo.current(0)
            self.team = vis[0][0]
            self.reload(self.team)

    def show_player(self, team_ptr, player_ptr):
        self.team = team_ptr
        self.tsrch.delete(0, "end")
        self.tsrch.insert(0, self._tph)
        self.tsrch.config(fg=DIM)
        self.search.delete(0, "end")
        self.search.insert(0, self._ph)
        self.search.config(fg=DIM)
        self._vis = [t for t in self._opts if not t[3] or t[0] == team_ptr or t[0] in self._managed_teams]
        self.combo["values"] = [tr("{name}  ({count}人)", name=name, count=count)
                                for _, name, count, _, _ in self._vis]
        index = next((i for i, row in enumerate(self._vis) if row[0] == team_ptr), None)
        if index is None:
            self.teamvar.set(tr("全部球员"))
        else:
            self.combo.current(index)
        self.reload(team_ptr, player_ptr)

    def open_depth(self):
        if not self._save_identity or not self._managed_teams:
            messagebox.showinfo(tr("阵容深度"), tr("请先载入有执教球队的存档"))
            return
        team = self.team if self.team in self._managed_teams else self._managed_teams[0]
        if getattr(self, "depth_view", None) is not None and self.depth_view.winfo_exists():
            if self.depth_view.team == team and self.depth_view.identity == self._save_identity:
                self.depth_view.lift()
                return
            self.depth_view.destroy()
        self.depth_view = DepthView(self, team)

    def open_club(self, team_ptr=None):
        """俱乐部财务/设施编辑窗口"""
        team_ptr = team_ptr if team_ptr is not None else self.team
        if not team_ptr:
            messagebox.showinfo(tr("提示"), tr("请先选择球队")); return
        try:
            info = fmapi.club_block(team_ptr)
            details = fmapi.team_details(team_ptr) if info else {}
        except Exception as e:
            messagebox.showerror(tr("错误"), tr("读取失败: {error}", error=e)); return
        if not info:
            messagebox.showerror(tr("错误"), tr("读不到俱乐部数据（读档了吗？）")); return

        w = tk.Toplevel(self.root)
        w.title(tr("俱乐部 — {name}", name=info.get("name", "?")))
        w.geometry("660x620")
        w.configure(bg=BG)
        w.transient(self.root)

        hd = tk.Frame(w, bg=BG); hd.pack(fill="x", padx=18, pady=(16,6))
        tk.Label(hd, text=info.get("name","?"), bg=BG, fg=TXT,
                 font=(".AppleSystemUIFont", 18, "bold")).pack(anchor="w")
        tk.Label(hd, text=tr("简称 {name} · UID {uid}", name=info.get("short_name", "-"), uid=info.get("uid", 0)),
                 bg=BG, fg=DIM, font=(".AppleSystemUIFont", 11)).pack(anchor="w")

        tabs = ttk.Notebook(w)
        tabs.pack(fill="both", expand=True, padx=16, pady=(6, 12))
        pages = {}
        for title in ("概览", "阵容", "财务", "设施"):
            pages[title] = tk.Frame(tabs, bg=BG)
            tabs.add(pages[title], text=tr(title))

        def sec(page, title):
            f = tk.Frame(pages[page], bg=PANEL2, highlightthickness=1,
                         highlightbackground="#e5e5ea")
            f.pack(fill="x", padx=16, pady=6)
            tk.Label(f, text=tr(title), bg=PANEL2, fg=ACC,
                     font=(".AppleSystemUIFont", 11, "bold")).pack(anchor="w", padx=12, pady=(8,2))
            body = tk.Frame(f, bg=PANEL2); body.pack(fill="x", padx=12, pady=(0,8))
            return body

        def row(parent, label, key, val, hint="", is_money=True):
            label = tr(label)
            r = tk.Frame(parent, bg=PANEL2); r.pack(fill="x", pady=1)
            tk.Label(r, text=label, bg=PANEL2, fg=DIM, width=25 if LANGUAGE == "en" else 10, anchor="w",
                     font=(".AppleSystemUIFont", 11)).grid(row=0, column=0, sticky="w")
            if key is None:
                tk.Label(r, text=str(val), bg=PANEL2, fg=TXT, anchor="w",
                         font=(".AppleSystemUIFont", 12)).grid(row=0, column=1, sticky="w")
                return
            e = tk.Entry(r, width=14, bg=BG, fg=TXT, insertbackground=TXT,
                         relief="flat", highlightthickness=1,
                         highlightbackground="#d2d2d7", highlightcolor=ACC2,
                         font=("Menlo", 12), justify="right")
            if val is not None:
                e.insert(0, str(val))
            e.grid(row=0, column=1, sticky="w", ipady=2)
            def apply():
                try: v = int(float(e.get().replace(",","").replace("£","")))
                except Exception: messagebox.showerror(tr("错误"),tr("请输入数字")); return
                _ok, _lo, _hi = fmapi.check_range(key, v)
                if not _ok:
                    messagebox.showerror(tr("超出安全范围"),
                        tr(RANGE_MESSAGE, label=label, low=_lo, high=_hi, value=v))
                    return
                r2 = fmapi.set_club_field(team_ptr, key, v)
                self.status.config(text=f"{'✅' if r2 else '❌'} {label} → {v:,}")
            self._button(r, text=tr("应用"), command=apply, width=5).grid(row=0, column=2, sticky="w", padx=6)
            if key and not hint:
                _rg = fmapi.field_range(key)
                if _rg: hint = f"({_rg[0]}~{_rg[1]})"
            if hint:
                note = tk.Label(r, text=hint, bg=PANEL2, fg="#86868b", font=(".AppleSystemUIFont", 9))
                if LANGUAGE == "en":
                    note.grid(row=1, column=1, columnspan=2, sticky="w")
                else:
                    note.grid(row=0, column=3, sticky="w")

        b = sec("财务", "账户与预算")
        for k, lbl in [("balance","结余"), ("transfer_budget","转会预算"),
                       ("total_wage_budget","总工资预算"),
                       ("next_season_wage_budget","下季工资预算"),
                       ("wage_budget","当前工资支出")]:
            if k in info:
                value = info[k]
                hint = tr("未设定 · 可输入金额") if k == "next_season_wage_budget" and value is None else ""
                row(b, lbl, k, value, hint)
        if "ticket_price" in info:
            row(b, "票价", None, fmt_money(info["ticket_price"]))
        b = sec("设施", "设施评分（1–20）")
        for k, lbl in [("training","训练设施"), ("youth_facilities","青训设施"),
                       ("youth_coaching","青训教练"), ("youth_recruitment","青训招募")]:
            if k in info:
                row(b, lbl, k, info[k], "", is_money=False)
        if 1 <= info.get("corporate", 0) <= 20:
            row(b, "商务设施", None, info["corporate"])
        b = sec("概览", "俱乐部与所选梯队")
        if info.get("founded"):
            row(b, "成立年份", None, info["founded"])
        if "season_tickets" in info:
            row(b, "季票数", None, f"{info['season_tickets']:,}")
        if details.get("reputation") is not None:
            row(b, "球队声望", None, details["reputation"])
        if stadium := details.get("stadium"):
            b = sec("概览", "球场")
            row(b, "球场", None, stadium["name"])
            for key, label in (("capacity", "容量"), ("seating", "座席"), ("used", "可用容量"),
                               ("expansion", "扩建上限")):
                if 0 < (value := stadium.get(key) or 0) <= 250_000:
                    row(b, label, None, f"{value:,}")
        self.club_roster(pages["阵容"], team_ptr, info)
        tk.Label(w, text="⚠️ " + tr(SAVE_NOTICE), bg=BG, fg="#86868b",
                 font=(".AppleSystemUIFont", 10)).pack(pady=10)

    def club_roster(self, parent, team_ptr, info):
        squads = fmapi.related_squads(info, self._opts)
        if not squads:
            squads = [(team_ptr, 0, 0)]
        pointers = [ptr for ptr, _, _ in squads]
        if team_ptr not in pointers:
            squads.insert(0, (team_ptr, 0, 0))
            pointers.insert(0, team_ptr)
        labels = []
        for index, (ptr, count, _) in enumerate(squads):
            age = fmapi.get_field(ptr, "team", "age_limit", 1)
            label = f"U{age}" if age and 12 <= age <= 30 else (
                tr("一线队") if index == 0 else tr("梯队 {number}", number=index + 1)
            )
            labels.append(tr("{name} · {count} 人", name=label, count=count) if count else label)
        combo = ttk.Combobox(parent, values=labels, state="readonly")
        combo.pack(fill="x", padx=10, pady=8)
        combo.current(pointers.index(team_ptr))

        table_body = tk.Frame(parent, bg=PANEL)
        table_body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        columns = ("name", "ca", "pa", "fitness", "morale")
        table = ttk.Treeview(table_body, columns=columns, show="headings", selectmode="browse")
        for column, label, width in zip(columns, (tr("球员"), "CA", "PA", tr("体能"), tr("士气")), (230, 50, 50, 60, 60)):
            table.heading(column, text=label)
            table.column(column, width=width, anchor="w" if column == "name" else "center",
                         stretch=column == "name")
        scrollbar = ttk.Scrollbar(table_body, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scrollbar.set)
        table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        status = tk.Label(parent, text="", bg=PANEL, fg=DIM, anchor="w")
        status.pack(fill="x", padx=10, pady=(0, 8))
        request = 0

        def load(_event=None):
            nonlocal request
            request += 1
            current = request
            pointer = pointers[combo.current()]
            table.delete(*table.get_children())
            status.config(text=tr("正在读取阵容…"))

            def draw(rows, error=None):
                if not parent.winfo_exists() or current != request:
                    return
                for player in sorted(rows, key=lambda row: (-row["ca"], row["name"])):
                    values = (player["name"], player["ca"], player["pa"],
                              f"{player['cond']/100:.0f}%", player["morale"])
                    table.insert("", "end", iid=str(player["ptr"]), values=values)
                status.config(text=error or (tr("{count} 名球员 · 双击打开详情", count=len(rows))
                                             if rows else tr("没有球员数据")))

            def job():
                try:
                    rows, _ = fmapi.list_players(pointer)
                    self.root.after(0, draw, rows or [])
                except Exception as error:
                    self.root.after(0, draw, [], tr("阵容读取失败：{error}", error=error))

            threading.Thread(target=job, daemon=True).start()

        def open_player(_event):
            if selected := table.selection():
                pointer = pointers[combo.current()]
                parent.winfo_toplevel().destroy()
                self.show_player(pointer, int(selected[0]))

        combo.bind("<<ComboboxSelected>>", load)
        table.bind("<Double-1>", open_player)
        table.bind("<Return>", open_player)
        load()

    def on_team(self, ev=None):
        i = self.combo.current()
        if 0 <= i < len(self._vis):
            self.team = self._vis[i][0]
            self.reload(self.team)

    # ---------------- 列表 ----------------
    def reload(self, team=None, player_ptr=None):
        if team is None: team = self.team
        if player_ptr is None and self.sel and self.sel["team"] == team:
            player_ptr = self.sel["ptr"]
        self.list_request += 1
        request = self.list_request
        self.set_status(tr("读取中…"))

        def draw(rows, total):
            if request != self.list_request:
                return
            self.sel = None
            self.loading_player = None
            self.clear_detail()
            self.rows = rows or []
            self.apply_filter(player_ptr)
            if player_ptr and not self.tree.exists(str(player_ptr)):
                self.set_status(tr("本次列表中没有该球员"))
            elif not self.rows:
                self.set_status(tr("显示 0 人 · 库内 {total:,}", total=total))

        def job():
            try:
                rows, total = fmapi.list_players(team)
                self.root.after(0, draw, rows, total)
            except Exception as e:
                if request == self.list_request:
                    self.set_status(tr("读取失败: {error}", error=e))
        threading.Thread(target=job, daemon=True).start()

    def apply_filter(self, player_ptr=None):
        kw = self.search.get().strip().lower()
        if kw == self._ph.lower(): kw = ""
        data = self.rows
        if kw:
            data = [r for r in data if kw in r["name"].lower() or kw == str(r["uid"])]
        if self.sort_col:
            key = self.sort_col
            try:
                data = sorted(data, key=lambda r: r.get(key, 0), reverse=self.sort_desc)
            except Exception:
                pass
        self.tree.delete(*self.tree.get_children())
        displayed = data[:4000]
        if player_ptr is not None and not any(row["ptr"] == player_ptr for row in displayed):
            wanted = next((row for row in data if row["ptr"] == player_ptr), None)
            if wanted:
                displayed = [wanted, *displayed[:-1]]
        for index, r in enumerate(displayed):
            self.tree.insert("", "end", iid=str(r["ptr"]),
                             tags=("alternate",) if index % 2 else (), values=(
                r["name"], r["ca"], r["pa"],
                f"{r['cond']/100:.0f}%", r["jaded"], r["morale"]))
        self.set_status(tr("显示 {count} / {total} 人", count=len(data), total=len(self.rows)))
        # 自动选中第一行并渲染详情
        ch = self.tree.get_children()
        if ch:
            preferred = str(player_ptr or (self.sel or {}).get("ptr", 0))
            selected = preferred if self.tree.exists(preferred) else ch[0]
            self.tree.selection_set(selected)
            self.tree.focus(selected)
            self.tree.see(selected)
            self.on_select()

    def sort_by(self, col):
        if self.sort_col == col:
            self.sort_desc = not self.sort_desc
        else:
            self.sort_col, self.sort_desc = col, True
        self.apply_filter()

    def focus_edit(self):
        s = self.tree.selection()
        if s: self.on_select()

    # ---------------- 详情 ----------------
    def clear_detail(self):
        for w in self.detail.winfo_children():
            w.destroy()

    def on_select(self, ev=None):
        s = self.tree.selection()
        if not s: return
        ptr = int(s[0])
        if self.loading_player == ptr or (self.sel and self.sel.get("ptr") == ptr):
            return
        self.loading_player = ptr
        self.sel = None
        self.set_status(tr("读取详情…"))

        def draw(data):
            if self.tree.selection() == (str(ptr),):
                self.loading_player = None
                if not data:
                    self.set_status(tr("读不到球员详情"))
                    return
                self.sel = data
                self.render_detail(data)

        def job():
            try:
                d = fmapi.player_full(ptr)
                self.root.after(0, draw, d)
            except Exception as e:
                message = tr("详情失败: {error}", error=e)
                def failed():
                    if self.loading_player == ptr:
                        self.loading_player = None
                        self.set_status(message)
                self.root.after(0, failed)
        threading.Thread(target=job, daemon=True).start()

    def card(self, title):
        f = tk.Frame(self.detail, bg=PANEL2)
        f.pack(fill="x", padx=10, pady=(8,0))
        tk.Label(f, text=title, bg=PANEL2, fg=ACC, font=(".AppleSystemUIFont", 11, "bold"),
                 anchor="w").pack(fill="x", padx=12, pady=(10,6))
        inner = tk.Frame(f, bg=PANEL2)
        inner.pack(fill="x", padx=12, pady=(0,10))
        return inner

    def row(self, parent, label, value, color=TXT, editable=None, key=None, width=9, hint=None):
        r = tk.Frame(parent, bg=PANEL2)
        r.pack(fill="x", pady=3)
        tk.Label(r, text=label, bg=PANEL2, fg=DIM, width=18 if LANGUAGE == "en" else 9, anchor="w",
                 font=(".AppleSystemUIFont", 11)).grid(row=0, column=0, sticky="w")
        if editable is None:
            tk.Label(r, text=str(value), bg=PANEL2, fg=color, anchor="w",
                     wraplength=235 if LANGUAGE == "en" else 0, justify="left",
                     font=(".AppleSystemUIFont", 12)).grid(row=0, column=1, sticky="w")
        else:
            e = tk.Entry(r, bg="#ffffff", fg=TXT, insertbackground=TXT, width=width,
                         relief="flat", font=("Menlo", 12), justify="center",
                         highlightthickness=1, highlightbackground="#d2d2d7",
                         highlightcolor=ACC2)
            e.insert(0, str(editable))
            e.grid(row=0, column=1, sticky="w", ipady=2, padx=(0,4))
            def _wheel(ev, ee=e):
                try: v = int(float(ee.get() or 0))
                except Exception: v = 0
                step = 1 if ev.delta > 0 else -1
                ee.delete(0, "end"); ee.insert(0, str(v + step))
                return "break"
            e.bind("<MouseWheel>", _wheel)
            e.bind("<Shift-MouseWheel>", lambda ev, ee=e: (_wheel_sync(ee, 10 if ev.delta>0 else -10), "break")[1])
            self._button(r, text=tr("应用"), width=5,
                       command=lambda ee=e, kk=key: self.apply_edit(kk, ee)).grid(row=0, column=2, sticky="w")
            e.bind("<Return>", lambda ev, ee=e, kk=key: self.apply_edit(kk, ee))
            # 范围提示 + 原有 hint 并存
            if key:
                _f = key[0] if isinstance(key, tuple) else key
                _rg = fmapi.field_range(_f)
                if _rg:
                    _rg_s = f"({_rg[0]}~{_rg[1]})"
                    hint = f"{_rg_s}  {hint}" if hint else _rg_s
            if hint:
                note = tk.Label(r, text=hint, bg=PANEL2, fg="#86868b", font=(".AppleSystemUIFont", 9))
                if LANGUAGE == "en":
                    note.grid(row=1, column=1, columnspan=2, sticky="w")
                else:
                    note.grid(row=0, column=3, sticky="w", padx=4)
        return r

    def open_attributes(self, player):
        values = player.get("attributes") or {}
        window = tk.Toplevel(self.root)
        window.title(tr("{name} · 球员属性", name=player["name"]))
        window.geometry("610x500" if LANGUAGE == "en" else "520x500")
        window.transient(self.root)
        ttk.Label(window, text=f"{player['name']} · CA {player['ca']} / PA {player['pa']}",
                  font=(".AppleSystemUIFont", 16, "bold")).pack(anchor="w", padx=16, pady=12)
        groups = ttk.Notebook(window)
        groups.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        for title, labels in GROUPS.items():
            page = ttk.Frame(groups, padding=12)
            groups.add(page, text=GROUP_NAMES_EN[title] if LANGUAGE == "en" else title)
            page.columnconfigure((0, 2), weight=1)
            split = (len(labels) + 1) // 2
            for index, (key, label) in enumerate(labels.items()):
                column = 2 * (index // split)
                value = values.get(key)
                text = LABELS_EN[key] if LANGUAGE == "en" else label
                ttk.Label(page, text=text).grid(row=index % split, column=column, sticky="w", pady=5, padx=6)
                ttk.Label(page, text="—" if value is None else str(value), width=4, anchor="e",
                          foreground=GOOD if value is not None and value >= 15 else TXT,
                          font=("Menlo", 13)).grid(row=index % split, column=column + 1, sticky="e", padx=8)

    def render_detail(self, d):
        try: self.placeholder.destroy()
        except Exception: pass
        self.clear_detail()
        # 标题
        h = tk.Frame(self.detail, bg=PANEL)
        h.pack(fill="x", padx=10, pady=(10,4))
        tk.Label(h, text=d["name"], bg=PANEL, fg=TXT, anchor="w",
                 font=(".AppleSystemUIFont", 15, "bold"), wraplength=400,
                 justify="left").pack(fill="x")
        sub = tr("{nation} · {age}岁 · {height}cm · UID {uid}",
                 nation=d.get("nation", "-"), age=d.get("age") or "?",
                 height=d.get("height", "?"), uid=d["uid"])
        tk.Label(h, text=sub, bg=PANEL, fg=DIM, anchor="w",
                 font=(".AppleSystemUIFont", 11)).pack(fill="x")
        actions = tk.Frame(h, bg=PANEL)
        actions.pack(anchor="w", pady=(8, 0))
        self._button(actions, text=tr("详细属性"),
                     command=lambda: self.open_attributes(d)).pack(side="left")
        if d.get("team") == 0 and d.get("contract") == 0:
            self._button(actions, text=tr("签入自由球员…"),
                         command=lambda: self.do_sign(d)).pack(side="left", padx=(8, 0))
        else:
            self._button(actions, text=tr("转会此球员…"),
                         command=lambda: self.do_transfer(d["ptr"])).pack(side="left", padx=(8, 0))
        if d.get("contract") and d.get("team") in self._managed_teams:
            self._button(actions, text=tr("释放为自由身…"),
                         command=lambda: self.do_release(d)).pack(side="left", padx=(8, 0))

        # 能力
        c = self.card(tr("能力"))
        self.row(c, "CA", d["ca"], GOOD, editable=d["ca"], key=("ca", 2))
        self.row(c, "PA", d["pa"], GOOD, editable=d["pa"], key=("pa", 2))

        c = self.card(tr("球员档案"))
        if d.get("club"):
            self.row(c, tr("俱乐部"), d["club"])
        if d.get("birth_date"):
            birthplace = " · " + d["birth_city"] if d.get("birth_city") else ""
            self.row(c, tr("出生"), d["birth_date"] + birthplace)
        self.row(c, tr("国家队"), tr("{caps} 场 / {goals} 球",
                                   caps=d["international_caps"], goals=d["international_goals"]))
        self.row(c, "U21", tr("{caps} 场 / {goals} 球", caps=d["u21_caps"], goals=d["u21_goals"]))
        reputation = d["reputation"]
        self.row(c, tr("声望"), tr("国内 {home} · 当前 {current} · 世界 {world}", **reputation))

        # 状态
        c = self.card(tr("状态"))
        self.row(c, tr("体能"), f"{d['cond']/100:.1f}%", TXT,
                 editable=d["cond"], key=("cond", 2),
                 hint=f"= {d['cond']/100:.1f}%")
        self.row(c, tr("锐度"), d["sharp"], TXT, editable=d["sharp"], key=("sharp", 2))
        self.row(c, tr("疲劳"), d["jaded"], WARN, editable=d["jaded"], key=("jaded", 2, True))
        self.row(c, tr("士气"), d["morale"], TXT, editable=d["morale"], key=("morale", 1))

        # 合同
        ci = d.get("contract_info") or {}
        if "happiness" in d or ci:
            c = self.card(tr("合同"))
            self.row(c, tr("周薪"), fmt_money(ci.get("wage", d.get("wage"))), TXT,
                     editable=ci.get("wage"), key=("wage", 4, False, "contract"),
                     hint="0 ~ 1,000,000")
            exp_txt = ci.get("expires_date") or (f"{ci.get('expires_year')}/?" if ci.get("expires_year") else "-")
            self.row(c, tr("到期"), exp_txt, TXT,
                     editable=ci.get("expires_year"),
                     key=("expires_year", 4),
                     hint=tr("年份 2000~2060（保留原月日）"))
            contract_code = ci.get("contract_type")
            contract_type = fmapi.CONTRACT_TYPES.get(contract_code)
            if contract_type is not None:
                contract_label = tr(contract_type)
            elif contract_code is not None:
                contract_label = tr("类型{code}", code=contract_code)
            else:
                contract_label = "-"
            self.row(c, tr("类型"), contract_label, TXT)
            if ci.get("joined_date"):
                self.row(c, tr("加盟日期"), ci["joined_date"])
            if ci.get("signed_date"):
                self.row(c, tr("签约日期"), ci["signed_date"])
            self.row(c, tr("球衣号"), d.get("squad_number", ci.get("squad_number", "-")), TXT)
            self.row(c, tr("满意度"), d.get("happiness"), GOOD,
                     editable=d.get("happiness"), key=("happiness", 1, False, "contract"))
            self.row(c, tr("出场满意"), d.get("playing_happiness"), TXT,
                     editable=d.get("playing_happiness"), key=("playing_happiness", 1, False, "contract"))

        # 性格
        if d.get("personality"):
            c = self.card(tr("性格"))
            g = tk.Frame(c, bg=PANEL2); g.pack(fill="x")
            columns = 3 if LANGUAGE == "en" else 4
            for i, v in enumerate(d["personality"]):
                nm = tr(PERS_CN[i]) if i < len(PERS_CN) else tr("属性{number}", number=i)
                tk.Label(g, text=f"{nm} {v}", bg=PANEL2,
                         fg=GOOD if v >= 15 else (TXT if v >= 10 else DIM),
                         font=(".AppleSystemUIFont", 11), width=17 if LANGUAGE == "en" else 10,
                         anchor="w").grid(row=i//columns, column=i%columns, sticky="w", padx=1, pady=1)

        # 位置
        if d.get("positions"):
            c = self.card(tr("位置熟练度"))
            grid = tk.Frame(c, bg=PANEL2); grid.pack(fill="x")
            n = 0
            ranked = sorted(enumerate(d["positions"]), key=lambda x: -x[1])
            for i, v in ranked:
                if n >= 8: break
                nm = tr(POS_CN[i]) if i < len(POS_CN) else "?"
                tk.Label(grid, text=f"{nm} {v}", bg=PANEL2,
                         fg=GOOD if v >= 18 else (TXT if v >= 12 else DIM),
                         font=(".AppleSystemUIFont", 11, "bold" if v >= 18 else "normal"),
                         width=23 if LANGUAGE == "en" else 10, anchor="w").grid(
                         row=n//3, column=n%3, sticky="w", pady=1)
                n += 1


        # 价值与伤病
        c = self.card(tr("价值与伤病"))
        self.row(c, tr("身价"), fmt_money(d.get("value")), TXT,
                 editable=d.get("value", 0), key=("transfer_value", 4),
                 hint="0 ~ 500,000,000")
        asking = d.get("asking_price", -1)
        if asking >= 0:
            self.row(c, tr("标价"), fmt_money(asking))
        n_inj = d.get("injury_n")
        if not n_inj:
            self.row(c, tr("伤病"), tr("健康"), GOOD)
        else:
            r = tk.Frame(c, bg=PANEL2); r.pack(fill="x", pady=1)
            tk.Label(r, text=tr("伤病"), bg=PANEL2, fg=DIM, width=18 if LANGUAGE == "en" else 9, anchor="w",
                     font=(".AppleSystemUIFont", 11)).pack(side="left")
            tk.Label(r, text=tr("{count} 处", count=n_inj), bg=PANEL2, fg=BAD, anchor="w",
                     font=(".AppleSystemUIFont", 11, "bold")).pack(side="left")
            self._button(r, text=tr("清除"), command=self.do_clear_injury,
                         width=5).pack(side="right", padx=4)

        self.set_status(tr("就绪"))

    def apply_edit(self, key, entry):
        if not self.sel: return
        try:
            val = int(float(entry.get().strip()))
        except Exception:
            messagebox.showerror(tr("错误"), tr("请输入数字")); return
        spec = key if isinstance(key, tuple) else (key, 2)
        field, size = spec[0], spec[1]
        signed = spec[2] if len(spec) > 2 else False
        target = spec[3] if len(spec) > 3 else "player"
        d = self.sel

        # 到期年份：特殊编码（(year<<16)|dayOfYear），只换高位保留月日
        if field == "expires_year":
            lo, hi = fmapi.CONTRACT_RANGES["expires_year"]
            label = tr("到期年份")
            if not (lo <= val <= hi):
                messagebox.showerror(tr("超出安全范围"),
                    tr(RANGE_MESSAGE, label=label, low=lo, high=hi, value=val))
                return
            ok = fmapi.set_contract_year(d["ptr"], val)
            self.set_status(f"{'✅' if ok else '❌'} {label} → {val}")
            if ok: self.on_select()
            return

        # 身价
        if field == "transfer_value":
            lo, hi = fmapi.CONTRACT_RANGES["transfer_value"]
            label = tr("身价")
            if not (lo <= val <= hi):
                messagebox.showerror(tr("超出安全范围"),
                    tr(RANGE_MESSAGE, label=label, low=f"{lo:,}", high=f"{hi:,}", value=f"{val:,}"))
                return
            ok = fmapi.set_transfer_value(d["ptr"], val)
            self.set_status(f"{'✅' if ok else '❌'} {label} → {val:,}")
            if ok: self.on_select()
            return

        if target == "contract":
            base = d["contract"]
            off = fmapi.LAY["contract"][field]
            if base < 0x10000000:
                messagebox.showerror(tr("错误"), tr("该球员没有合同记录")); return
        else:
            base = d["ptr"]
            fmap = {"ca": "current_ability", "pa": "potential_ability",
                    "cond": "condition", "sharp": "match_sharpness",
                    "jaded": "jadedness", "morale": "morale",
                    "wage": "wage"}
            off = fmapi.LAY["player"][fmap[field]]
        # 范围校验（超范围会崩游戏）
        label = tr(FIELD_LABELS.get(field, field))
        _ok, _lo, _hi = fmapi.check_range(field, val)
        if not _ok:
            messagebox.showerror(tr("超出安全范围"),
                tr(RANGE_MESSAGE, label=label, low=_lo, high=_hi, value=val)
                + "\n\n" + tr("超出范围可能导致游戏崩溃。"))
            return
        r = fmapi.poke(base + off, size, val)
        ok = r.strip().startswith("OK")
        self.set_status(f"{'✅' if ok else '❌'} {label} → {val}")
        if ok:
            self.on_select()

    # ---------------- 批量 ----------------
    def _confirm(self, msg):
        return messagebox.askyesno(tr("确认"), msg + "\n\n" + tr(SAVE_NOTICE))

    def do_maxca(self):
        if not self._confirm(tr("把当前列表里所有 CA < PA 的球员拉到 PA？")): return
        self._batch("maxca")

    def do_heal(self):
        if not self._confirm(tr("当前列表：体能拉满 / 疲劳清零 / 士气 20？")): return
        self._batch("heal")

    def do_clear(self):
        if not self._confirm(tr("当前列表：满意度与出场满意度设为 100？")): return
        self._batch("clear")

    # ---- 单项：清伤病 ----
    def do_clear_injury(self):
        if not self.sel: return
        d = self.sel
        name = d.get("name", tr("该球员"))
        if not self._confirm(tr("清除 {name} 的全部伤病？", name=name)):
            return
        ok = fmapi.clear_injuries(d["ptr"])
        self.set_status(f"{'✅' if ok else '❌'} {tr('清除伤病')}")
        if ok: self.on_select()

    def do_transfer(self, ptr):
        selection = self.tree.selection()
        if selection != (str(ptr),):
            messagebox.showinfo(tr("提示"), tr("请先选择一名球员"))
            return
        row = next((row for row in self.rows if row["ptr"] == ptr), None)
        if row is None:
            messagebox.showinfo(tr("提示"), tr("请先选择一名球员"))
            return
        if self.sel and self.sel["ptr"] == ptr and self.sel.get("contract") == 0:
            try:
                contract = fmapi.get_field(ptr, "player", "contract", 8)
            except OSError:
                contract = None
            if contract == 0:
                messagebox.showinfo(tr("提示"), tr("{name} 没有合同。请在 Football Manager 中向他提供合同。", name=row["name"]))
                return
        TeamPickDialog(self.root, self, [row])

    def do_transfer_visible(self):
        visible = set(self.tree.get_children())
        rows = [row for row in self.rows if str(row["ptr"]) in visible]
        if not rows:
            messagebox.showinfo(tr("提示"), tr("当前列表为空")); return
        TeamPickDialog(self.root, self, rows, bulk=True)

    def do_sign(self, player):
        try:
            today = fmapi.signing_game_date()
            gender = fmapi.get_field(player["ptr"], "player", "gender", 1)
        except (fmapi.TransferError, OSError) as error:
            messagebox.showinfo(tr("签入自由球员…"), str(error), parent=self.root)
            return
        if gender is None:
            messagebox.showinfo(tr("签入自由球员…"), tr("无法核对球员资料"), parent=self.root)
            return
        TeamPickDialog(self.root, self, [player], signing=(today, bool(gender & 0x10)))

    def _sign_player(self, player, team, wage, expires):
        identity = self._save_identity

        def done(ok, error):
            if ok:
                if identity == self._save_identity:
                    self.show_player(team, player["ptr"])
                self.set_status(tr("已签入 {name} 并加入一线队", name=player["name"]))
            else:
                messagebox.showinfo(tr("签入自由球员…"), error or tr("签约未完成"), parent=self.root)

        def job():
            try:
                profile = fmapi.arrays()
                if not profile or fmapi.save_identity(profile) != identity:
                    raise fmapi.TransferError("存档已切换，请重新发起签约")
                signed = fmapi.sign_free_agent(player["ptr"], team, expected_uid=player["uid"], wage=wage, expires=expires)
                self.root.after(0, done, signed, None)
            except (fmapi.TransferError, OSError) as error:
                self.root.after(0, done, False, str(error))

        threading.Thread(target=job, daemon=True).start()

    def do_release(self, player):
        if not self._confirm(tr("解除 {name} 的合同并将其移出俱乐部名单？", name=player["name"])):
            return

        def done(ok, reason):
            if ok:
                self.reload(self.team)
                self.set_status(tr("已释放 {name} 为自由身", name=player["name"]))
            else:
                messagebox.showinfo(tr("释放为自由身…"), reason or tr("解约未完成"), parent=self.root)

        def job():
            try:
                ok = fmapi.release_player(player["ptr"], expected_uid=player["uid"])
                self.root.after(0, done, ok, None)
            except (fmapi.TransferError, OSError) as error:
                self.root.after(0, done, False, str(error))

        threading.Thread(target=job, daemon=True).start()

    def _batch_transfer(self, rows, team_ptr, team_name):
        self.set_status(tr("转会到 {name} 执行中…", name=team_name))

        def done(ok, fail, skipped, reason):
            summary = tr("转会完成：成功 {ok}，失败 {fail}", ok=ok, fail=fail)
            if skipped:
                summary += " · " + tr("未尝试 {count}", count=skipped)
            self.set_status(summary)
            if reason:
                messagebox.showinfo(tr("确认转会"), f"{summary}\n\n{reason}", parent=self.root)
            self.reload(self.team)

        def job():
            ok = fail = 0
            reason = None
            for r in rows:
                try:
                    if fmapi.transfer_player(r["ptr"], team_ptr, expected_uid=r["uid"]):
                        ok += 1
                    else:
                        fail += 1
                except fmapi.TransferError as error:
                    fail += 1
                    if error.stop_batch:
                        reason = str(error)
                        break
                    reason = reason or str(error)
                except OSError:
                    fail += 1
                    reason = tr("游戏连接中断，请先核对两队名单再重试")
                    break
            self.root.after(0, done, ok, fail, len(rows) - ok - fail, reason)
        threading.Thread(target=job, daemon=True).start()

    def _batch(self, kind):
        rows = list(self.rows)
        action = tr(BATCH_LABELS[kind])
        self.set_status(tr("{action} 执行中…", action=action))
        P = fmapi.LAY["player"]; C = fmapi.LAY["contract"]
        def job():
            ok = 0; fail = 0
            for r in rows:
                try:
                    p = r["ptr"]
                    if kind == "maxca":
                        if r["ca"] < r["pa"]:
                            fmapi.poke(p + P["current_ability"], 2, r["pa"]); ok += 1
                    elif kind == "heal":
                        fmapi.poke(p + P["condition"], 2, 10000)
                        fmapi.poke(p + P["jadedness"], 2, (-500) & 0xFFFF)   # -500 = 0xFE0C
                        fmapi.poke(p + P["morale"], 1, 20); ok += 1
                    elif kind == "clear":
                        d = fmapi.player_full(p)
                        if d and d.get("contract", 0) > 0x10000000:
                            c = d["contract"]
                            fmapi.poke(c + C["happiness"], 1, 100)
                            fmapi.poke(c + C["playing_time_happiness"], 1, 100); ok += 1
                except Exception:
                    fail += 1
            self.set_status(tr("{action} 完成：成功 {ok}，失败 {fail}", action=action, ok=ok, fail=fail))
            self.reload(self.team)
        threading.Thread(target=job, daemon=True).start()


def _wheel_sync(entry, delta):
    try: v = int(float(entry.get() or 0))
    except Exception: v = 0
    entry.delete(0, "end"); entry.insert(0, str(v + delta))


class TeamPickDialog:
    """Select a destination for the players listed in the transfer request."""

    def __init__(self, parent, app, rows, *, bulk=False, signing=None):
        self.app = app
        self.rows = tuple(rows)
        self.bulk = bulk
        self.signing = signing
        self.all = []
        self._iid_map = {}
        self.w = tk.Toplevel(parent)
        if signing:
            title = tr("签入自由球员 · {name}", name=rows[0]["name"])
        elif bulk:
            title = tr("批量转会 {count} 名可见球员", count=len(rows))
        else:
            title = tr("转会 {player}（UID {uid}）", player=rows[0]["name"], uid=rows[0]["uid"])
        self.w.title(title)
        self.w.configure(bg=BG)
        self.w.geometry("540x620")
        self.w.transient(parent)

        top = tk.Frame(self.w, bg=PANEL); top.pack(fill="x", padx=12, pady=(12, 6))
        tk.Label(top, text=tr("搜索球队"), bg=PANEL, fg=DIM,
                 font=(".AppleSystemUIFont", 11)).pack(side="left")
        self.q = tk.Entry(top, font=(".AppleSystemUIFont", 12), relief="flat",
                          bg="#ffffff", highlightthickness=1,
                          highlightbackground="#d2d2d7", highlightcolor=ACC)
        self.q.pack(side="left", fill="x", expand=True, padx=(8, 0), ipady=3)
        self.q.bind("<KeyRelease>", self._filter)

        nav = tk.Frame(self.w, bg=PANEL); nav.pack(fill="x", padx=12, pady=(0, 6))
        for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ#":
            tk.Button(nav, text=ch, font=(".AppleSystemUIFont", 9),
                      relief="flat", bg=PANEL, fg=ACC, bd=0,
                      activebackground="#e5e5ea", cursor="pointinghand",
                      command=lambda c=ch: self._jump(c)).pack(side="left")

        wrap = tk.Frame(self.w, bg=PANEL); wrap.pack(fill="both", expand=True, padx=12)
        self.tree = ttk.Treeview(wrap, columns=("name", "rep"), show="headings",
                                 selectmode="browse")
        self.tree.heading("name", text=tr("球队"))
        self.tree.heading("rep", text=tr("声望"))
        self.tree.column("name", width=350, anchor="w")
        self.tree.column("rep", width=90, anchor="e")
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        if not self.signing:
            self.tree.bind("<Double-1>", lambda e: self._ok())

        if self.signing:
            today, _ = self.signing
            end_year = today.year + ((today.month, today.day) >= (6, 30))
            terms = ttk.Frame(self.w, padding=(12, 10))
            terms.pack(fill="x")
            ttk.Label(terms, text=tr("周薪 (£)")).grid(row=0, column=0, sticky="w", padx=(0, 8))
            self.wage = ttk.Entry(terms, width=10)
            self.wage.grid(row=0, column=1, padx=(0, 12))
            ttk.Label(terms, text=tr("到期日（YYYY-MM-DD）")).grid(row=0, column=2, sticky="w", padx=(0, 8))
            self.expires = ttk.Entry(terms, width=13)
            self.expires.grid(row=0, column=3)
            self.expires.insert(0, date(end_year, 6, 30).isoformat())
            ttk.Label(terms, text=tr("金额按英镑每周填写。请在游戏暂停时操作。")).grid(
                row=1, column=0, columnspan=4, sticky="w", pady=(5, 0))

        bot = tk.Frame(self.w, bg=PANEL); bot.pack(fill="x", padx=12, pady=10)
        tk.Button(bot, text=tr("取消"), command=self.w.destroy, relief="flat",
                  bg="#e5e5ea", fg=TXT, font=(".AppleSystemUIFont", 12),
                  padx=18, pady=4, bd=0).pack(side="right", padx=(6, 0))
        tk.Button(bot, text=tr("确认签约" if self.signing else "确认转会"), command=self._ok, relief="flat",
                  bg=ACC, fg="#ffffff", font=(".AppleSystemUIFont", 12, "bold"),
                  padx=18, pady=4, bd=0).pack(side="right")

        self.w.grab_set()
        self._load()
        if self.signing:
            managed = next(iter(self.app._managed_teams), None)
            for iid, (_, team) in self._iid_map.items():
                if team == managed:
                    self.tree.selection_set(iid)
                    self.tree.see(iid)
                    break

    def _load(self):
        try:
            raw = self.app._opts if self.signing else fmapi.build_team_list()
        except Exception:
            raw = []
        seen, items = set(), []
        for t in raw:
            try:
                ptr, name, women, rep = t[0], t[1], t[3], t[4]
            except Exception:
                continue
            if women != (self.signing[1] if self.signing else False):
                continue
            k = (name.lower(), ptr)
            if k in seen:
                continue
            seen.add(k)
            items.append((name, ptr, rep))
        items.sort(key=lambda x: (x[0].lower(), -x[2]))
        self.all = items
        self._fill(items)

    def _fill(self, items):
        self.tree.delete(*self.tree.get_children())
        self._iid_map = {}
        managed = set(self.app._managed_teams) if self.signing else set()
        top = sorted(items, key=lambda x: (x[1] not in managed, -x[2]))[:800]
        top.sort(key=lambda x: x[0].lower())
        for name, ptr, rep in top:
            iid = self.tree.insert("", "end", values=(name, f"{rep:,}"))
            self._iid_map[iid] = (name, ptr)

    def _filter(self, ev=None):
        q = self.q.get().strip().lower()
        self._fill(self.all if not q else [x for x in self.all if q in x[0].lower()])

    def _jump(self, ch):
        for iid in self.tree.get_children():
            nm = self.tree.item(iid, "values")[0]
            if not nm:
                continue
            if (ch == "#" and not nm[0].isalpha()) or nm[0].upper() == ch:
                self.tree.see(iid); self.tree.selection_set(iid); return

    def _ok(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(tr("提示"), tr("请先选择一支球队"), parent=self.w); return
        name, ptr = self._iid_map.get(sel[0], (None, None))
        if not ptr:
            return
        if self.signing:
            return self._confirm_signing(name, ptr)
        if self.bulk:
            message = tr("把列表里可见的 {count} 名球员批量转会到「{name}」？",
                         count=len(self.rows), name=name)
        else:
            player = self.rows[0]
            message = tr("把 {player}（UID {uid}）转会到「{name}」？",
                         player=player["name"], uid=player["uid"], name=name)
        if not messagebox.askyesno(tr("确认"), message + "\n\n" + tr(SAVE_NOTICE),
                                   default=messagebox.NO, parent=self.w):
            return
        self.w.destroy()
        self.app._batch_transfer(self.rows, ptr, name)

    def _confirm_signing(self, name, team):
        today, _ = self.signing
        try:
            wage_text = self.wage.get().strip().replace(",", "")
            if not wage_text.isascii() or not wage_text.isdecimal() or len(wage_text) > 7:
                raise ValueError
            wage = int(wage_text)
            expires_text = self.expires.get().strip()
            expires = date.fromisoformat(expires_text)
            if not 0 <= wage <= 1_000_000 or not today < expires <= date(2200, 12, 31) or expires.isoformat() != expires_text:
                raise ValueError
        except ValueError:
            messagebox.showinfo(tr("签入自由球员…"), tr("请输入有效周薪和日期（YYYY-MM-DD），到期日须晚于存档中的今天。"), parent=self.w)
            return
        player = self.rows[0]
        message = tr("将 {player} 签入 {team} 一线队，周薪 £{wage:,}，合同到期日 {expires}？",
                     player=player["name"], team=name, wage=wage, expires=expires.isoformat())
        if messagebox.askyesno(tr("确认签约"), message + "\n\n" + tr(SAVE_NOTICE), default=messagebox.NO, parent=self.w):
            self.w.destroy()
            self.app._sign_player(player, team, wage, expires)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
