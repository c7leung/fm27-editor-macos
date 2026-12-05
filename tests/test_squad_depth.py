import random
import struct
import unittest
from itertools import permutations
from unittest.mock import patch

import fmapi
from squad_depth import _maximum_assignment, depth_chart, position_ratings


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


if __name__ == "__main__":
    unittest.main()
