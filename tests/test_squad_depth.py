import random
import struct
import unittest
from datetime import date
from itertools import permutations
from types import SimpleNamespace
from unittest.mock import Mock, patch

import fmapi
from depth_view import DepthView
from squad_depth import _maximum_assignment, best_slot_fit, depth_chart, fit, position_ratings, recruitment_limits


def tactic_record():
    block = bytearray(0x7BF)
    # Three central forwards in possession. The two outer forwards swap sides
    # on their way back to attacking midfield in the other phase.
    with_ball = (1, 0x100010, 0x10, 0x200010, 0x80, 0x200, 0x400, 0x100,
                 0x104000, 0x4000, 0x204000)
    without_ball = (1, 8, 0x100010, 0x10, 0x200010, 4, 0x100080, 0x200080,
                    0x102000, 0x2000, 0x202000)
    for start, positions in ((0x120, with_ball), (0x440, without_ball)):
        for index, value in enumerate(positions):
            struct.pack_into("<I", block, start + index * 0x48, value)
    block[0x7B4:0x7BF] = bytes((0, 2, 3, 4, 6, 1, 7, 5, 10, 9, 8))
    return bytes(block)


class SquadDepthTests(unittest.TestCase):
    def test_signing_sends_exact_terms_and_supports_a_read_only_preflight(self):
        with patch.object(fmapi, "send", side_effect=("OK ready\n", "OK signed\n")) as send:
            args = {"expected_uid": 10, "wage": 950, "expires": date(2027, 6, 30)}
            self.assertTrue(fmapi.sign_free_agent(0x11000000, 0x12000000, dry_run=True, **args))
            self.assertTrue(fmapi.sign_free_agent(0x11000000, 0x12000000, **args))
            self.assertEqual([call.args[0] for call in send.call_args_list], [
                f"SIGNCHECK 11000000 12000000 10 950 {(2027 << 16) | 181}",
                f"SIGN 11000000 12000000 10 950 {(2027 << 16) | 181}",
            ])
            with self.assertRaises(fmapi.TransferError):
                fmapi.sign_free_agent(0x11000000, 0x12000000, **dict(args, wage=-1))
            self.assertEqual(send.call_count, 2)

    def test_unset_next_season_budget_is_visible_and_can_receive_an_amount(self):
        team, club, finance = 0x11000000, 0x12000000, 0x13000000
        address = finance + fmapi.NEXT_SEASON_WAGE_OFFSET
        finance_field = club + fmapi.LAY["club"]["finance"]
        memory = {finance_field: struct.pack("<Q", finance), address: struct.pack("<i", -1)}

        def poke(at, size, value):
            self.assertEqual((at, size), (address, 4))
            memory[at] = struct.pack("<i", value)
            return "OK"

        with patch.multiple(fmapi, club_ptr=lambda _: club, get_str=lambda *_: "Cheltenham Town",
                            arrays=lambda: {"corporate_offset": 0}, peek=lambda at, _: memory.get(at),
                            _next_season_wage_budget_address=lambda *_: address, poke=Mock(side_effect=poke)):
            self.assertIsNone(fmapi.club_block(team)["next_season_wage_budget"])
            self.assertFalse(fmapi.set_club_field(team, "next_season_wage_budget", -1))
            self.assertTrue(fmapi.set_club_field(team, "next_season_wage_budget", 52000))
            self.assertEqual(fmapi.club_block(team)["next_season_wage_budget"], 52000)
            memory[address] = struct.pack("<i", -2)
            self.assertNotIn("next_season_wage_budget", fmapi.club_block(team))
            self.assertFalse(fmapi.set_club_field(team, "next_season_wage_budget", 53000))
            fmapi.poke.assert_called_once_with(address, 4, 52000)

    def test_release_checks_prepared_selection_before_sending_write(self):
        team, club, player, root, manager, entry = (0x11000000 + i * 0x10000 for i in range(6))
        slots = [0xFFFFFFFF] * 26
        slots[5] = 77
        profile = {"gp_base": 0x160000000, "players": (0, 0, 12)}

        def peek(addr, size):
            if addr == team + fmapi.LAY["tactics"]["team_id"]:
                return struct.pack("<i", 490)
            self.assertEqual(addr, entry + 0x1000 + fmapi.LAY["selection"]["slots"])
            self.assertEqual(size, 104)
            return struct.pack("<26I", *slots)

        with patch.multiple(fmapi, arrays=lambda: profile, _game_plugin_uuid=lambda _: fmapi.TACTIC_BUILD,
                            get_field=lambda _, section, field, size: {"team": team, "uid": 9}[field],
                            managed_club_teams=lambda _: [team], club_ptr=lambda _: club,
                            _read_uint=lambda address, size: 77 if size == 4 else root,
                            _pointer_vector=lambda address, _: (team,) if address == club + 0x18 else (manager,),
                            _team_tactic_entry=lambda *_: entry, peek=peek, send=Mock(return_value="OK moved\n")):
            with self.assertRaises(fmapi.TransferError):
                fmapi.release_player(player, expected_uid=9)
            fmapi.send.assert_not_called()
            slots[5] = 0xFFFFFFFF
            self.assertTrue(fmapi.release_player(player, expected_uid=9))
            fmapi.send.assert_called_once_with(f"RELEASE {player:x} {team:x} 9")

    def test_transfer_never_falls_back_to_pointer_writes_on_an_older_bridge(self):
        with patch.multiple(fmapi, send=Mock(return_value="ERR unknown\n"), poke=Mock()):
            with self.assertRaises(fmapi.TransferError) as failure:
                fmapi.transfer_player(0x11000000, 0x12000000, expected_uid=9)
            self.assertTrue(failure.exception.stop_batch)
            fmapi.send.assert_called_once_with("MOVE2 11000000 12000000 9")
            fmapi.poke.assert_not_called()

    def test_copy_candidate_name_preserves_the_displayed_text(self):
        view = Mock()
        view.results.selection.return_value = ("9",)
        view.results.set.return_value = "Ángelo Jasiel Balanta"
        self.assertEqual(DepthView._copy_candidate_name(view), "break")
        view.results.set.assert_called_once_with("9", "name")
        view.clipboard_clear.assert_called_once_with()
        view.clipboard_append.assert_called_once_with("Ángelo Jasiel Balanta")
        view.reset_mock()
        view.results.selection.return_value = ()
        DepthView._copy_candidate_name(view)
        view.clipboard_clear.assert_not_called()
        view.clipboard_append.assert_not_called()

    def test_recruitment_limits_scale_to_club(self):
        low = [{"ca": ca} for ca in (140, 80, 75, 74, 72, 70, 69, 68, 67, 66, 65)]
        high = [{"ca": 170}] * 11
        self.assertEqual(recruitment_limits(low, 3000), (88, 3650))
        self.assertEqual(recruitment_limits(high, 8500), (188, 10200))
        self.assertEqual(recruitment_limits([], None), (200, None))

    def test_realistic_search_checks_ability_and_parent_club_before_shortlisting(self):
        slot = (("ST", ""), ("AMC", ""))
        tactic = (1, (slot,))
        attrs = dict.fromkeys(fmapi.LAY["player"]["attributes"], 12)
        base = {"team": 20, "owner_club": 30, "ca": 78, "value": 100, "asking_price": 100,
                "free": False, "positions": [20] * 15, "attributes": attrs}
        candidates = [dict(base, uid=uid, ptr=uid, owner_club=40, ca=85) for uid in range(1, 151)]
        candidates += [dict(base, uid=151, ptr=151, ca=140), dict(base, uid=152, ptr=152)]
        by_uid = {row["uid"]: dict(row, name=str(row["uid"])) for row in candidates}
        scope = SimpleNamespace(team=1)
        with patch.multiple(fmapi, current_tactic=lambda *_: tactic,
                            club_ptr=lambda team: 10 if team == 1 else 30,
                            is_women_team=lambda _: False, get_field=lambda *_: 3000,
                            list_players=lambda _: ([{"ca": 70}] * 11, 11),
                            scouting_players=lambda *_: iter(candidates),
                            club_team_reputation=lambda club: {30: 3100, 40: 7500}[club],
                            club_nation=lambda _: 0,
                            dump_player=by_uid.get, club_name=lambda _: "Club"):
            realistic = DepthView._find(scope, {}, tactic, slot, 100, False)
            entire_database = DepthView._find(scope, {}, tactic, slot, 100, False, False)
        self.assertEqual([row[3]["uid"] for row in realistic], [152])
        self.assertEqual(entire_database[0][3]["uid"], 151)

    def test_local_market_ranks_first_for_smaller_club(self):
        slot = (("ST", ""), ("AMC", ""))
        tactic = (1, (slot,))
        attrs = dict.fromkeys(fmapi.LAY["player"]["attributes"], 12)
        base = {"ca": 78, "value": 100, "asking_price": 100, "free": False, "positions": [20] * 15,
                "attributes": attrs}
        visiting = dict(base, uid=1, ptr=1, team=2, owner_club=12)
        local = dict(base, uid=2, ptr=2, team=3, owner_club=13, ca=64)
        reputation = 3000
        with patch.multiple(fmapi, current_tactic=lambda *_: tactic, club_ptr=lambda team: team + 10,
                            is_women_team=lambda _: False, get_field=lambda *_: reputation,
                            list_players=lambda _: ([{"ca": 70}] * 11, 11),
                            scouting_players=lambda *_: iter((visiting, local)),
                            club_team_reputation=lambda _: 3100, club_nation=lambda club: 32 if club == 12 else 31,
                            nation_name=lambda _: "England", club_name=lambda _: "Club",
                            dump_player=lambda uid: dict((visiting, local)[uid - 1], name=str(uid))):
            domestic = DepthView._find(SimpleNamespace(team=1), {}, tactic, slot, 100, False)
            reputation = 8500
            global_market = DepthView._find(SimpleNamespace(team=1), {}, tactic, slot, 100, False)
        self.assertEqual([row[3]["uid"] for row in domestic], [2, 1])
        self.assertEqual([row[3]["uid"] for row in global_market], [1, 2])

    def test_pairing_links_different_slots_in_each_phase(self):
        slots = fmapi._decode_tactic_shape(tactic_record())
        self.assertEqual(len(slots), 11)
        self.assertEqual(slots[8], (("ST", "L"), ("AMC", "R")))
        self.assertEqual(slots[5], (("ML", ""), ("DL", "")))

    def test_missing_or_invalid_pairing_is_not_replaced_by_position_order(self):
        block = bytearray(tactic_record())
        block[0x7B4:0x7BF] = bytes(11)
        self.assertIsNone(fmapi._decode_tactic_shape(bytes(block)))

    def test_the_second_tactic_can_be_active(self):
        base, team, manager_root, managers, manager, node, vector, block = (
            0x11000000 + i * 0x10000 for i in range(8))
        entry = node + 0x28
        memory = {
            (base + 0x5788320, 8): struct.pack("<Q", manager_root),
            (manager_root + 0x20, 16): struct.pack("<QQ", managers, managers + 8),
            (managers, 8): struct.pack("<Q", manager),
            (team + 8, 4): struct.pack("<i", 1728),
            (manager + 8, 8): struct.pack("<Q", node),
            (node, 36): struct.pack("<4Qi", 0, 0, 0, 0, 1728),
            (entry + 0x1008, 16): struct.pack("<QQ", vector, vector + 16),
            (vector, 16): struct.pack("<QQ", block - 0x100, block),
            (entry + 0x1020, 1): b"\x01",
            (block, 0x7BF): tactic_record(),
        }
        with patch.object(fmapi, "_game_plugin_uuid", return_value=fmapi.TACTIC_BUILD), \
             patch.object(fmapi, "peek", side_effect=lambda addr, size: memory.get((addr, size))):
            self.assertEqual(fmapi.current_tactic({"gp_base": base}, team)[0], 2)

    def test_global_assignment_matches_exhaustive_search(self):
        randomizer = random.Random(19)
        for _ in range(50):
            weights = [[randomizer.randrange(5) for _ in range(5)] for _ in range(3)]
            assignment = _maximum_assignment(weights)
            score = sum(weights[i][col] for i, col in enumerate(assignment) if col is not None)
            expected = max(sum(weights[i][col] for i, col in enumerate(columns))
                           for columns in permutations(range(5), 3))
            self.assertEqual(score, expected)

    def test_depth_uses_each_available_player_once(self):
        slots = ((('ST', ''), ('AMC', '')), (('DC', ''), ('DC', '')))

        def player(uid, roles, injured=False):
            return {"uid": uid, "injury_n": int(injured), "ca": 70,
                    "positions": [18 if place in roles else 1 for place in fmapi.POSITION_KEYS],
                    "attributes": dict.fromkeys(fmapi.LAY["player"]["attributes"], 10)}

        versatile = player(1, ('ST', 'AMC', 'DC'))
        striker = player(2, ('ST', 'AMC'))
        injured = player(3, ('DC',), True)
        one_phase = player(4, ('ST',))
        self.assertEqual(position_ratings(one_phase, slots[0]), (18, 1))
        result = depth_chart(slots, [versatile, striker, injured, one_phase])
        self.assertEqual(result, [(striker, None, 2), (versatile, None, 1)])


FORMATION = tuple(((place, ""), (place, "")) for place in
                  ("GK", "DR", "DC", "DC", "DL", "DM", "MC", "MC", "AMR", "AML", "ST"))


def squad_player(uid, roles, ca=100, injured=False, familiarity=18):
    return {"uid": uid, "name": f"P{uid}", "injury_n": int(injured), "ca": ca,
            "cond": 9000, "sharp": 8000,
            "positions": [familiarity if place in roles else 1 for place in fmapi.POSITION_KEYS],
            "attributes": dict.fromkeys(fmapi.LAY["player"]["attributes"], 10)}


def full_squad():
    roles = ("GK", "DR", "DC", "DL", "DM", "MC", "AMR", "AML", "ST")
    squad = [squad_player(i + 1, (role,), ca=120 - i) for i, role in enumerate(roles)]
    squad += [squad_player(20, ("DC",)), squad_player(21, ("MC",))]  # cover the doubled slots
    # Second-choice players for every role, then a few weak squad players.
    squad += [squad_player(40 + i, (role,), ca=90 - i) for i, role in enumerate(roles)]
    squad += [squad_player(60 + i, (role,), ca=70 - i) for i, role in enumerate(roles)]
    squad += [squad_player(80, ("ST",), ca=40, familiarity=13), squad_player(81, ("DC",), ca=30, injured=True),
              squad_player(82, ("GK",), ca=60, injured=True)]
    return squad


class LineupSuggestionTests(unittest.TestCase):
    def ids(self, rows, index=1):
        return [row[index]["uid"] for row in rows if row[index]]

    def test_starting_xi_matches_depth_chart_starters_in_slot_order(self):
        from squad_depth import lineup_suggestion
        squad = full_squad()
        depth = depth_chart(FORMATION, squad)
        lineup = lineup_suggestion(FORMATION, squad, depth)
        self.assertEqual(len(lineup["starters"]), 11)
        self.assertEqual([row[1] for row in lineup["starters"]], [first for first, _, _ in depth])
        self.assertEqual([row[0] for row in lineup["starters"]], list(FORMATION))
        for slot, player, score in lineup["starters"]:
            self.assertEqual(score, fit(player, slot, position_ratings(player, slot)))

    def test_bench_lists_assigned_backups_first_and_fills_to_bench_size(self):
        from squad_depth import BENCH_SIZE, lineup_suggestion
        squad = full_squad()
        depth = depth_chart(FORMATION, squad)
        lineup = lineup_suggestion(FORMATION, squad, depth)
        backups = []
        for _, backup, _ in depth:
            if backup and backup["uid"] not in backups:
                backups.append(backup["uid"])
        self.assertTrue(backups)
        bench = self.ids(lineup["bench"])
        self.assertEqual(len(bench), BENCH_SIZE)
        leading = min(len(backups), BENCH_SIZE)
        self.assertEqual(bench[:leading], backups[:leading])
        self.assertEqual(len(set(bench)), len(bench))
        self.assertFalse(set(bench) & set(self.ids(lineup["starters"])))
        self.assertTrue(all(row[3] == "backup" for row in lineup["bench"][:leading]))
        # Filler players are the best remaining ones by their best fit.
        fillers = [row[2] for row in lineup["bench"][leading:]]
        self.assertEqual(fillers, sorted(fillers, reverse=True))
        chosen = set(bench) | set(self.ids(lineup["starters"]))
        leftover = [best_slot_fit(p, FORMATION)[0] for p in squad
                    if p["uid"] not in chosen and not p["injury_n"]]
        if leftover and fillers:
            self.assertGreaterEqual(min(fillers), max(leftover))

    def test_small_squad_gives_a_shorter_bench(self):
        from squad_depth import lineup_suggestion
        squad = full_squad()[:14]
        lineup = lineup_suggestion(FORMATION, squad)
        available = {p["uid"] for p in squad if not p["injury_n"]}
        self.assertLessEqual(len(lineup["bench"]), 9)
        self.assertEqual(set(self.ids(lineup["bench"])), available - set(self.ids(lineup["starters"])))

    def test_bench_includes_a_goalkeeper_when_one_is_available(self):
        from squad_depth import lineup_suggestion
        # Only one spare keeper, and he fits no outfield slot, so ranking alone would leave him out.
        squad = [squad_player(1, ("GK",), ca=120)]
        outfield = ("DR", "DC", "DL", "DM", "MC", "AMR", "AML", "ST")
        uid = 2
        for role in outfield:
            for ca in (120, 110, 100):
                squad.append(squad_player(uid, (role,), ca=ca))
                uid += 1
        squad += [squad_player(20, ("DC",)), squad_player(21, ("MC",))]
        keeper = squad_player(99, ("GK",), ca=50)
        keeper["positions"] = [18 if place == "GK" else 1 for place in fmapi.POSITION_KEYS]
        squad.append(keeper)
        lineup = lineup_suggestion(FORMATION, squad)
        self.assertEqual(len(lineup["bench"]), 9)
        self.assertIn(99, self.ids(lineup["bench"]))
        self.assertEqual(lineup["starters"][0][1]["uid"], 1)

    def test_rotation_does_not_repeat_starters_and_reports_rested_starters(self):
        from squad_depth import lineup_suggestion
        squad = full_squad()
        lineup = lineup_suggestion(FORMATION, squad)
        starters = set(self.ids(lineup["starters"]))
        rotation = self.ids(lineup["rotation"])
        self.assertEqual(len(lineup["rotation"]), 11)
        self.assertTrue(rotation)
        self.assertFalse(set(rotation) & starters)
        self.assertEqual(len(set(rotation)), len(rotation))
        self.assertEqual({p["uid"] for p in lineup["rested"]}, starters - set(rotation))

    def test_injured_players_are_left_out_everywhere(self):
        from squad_depth import lineup_suggestion
        squad = full_squad()
        injured = {p["uid"] for p in squad if p["injury_n"]}
        lineup = lineup_suggestion(FORMATION, squad)
        picked = (set(self.ids(lineup["starters"])) | set(self.ids(lineup["bench"]))
                  | set(self.ids(lineup["rotation"])) | {p["uid"] for p in lineup["rested"]})
        self.assertTrue(injured)
        self.assertFalse(picked & injured)


if __name__ == "__main__":
    unittest.main()
