"""The managed club's tactical depth and recruitment window."""

import heapq
import threading
import tkinter as tk
from tkinter import ttk

import fmapi
from localization import tr
from squad_depth import MIN_POSITION, asking_cost, depth_chart, fit, position_ratings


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

        toolbar = ttk.Frame(self, padding=(12, 10))
        toolbar.pack(fill="x")
        self.heading = ttk.Label(toolbar, text=tr("当前战术"))
        self.heading.pack(side="left")
        self.reload = ttk.Button(toolbar, text=tr("读取当前战术"), command=self._refresh)
        self.reload.pack(side="right")

        self.depth = self._table(
            (("with", "有球", 100), ("without", "无球", 100), ("first", "建议首发", 220),
             ("backup", "建议替补", 220), ("options", "可用人选", 90), ("gap", "深度", 100)), 11)
        self.depth.tag_configure("gap", foreground="#a33932")
        self.depth.bind("<<TreeviewSelect>>", self._slot_changed)

        filters = ttk.Frame(self, padding=(12, 10))
        filters.pack(fill="x")
        ttk.Label(filters, text=tr("最高转会费参考 (£)")).pack(side="left", padx=(0, 4))
        self.max_fee = ttk.Entry(filters, width=12)
        self.max_fee.pack(side="left", padx=(0, 12))
        self.free = tk.BooleanVar(self)
        ttk.Checkbutton(filters, text=tr("只看自由身"), variable=self.free).pack(side="left")
        self.search = ttk.Button(filters, text=tr("为所选位置找人"), command=self._search, state="disabled")
        self.search.pack(side="right")

        self.results = self._table(
            (("name", "球员", 180), ("club", "俱乐部", 160), ("ratings", "有球 / 无球熟练度", 120),
             ("physical", "速度 / 加速 / 耐力", 125), ("fit", "适配分", 70), ("fee", "转会费参考", 110)), 6,
            expand=True)
        self.results.bind("<Double-1>", self._open_candidate)
        self.status = ttk.Label(self, padding=(12, 9), wraplength=760)
        self.status.pack(fill="x")
        self._refresh()

    def _table(self, columns, height, expand=False):
        frame = ttk.Frame(self, padding=(12, 0))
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

    def _slot_changed(self, _event=None):
        active = bool(self.depth.selection()) and not self.reload.instate(["disabled"])
        self.search.state(["!disabled" if active else "disabled"])

    def _refresh(self):
        self.tactic = None
        self.depth.delete(*self.depth.get_children())
        self._clear_results()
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
        return tactic, depth_chart(tactic[1], roster), len(roster)

    def _show_depth(self, data):
        self.tactic, depth, size = data
        number, slots = self.tactic
        self.heading.config(text=tr("当前战术 · 第 {number} 套", number=number))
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
        tactic = self.tactic
        slot = tactic[1][int(selected[0])]
        self._clear_results()
        self._run("正在从当前存档筛选球员…", lambda profile: self._find(profile, tactic, slot, ceiling, free_only),
                  lambda rows: self._show_candidates(slot, rows))

    def _find(self, profile, tactic, slot, ceiling, free_only):
        if fmapi.current_tactic(profile, self.team) != tactic:
            raise RuntimeError(tr("战术已改变，请先读取当前战术"))
        club = fmapi.club_ptr(self.team)
        if not club:
            raise RuntimeError(tr("读不到俱乐部数据（读档了吗？）"))
        women = fmapi.is_women_team(self.team)

        def ranked():
            for player in fmapi.scouting_players(women, slot, MIN_POSITION):
                if player["team"] == self.team or player["owner_club"] == club or (free_only and not player["free"]):
                    continue
                fee = asking_cost(player)
                if ceiling is not None and (fee is None or fee > ceiling):
                    continue
                ratings = position_ratings(player, slot)
                if score := fit(player, slot, ratings):
                    yield score, ratings, fee, player

        key = lambda row: (row[0], min(row[1]), row[2] is not None, -(row[2] or 0), -row[3]["uid"])
        rows, seen, clubs = [], set(), {0: (0, "")}
        for score, ratings, fee, player in heapq.nlargest(150, ranked(), key=key):
            team, uid = player["team"], player["uid"]
            if uid in seen:
                continue
            if team not in clubs:
                clubs[team] = fmapi.club_ptr(team), fmapi.club_name(team)
            if clubs[team][0] == club:
                continue
            live = fmapi.dump_player(player["ptr"])
            if not live or live["uid"] != uid or live["team"] != team:
                continue
            seen.add(uid)
            rows.append((score, ratings, fee, player, live["name"], clubs[team][1]))
            if len(rows) == 25:
                break
        if fmapi.current_tactic(profile, self.team) != tactic:
            raise RuntimeError(tr("战术已改变，请先读取当前战术"))
        return rows

    def _show_candidates(self, slot, rows):
        for score, ratings, fee, player, name, club in rows:
            iid = str(player["uid"])
            self.candidates[iid] = player
            physical = " / ".join(str(player["attributes"].get(key, "—"))
                                  for key in ("pace", "acceleration", "stamina"))
            self.results.insert("", "end", iid=iid, values=(name, club or (tr("自由身") if player["free"] else "—"),
                f"{ratings[0]} / {ratings[1]}", physical, score, "—" if fee is None else f"£{fee:,}"))
        with_ball, without_ball = map(_position_label, slot)
        self.status.config(text=tr("{with_ball} → {without_ball} · {count} 名候选。费用参考游戏标价或身价，加盟意愿需在游戏内确认。",
                                   with_ball=with_ball, without_ball=without_ball, count=len(rows)))

    def _open_candidate(self, event):
        if self.app._save_identity != self.identity:
            return
        player = self.candidates.get(self.results.identify_row(event.y))
        if player:
            self.app.show_player(player["team"], player["ptr"])
            self.destroy()
