"""The managed club's tactical depth and recruitment window."""

import threading
import tkinter as tk
from tkinter import ttk

import fmapi
from localization import tr
from squad_depth import (BENCH_SIZE, MIN_POSITION, asking_cost, depth_chart, fit, lineup_suggestion,
                         position_ratings, recruitment_limits)


def _position_label(placement):
    position, side = placement
    return f"{position} ({side})" if side else position


class DepthView(tk.Toplevel):
    def __init__(self, app, team):
        super().__init__(app.root)
        self.app = app
        self.team = team
        self.identity = app._save_identity
        self.tactic = None
        self.candidates = {}
        self.title(tr("阵容深度"))
        self.transient(app.root)
        self.geometry("970x680")
        self.minsize(790, 600)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)
        depth_tab = ttk.Frame(self.notebook)
        lineup_tab = ttk.Frame(self.notebook)
        self.notebook.add(depth_tab, text=tr("阵容深度"))
        self.notebook.add(lineup_tab, text=tr("首发 / 替补 / 轮换"))

        toolbar = ttk.Frame(depth_tab, padding=(12, 10))
        toolbar.pack(fill="x")
        self.heading = ttk.Label(toolbar, text=tr("当前战术"))
        self.heading.pack(side="left")
        self.reload = ttk.Button(toolbar, text=tr("读取当前战术"), command=self._refresh)
        self.reload.pack(side="right")

        self.depth = self._table(
            (("with", "有球", 100), ("without", "无球", 100), ("first", "建议首发", 220),
             ("backup", "建议替补", 220), ("options", "可用人选", 90), ("gap", "深度", 100)), 11, parent=depth_tab)
        self.depth.tag_configure("gap", foreground="#a33932")
        self.depth.bind("<<TreeviewSelect>>", self._slot_changed)

        filters = ttk.Frame(depth_tab, padding=(12, 10))
        filters.pack(fill="x")
        ttk.Label(filters, text=tr("最高转会费参考 (£)")).pack(side="left", padx=(0, 4))
        self.max_fee = ttk.Entry(filters, width=12)
        self.max_fee.pack(side="left", padx=(0, 12))
        self.free = tk.BooleanVar(self)
        ttk.Checkbutton(filters, text=tr("只看自由身"), variable=self.free).pack(side="left", padx=(0, 12))
        self.realistic = tk.BooleanVar(self, value=True)
        ttk.Checkbutton(filters, text=tr("现实优先"), variable=self.realistic).pack(side="left")
        self.copy_name = ttk.Button(filters, text=tr("复制姓名"), command=self._copy_candidate_name, state="disabled")
        self.copy_name.pack(side="right")
        self.search = ttk.Button(filters, text=tr("为所选位置找人"), command=self._search, state="disabled")
        self.search.pack(side="right", padx=(0, 8))

        self.status = ttk.Label(depth_tab, padding=(12, 9), wraplength=740)
        self.status.pack(side="bottom", fill="x")

        self.results = self._table(
            (("name", "球员", 180), ("club", "俱乐部", 160), ("ratings", "有球 / 无球熟练度", 120),
             ("physical", "速度 / 加速 / 耐力", 125), ("fit", "适配分", 70), ("fee", "转会费参考", 110)), 3,
            expand=True, parent=depth_tab)
        self.results.bind("<Double-1>", self._open_candidate)
        self.results.bind("<<TreeviewSelect>>", self._candidate_selection_changed)
        self.results.bind("<Command-c>", self._copy_candidate_name)
        self._build_lineup_tab(lineup_tab)
        self._refresh()

    def _build_lineup_tab(self, tab):
        top = ttk.Frame(tab, padding=(12, 10))
        top.pack(fill="x")
        self.lineup_heading = ttk.Label(top, text=tr("当前战术"))
        self.lineup_heading.pack(side="left")
        ttk.Button(top, text=tr("读取当前战术"), command=self._refresh).pack(side="right")

        columns = ttk.Frame(tab, padding=(12, 0))
        columns.pack(fill="both", expand=True)
        columns.columnconfigure((0, 1), weight=1, uniform="lineup")
        columns.rowconfigure((1, 3), weight=1)
        player_columns = (("pos", "位置", 104), ("name", "球员", 160), ("fit", "适配分", 58),
                          ("cond", "体能", 54), ("sharp", "锐度", 58))
        self.starters = self._lineup_table(columns, 0, 0, "建议首发（首发 11 人）", player_columns)
        self.rotation = self._lineup_table(columns, 0, 1, "轮换首发", player_columns)
        self.bench = self._lineup_table(
            columns, 2, 0, "替补席",
            (("pos", "位置", 110), ("name", "球员", 200), ("fit", "适配分", 60),
             ("cond", "体能", 56), ("sharp", "锐度", 60), ("source", "来源", 100)), columnspan=2)

        self.rested = ttk.Label(tab, padding=(12, 6), wraplength=920, justify="left")
        self.rested.pack(fill="x")
        ttk.Label(tab, padding=(12, 4), wraplength=920, justify="left", foreground="#555555",
                  text=tr("仅在编辑器中显示的建议，不会写入游戏的首发或替补名单。按位置熟练度、关键属性和 CA 计算；"
                          "伤员不列入。体能和锐度仅供参考，不参与排序；未计入停赛和近期表现。")).pack(fill="x")

    def _lineup_table(self, parent, row, column, title, columns, columnspan=1):
        ttk.Label(parent, text=tr(title), padding=(4, 2)).grid(row=row, column=column, columnspan=columnspan,
                                                             sticky="w")
        frame = ttk.Frame(parent, padding=(2, 0))
        frame.grid(row=row + 1, column=column, columnspan=columnspan, sticky="nsew")
        table = ttk.Treeview(frame, columns=[key for key, _, _ in columns], show="headings",
                             selectmode="browse", height=11)
        for key, label, width in columns:
            table.heading(key, text=tr(label))
            table.column(key, width=width, minwidth=40, stretch=key == "name", anchor="w")
        table.pack(fill="both", expand=True)
        return table

    def _table(self, columns, height, expand=False, parent=None):
        frame = ttk.Frame(self if parent is None else parent, padding=(12, 0))
        frame.pack(fill="both", expand=expand)
        table = ttk.Treeview(frame, columns=[key for key, _, _ in columns], show="headings",
                             selectmode="browse", height=height)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        for key, label, width in columns:
            table.heading(key, text=tr(label))
            table.column(key, width=width, minwidth=48)
        scroll.pack(side="right", fill="y")
        table.pack(side="left", fill="both", expand=True)
        return table

    def _run(self, message, job, show):
        self.reload.state(["disabled"])
        self.search.state(["disabled"])
        self.status.config(text=tr(message))

        def checked_profile():
            profile = fmapi.arrays()
            if not profile or fmapi.save_identity(profile) != self.identity:
                raise RuntimeError(tr("存档已切换，请重新打开阵容深度"))
            return profile

        def done(data, error):
            if not self.winfo_exists():
                return
            self.reload.state(["!disabled"])
            if error:
                self.status.config(text=tr("读取失败: {error}", error=error))
            else:
                show(data)
            self._slot_changed()

        def worker():
            try:
                data = job(checked_profile())
                checked_profile()
                self.app.root.after(0, done, data, None)
            except Exception as error:
                self.app.root.after(0, done, None, error)

        threading.Thread(target=worker, daemon=True).start()

    def _clear_results(self):
        self.candidates.clear()
        self.results.delete(*self.results.get_children())
        self._candidate_selection_changed()

    def _candidate_selection_changed(self, _event=None):
        self.copy_name.state(["!disabled" if self.results.selection() else "disabled"])

    def _copy_candidate_name(self, _event=None):
        selected = self.results.selection()
        if selected:
            name = self.results.set(selected[0], "name")
            self.clipboard_clear()
            self.clipboard_append(name)
            self.status.config(text=tr("已复制姓名：{name}", name=name))
        return "break"

    def _slot_changed(self, _event=None):
        active = bool(self.depth.selection()) and not self.reload.instate(["disabled"])
        self.search.state(["!disabled" if active else "disabled"])

    def _refresh(self):
        self.tactic = None
        self.depth.delete(*self.depth.get_children())
        self._clear_results()
        for table in (self.starters, self.bench, self.rotation):
            table.delete(*table.get_children())
        self.rested.config(text="")
        self.lineup_heading.config(text=tr("当前战术"))
        self.heading.config(text=tr("当前战术"))
        self._run("正在读取战术和一线队…", self._load_depth, self._show_depth)

    def _load_depth(self, profile):
        tactic = fmapi.current_tactic(profile, self.team)
        if tactic is None:
            raise RuntimeError(tr("读不到完整的双阶段站位，请在游戏中应用战术并离开战术页面后重试"))
        rows, _ = fmapi.list_players(self.team)
        if rows is None:
            raise RuntimeError(tr("没有球员数据"))
        roster = []
        for row in rows:
            player = fmapi.dump_player(row["ptr"])
            if player and player["uid"] == row["uid"] and player["team"] == self.team:
                player["injury_n"] = fmapi.injury_count(row["ptr"])
                roster.append(player)
        if len(roster) != len(rows) or fmapi.current_tactic(profile, self.team) != tactic:
            raise RuntimeError(tr("阵容或战术在读取时发生变化，请刷新"))
        depth = depth_chart(tactic[1], roster)
        return tactic, depth, len(roster), lineup_suggestion(tactic[1], roster, depth), roster

    def _show_depth(self, data):
        self.tactic, depth, size, lineup, roster = data
        number, slots = self.tactic
        self.heading.config(text=tr("当前战术 · 第 {number} 套", number=number))
        self._show_lineup(slots, lineup, roster)
        for index, (slot, (first, backup, count)) in enumerate(zip(slots, depth)):
            gap = "缺首发" if first is None else "缺专职替补" if backup is None else "两人覆盖"
            self.depth.insert("", "end", iid=str(index), tags=("gap",) if not backup else (), values=(
                *map(_position_label, slot), first["name"] if first else "—", backup["name"] if backup else "—",
                count, tr(gap)))
        uncovered = next((idx for idx, (first, _, _) in enumerate(depth) if first is None), None)
        if uncovered is None:
            uncovered = next((idx for idx, (_, backup, _) in enumerate(depth) if backup is None), 0)
        self.depth.selection_set(str(uncovered))
        self.status.config(text=tr("已分析 {count} 人。首发和替补不重复，伤员未列入分配。", count=size))

    def _show_lineup(self, slots, lineup, roster):
        number = self.tactic[0]
        self.lineup_heading.config(text=tr("当前战术 · 第 {number} 套", number=number))
        for table in (self.starters, self.bench, self.rotation):
            table.delete(*table.get_children())

        def condition(player):
            cond, sharp = player.get("cond"), player.get("sharp")
            return ("—" if cond is None else f"{cond / 100:.0f}%",
                    "—" if sharp is None else f"{sharp / 100:.0f}%")

        def slot_text(slot):
            if slot is None:
                return "—"
            with_ball, without_ball = map(_position_label, slot)
            return with_ball if with_ball == without_ball else f"{with_ball} → {without_ball}"

        for table, rows in ((self.starters, lineup["starters"]), (self.rotation, lineup["rotation"])):
            for index, (slot, player, score) in enumerate(rows):
                table.insert("", "end", iid=str(index), values=(
                    slot_text(slot), player["name"] if player else "—", score if player else "—",
                    *(condition(player) if player else ("—", "—"))))
        sources = {"backup": tr("建议替补"), "squad": tr("其他球员")}
        for index, (slot, player, score, source) in enumerate(lineup["bench"]):
            self.bench.insert("", "end", iid=str(index), values=(
                slot_text(slot), player["name"], score or "—", *condition(player), sources[source]))
        rested = "、".join(player["name"] for player in lineup["rested"]) or "—"
        injured = len({player["uid"] for player in roster if player.get("injury_n")})
        self.rested.config(text=tr("替补席 {bench} / {size} 人 · 伤员 {injured} 人未列入 · 轮换时休息的建议首发：{rested}",
                                   bench=len(lineup["bench"]), size=BENCH_SIZE, injured=injured, rested=rested))

    def _search(self):
        selected = self.depth.selection()
        if not selected or not self.tactic:
            return
        maximum = self.max_fee.get().strip().replace(",", "")
        if maximum and (not maximum.isascii() or not maximum.isdecimal() or len(maximum) > 10):
            self.status.config(text=tr("请输入整数英镑，例如 150000"))
            return
        ceiling = int(maximum) if maximum else None
        free_only = self.free.get()
        realistic = self.realistic.get()
        tactic = self.tactic
        slot = tactic[1][int(selected[0])]
        self._clear_results()
        self._run("正在从当前存档筛选球员…",
                  lambda profile: self._find(profile, tactic, slot, ceiling, free_only, realistic),
                  lambda rows: self._show_candidates(slot, rows, realistic))

    def _find(self, profile, tactic, slot, ceiling, free_only, realistic=True):
        if fmapi.current_tactic(profile, self.team) != tactic:
            raise RuntimeError(tr("战术已改变，请先读取当前战术"))
        club = fmapi.club_ptr(self.team)
        if not club:
            raise RuntimeError(tr("读不到俱乐部数据（读档了吗？）"))
        women = fmapi.is_women_team(self.team)
        max_ca, max_reputation, home_nation = 200, None, 0
        if realistic:
            roster, _ = fmapi.list_players(self.team)
            if roster is None:
                raise RuntimeError(tr("没有球员数据"))
            team_reputation = fmapi.get_field(self.team, "team", "reputation", 2)
            max_ca, max_reputation = recruitment_limits(roster, team_reputation)
            if team_reputation and team_reputation < 6000:
                nation = fmapi.club_nation(club)
                if nation and fmapi.nation_name(nation):
                    home_nation = nation

        def ranked():
            for player in fmapi.scouting_players(women, slot, MIN_POSITION):
                if (player["team"] == self.team or player["owner_club"] == club or player["ca"] > max_ca
                        or (free_only and not player["free"])):
                    continue
                fee = asking_cost(player)
                if ceiling is not None and (fee is None or fee > ceiling):
                    continue
                ratings = position_ratings(player, slot)
                if score := fit(player, slot, ratings):
                    yield score, ratings, fee, player

        key = lambda row: (row[0], min(row[1]), row[2] is not None, -(row[2] or 0), -row[3]["uid"])
        rows, other_markets, seen = [], [], set()
        team_clubs, club_reputations, club_names, club_nations = {0: 0}, {}, {0: ""}, {}
        for score, ratings, fee, player in sorted(ranked(), key=key, reverse=True):
            team, uid = player["team"], player["uid"]
            if uid in seen:
                continue
            if team not in team_clubs:
                team_clubs[team] = fmapi.club_ptr(team)
            current_club = team_clubs[team]
            if current_club == club:
                continue
            employer = player["owner_club"] or current_club
            if max_reputation is not None and employer:
                if employer not in club_reputations:
                    club_reputations[employer] = fmapi.club_team_reputation(employer)
                reputation = club_reputations[employer]
                if reputation is not None and reputation > max_reputation:
                    continue
            local = True
            if home_nation and current_club:
                if current_club not in club_nations:
                    club_nations[current_club] = fmapi.club_nation(current_club)
                local = club_nations[current_club] == home_nation
                if not local and len(other_markets) == 25:
                    continue
            live = fmapi.dump_player(player["ptr"])
            if not live or live["uid"] != uid or live["team"] != team:
                continue
            if home_nation and not current_club:
                local = live["nation_pointer"] == home_nation
                if not local and len(other_markets) == 25:
                    continue
            seen.add(uid)
            if team not in club_names:
                club_names[team] = fmapi.club_name(team)
            (rows if local else other_markets).append((score, ratings, fee, player, live["name"], club_names[team]))
            if len(rows) == 25:
                break
        if fmapi.current_tactic(profile, self.team) != tactic:
            raise RuntimeError(tr("战术已改变，请先读取当前战术"))
        return (rows + other_markets)[:25]

    def _show_candidates(self, slot, rows, realistic):
        for score, ratings, fee, player, name, club in rows:
            iid = str(player["uid"])
            self.candidates[iid] = player
            physical = " / ".join(str(player["attributes"].get(key, "—"))
                                  for key in ("pace", "acceleration", "stamina"))
            self.results.insert("", "end", iid=iid, values=(name, club or (tr("自由身") if player["free"] else "—"),
                f"{ratings[0]} / {ratings[1]}", physical, score, "—" if fee is None else f"£{fee:,}"))
        with_ball, without_ball = map(_position_label, slot)
        if realistic and not rows:
            self.status.config(text=tr("现实优先没有找到符合条件的球员。可放宽费用条件，或取消「现实优先」搜索全库。"))
            return
        self.status.config(text=tr("{with_ball} → {without_ball} · {count} 名候选。费用参考游戏标价或身价，加盟意愿需在游戏内确认。",
                                   with_ball=with_ball, without_ball=without_ball, count=len(rows)))

    def _open_candidate(self, event):
        if self.app._save_identity != self.identity:
            return
        player = self.candidates.get(self.results.identify_row(event.y))
        if player:
            self.app.show_player(player["team"], player["ptr"])
            self.destroy()
