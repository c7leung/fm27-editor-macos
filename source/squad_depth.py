"""Read-only recommendations based on the positions stored in both tactic phases."""

from statistics import median

from fmapi import POSITION_KEYS


MIN_POSITION = 12
POSITION_INDEX = {key: i for i, key in enumerate(POSITION_KEYS)}

GOALKEEPER = "reflexes handling one_on_ones aerial_reach anticipation decisions"
CENTRE_BACK = "positioning marking tackling pace acceleration jumping_reach strength anticipation"
WIDE_BACK = "pace acceleration stamina work_rate tackling positioning crossing"
WIDE_MID = "pace acceleration stamina work_rate crossing dribbling off_the_ball"
DEFENSIVE_MID = "positioning tackling anticipation passing decisions stamina teamwork"
CENTRAL_MID = "passing first_touch decisions vision stamina work_rate teamwork"
ATTACKING_MID = "first_touch passing vision off_the_ball dribbling acceleration stamina"
FORWARD = "finishing off_the_ball acceleration pace composure first_touch stamina"
KEY_ATTRIBUTES = {
    "GK": GOALKEEPER, "DC": CENTRE_BACK, "DR": WIDE_BACK, "DL": WIDE_BACK,
    "WBR": WIDE_BACK, "WBL": WIDE_BACK, "DM": DEFENSIVE_MID, "MC": CENTRAL_MID,
    "MR": WIDE_MID, "ML": WIDE_MID, "AMR": WIDE_MID, "AML": WIDE_MID,
    "AMC": ATTACKING_MID, "ST": FORWARD,
}


def position_ratings(player, slot):
    positions = player["positions"]
    if len(positions) != len(POSITION_INDEX):
        return 0, 0
    return tuple(positions[POSITION_INDEX[position]] for position, _ in slot)


def fit(player, slot, ratings):
    if not all(MIN_POSITION <= value <= 20 for value in ratings):
        return 0
    attributes = player["attributes"]
    phase_scores = []
    for position, side in slot:
        keys = KEY_ATTRIBUTES[position].split()
        if position == "DC" and side:
            keys.append("left_foot" if side == "L" else "right_foot")
        if not all(key in attributes for key in keys):
            return 0
        phase_scores.append(sum(attributes[key] for key in keys) / len(keys))
    return round(2 * min(ratings) + 2.5 * sum(phase_scores) / 2 + player["ca"] / 20)


def asking_cost(player):
    if player["free"]:
        return 0
    return next((player[key] for key in ("asking_price", "value") if player[key] > 0), None)


def recruitment_limits(roster, team_reputation):
    """Use the club's first-team level to give ambitious targets some room."""
    strongest = sorted((player["ca"] for player in roster), reverse=True)[:11]
    ca_limit = min(200, int(median(strongest)) + 18) if len(strongest) >= 5 else 200
    reputation_limit = (team_reputation + max(650, team_reputation // 5)
                        if team_reputation and team_reputation <= 10_000 else None)
    return ca_limit, reputation_limit


def _maximum_assignment(weights):
    """Assign each row a different column using the rectangular Hungarian algorithm."""
    columns = len(weights[0])
    row_potential = [0] * (len(weights) + 1)
    col_potential = [0] * (columns + 1)
    matched_row = [0] * (columns + 1)
    previous = [0] * (columns + 1)
    for row in range(1, len(weights) + 1):
        matched_row[0] = row
        col = 0
        distance = [float("inf")] * (columns + 1)
        visited = [False] * (columns + 1)
        while matched_row[col]:
            visited[col] = True
            current = matched_row[col]
            delta, next_col = float("inf"), 0
            for candidate in range(1, columns + 1):
                if visited[candidate]:
                    continue
                cost = -weights[current - 1][candidate - 1] - row_potential[current] - col_potential[candidate]
                if cost < distance[candidate]:
                    distance[candidate], previous[candidate] = cost, col
                if distance[candidate] < delta:
                    delta, next_col = distance[candidate], candidate
            for candidate in range(columns + 1):
                if visited[candidate]:
                    row_potential[matched_row[candidate]] += delta
                    col_potential[candidate] -= delta
                else:
                    distance[candidate] -= delta
            col = next_col
        while col:
            prior = previous[col]
            matched_row[col] = matched_row[prior]
            col = prior
    assignment = [None] * len(weights)
    for col, row in enumerate(matched_row[1:]):
        if row and weights[row - 1][col]:
            assignment[row - 1] = col
    return assignment


def depth_chart(slots, roster):
    players = list({player["uid"]: player for player in roster if not player.get("injury_n")}.values())
    scores = [[fit(player, slot, position_ratings(player, slot)) for player in players] for slot in slots]
    empty_columns = [0] * (2 * len(slots))
    # Cover as many starting positions as possible, then as many backup slots.
    # Scores break ties once both coverage counts are fixed.
    weights = [[(1_000_000 + score * 2) if score else 0 for score in row] + empty_columns for row in scores]
    weights += [[(20_000 + score) if score else 0 for score in row] + empty_columns for row in scores]
    assigned = _maximum_assignment(weights)
    count = len(slots)
    return [(players[first] if first is not None else None,
             players[backup] if backup is not None else None, sum(score > 0 for score in row))
            for first, backup, row in zip(assigned[:count], assigned[count:], scores)]


# Match-day bench: nine substitutes, the size most competitions allow to be named since 2022.
BENCH_SIZE = 9


def _available(roster):
    return list({player["uid"]: player for player in roster if not player.get("injury_n")}.values())


def best_slot_fit(player, slots):
    """Best fit score of a player across the tactic slots, with the slot it came from."""
    best, best_slot = 0, None
    for slot in slots:
        score = fit(player, slot, position_ratings(player, slot))
        if score > best:
            best, best_slot = score, slot
    return best, best_slot


def _is_goalkeeper(player):
    positions = player.get("positions") or ()
    return len(positions) == len(POSITION_INDEX) and positions[POSITION_INDEX["GK"]] >= MIN_POSITION


def lineup_suggestion(slots, roster, depth=None, bench_size=BENCH_SIZE):
    """Read-only starting XI, bench and rotation XI derived from the existing depth chart.

    Each entry is (slot, player, score); slot is None when a player is not tied to one slot.
    """
    if depth is None:
        depth = depth_chart(slots, roster)
    players = _available(roster)

    starters = []
    for slot, (first, _backup, _count) in zip(slots, depth):
        score = fit(first, slot, position_ratings(first, slot)) if first else 0
        starters.append((slot, first, score))
    starter_ids = {first["uid"] for _slot, first, _score in starters if first}

    # Bench: the assigned backups in slot order, then the best remaining squad players.
    bench, seen = [], set(starter_ids)
    for slot, (_first, backup, _count) in zip(slots, depth):
        if backup and backup["uid"] not in seen and not backup.get("injury_n"):
            seen.add(backup["uid"])
            bench.append((slot, backup, fit(backup, slot, position_ratings(backup, slot)), "backup"))
    rest = []
    for player in players:
        if player["uid"] not in seen:
            score, slot = best_slot_fit(player, slots)
            rest.append((slot, player, score, "squad"))
    rest.sort(key=lambda row: (-row[2], -row[1]["ca"], row[1]["uid"]))
    bench = (bench + rest)[:bench_size]

    # Keep a goalkeeper on the bench when one is available and none was picked.
    if not any(_is_goalkeeper(row[1]) for row in bench):
        keepers = [row for row in bench + rest if _is_goalkeeper(row[1]) and row[1]["uid"] not in starter_ids]
        keepers = list({row[1]["uid"]: row for row in keepers}.values())
        if keepers and bench:
            keeper = max(keepers, key=lambda row: (row[2], row[1]["ca"]))
            if keeper not in bench:
                outfield = [i for i, row in enumerate(bench) if not _is_goalkeeper(row[1])]
                if outfield:
                    drop = min(outfield, key=lambda i: (bench[i][3] == "backup", bench[i][2], -i))
                    bench[drop] = keeper

    # Rotation: the depth chart's starters among everyone outside the starting XI.
    pool = [player for player in players if player["uid"] not in starter_ids]
    rotation = []
    for slot, (first, _backup, _count) in zip(slots, depth_chart(slots, pool)):
        score = fit(first, slot, position_ratings(first, slot)) if first else 0
        rotation.append((slot, first, score))
    rotation_ids = {first["uid"] for _slot, first, _score in rotation if first}
    rested = [first for _slot, first, _score in starters if first and first["uid"] not in rotation_ids]
    return {"starters": starters, "bench": bench, "rotation": rotation, "rested": rested}
