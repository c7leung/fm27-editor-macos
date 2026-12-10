/* Native FM27 Steam macOS squad move. All offsets follow layout-macos.toml. */

enum {
    TRANSFER_MAX_SQUAD = 512,
    TEAM_ROSTER = 0x38, TEAM_CLUB = 0x30, CLUB_TEAMS = 0x18,
    PLAYER_TEAM = 0x128, PLAYER_CONTRACT = 0x2F0, PLAYER_UID = 0x394,
    PLAYER_IDENTITY = 0x388, PLAYER_OTHER_CONTRACTS = 0x2F8,
    CONTRACT_OWNER = 0x08, CONTRACT_TEAM = 0x10, CONTRACT_SENIOR = 0x18, CONTRACT_JOB = 0x26,
    TEAM_CAPTAIN = 0x88, TEAM_VICE_CAPTAIN = 0x90, TRANSFER_MAX_CLUB_TEAMS = 32,
};

struct roster_vector { uint64_t start, end, capacity; };

struct transfer_patch {
    uint64_t address;
    const void *before, *after;
    size_t length;
    uint64_t vector_address;
    struct roster_vector vector;
};

static int transfer_pointer(uint64_t address) {
    return address > 0x10000000 && address < 0x8000000000 && address % 8 == 0;
}

static uint64_t transfer_read_pointer(uint64_t address) {
    uint64_t value = 0;
    return rd(address, &value, sizeof(value)) ? value : 0;
}

static uint64_t transfer_senior_club(uint64_t team) {
    if (!transfer_pointer(team)) return 0;
    uint64_t club = transfer_read_pointer(team + TEAM_CLUB);
    if (!transfer_pointer(club)) return 0;
    uint64_t teams = transfer_read_pointer(club + CLUB_TEAMS);
    return transfer_pointer(teams) && transfer_read_pointer(teams) == team ? club : 0;
}

static int transfer_roster(uint64_t address, struct roster_vector *vector, uint64_t *members) {
    if (!rd(address, vector, sizeof(*vector))) return -1;
    if (!vector->start && !vector->end && !vector->capacity) return 0;
    if (!transfer_pointer(vector->start) || vector->end < vector->start || vector->capacity < vector->end ||
        vector->capacity - vector->start > TRANSFER_MAX_SQUAD * sizeof(*members) ||
        vector->end % 8 || vector->capacity % 8) return -1;
    size_t size = vector->end - vector->start;
    return !size || rd(vector->start, members, size) ? (int)(size / sizeof(*members)) : -1;
}

static int transfer_member_index(const uint64_t *members, int count, uint64_t player) {
    int found = -1;
    for (int i = 0; i < count; ++i) {
        if (members[i] != player) continue;
        if (found != -1) return -2;
        found = i;
    }
    return found;
}

static int transfer_matches(const struct transfer_patch *patch, const void *expected) {
    if (patch->vector_address) {
        struct roster_vector current;
        if (!rd(patch->vector_address, &current, sizeof(current)) ||
            current.start != patch->vector.start || current.capacity != patch->vector.capacity) return 0;
    }
    uint64_t bytes[TRANSFER_MAX_SQUAD];
    return rd(patch->address, bytes, patch->length) && memcmp(bytes, expected, patch->length) == 0;
}

static int transfer_identity(uint64_t player, uint32_t uid, uint64_t contract) {
    uint32_t actual;
    return rd(player + PLAYER_UID, &actual, sizeof(actual)) && actual == uid &&
           transfer_read_pointer(player + PLAYER_CONTRACT) == contract;
}

static const char *apply_transfer(uint64_t player, uint32_t uid, uint64_t contract,
                                  uint64_t final_contract, const struct transfer_patch *patches, size_t count) {
    for (size_t i = 0; i < count; ++i)
        if (!transfer_matches(&patches[i], patches[i].before)) return "ERR changed\n";

    size_t attempted = 0;
    for (; attempted < count;) {
        const struct transfer_patch *patch = &patches[attempted];
        if (!transfer_identity(player, uid, contract) || !transfer_matches(patch, patch->before)) break;
        ++attempted;
        if (memcmp(patch->before, patch->after, patch->length) == 0) continue;
        if (!wr(patch->address, patch->after, patch->length) || !transfer_matches(patch, patch->after)) break;
    }
    if (attempted == count && transfer_identity(player, uid, final_contract)) {
        size_t confirmed = 0;
        while (confirmed < count && transfer_matches(&patches[confirmed], patches[confirmed].after)) ++confirmed;
        if (confirmed == count) return "OK moved\n";
    }

    int restored = 1;
    while (attempted) {
        const struct transfer_patch *patch = &patches[--attempted];
        if (transfer_matches(patch, patch->before)) continue;
        uint64_t expected_contract = patch->address == player + PLAYER_CONTRACT ? final_contract : contract;
        if (!transfer_identity(player, uid, expected_contract) || !transfer_matches(patch, patch->after) ||
            !wr(patch->address, patch->before, patch->length) || !transfer_matches(patch, patch->before)) restored = 0;
    }
    return restored ? "ERR changed\n" : "ERR rollback\n";
}

static int transfer_contract_owner(uint64_t player, uint64_t contract) {
    uint8_t job;
    return transfer_read_pointer(contract + CONTRACT_OWNER) == player + PLAYER_IDENTITY &&
           rd(contract + CONTRACT_JOB, &job, 1) && job == 1;
}

static int transfer_has_other_contracts(uint64_t player) {
    uint64_t record;
    if (!rd(player + PLAYER_OTHER_CONTRACTS, &record, 8)) return 1;
    if (!record) return 0;
    uint64_t terms[4];
    if (!transfer_pointer(record) || !rd(record, terms, sizeof(terms))) return 1;
    return terms[0] || terms[1] || terms[2] || terms[3];
}

static const char *move_team_player(uint64_t player, uint32_t uid, uint64_t destination) {
    if (!transfer_pointer(player)) return "ERR player\n";
    uint64_t contract = transfer_read_pointer(player + PLAYER_CONTRACT);
    if (!transfer_pointer(contract) || !transfer_identity(player, uid, contract)) return "ERR contract\n";

    uint64_t source = transfer_read_pointer(player + PLAYER_TEAM);
    uint64_t source_club = transfer_senior_club(source);
    if (!source_club || !transfer_senior_club(destination)) return "ERR senior\n";
    uint64_t employer = transfer_read_pointer(contract + CONTRACT_TEAM);
    uint64_t senior = transfer_read_pointer(contract + CONTRACT_SENIOR);
    if (employer != source || senior != source || !transfer_contract_owner(player, contract)) return "ERR contract\n";

    uint64_t source_address = source + TEAM_ROSTER, destination_address = destination + TEAM_ROSTER;
    struct roster_vector from, to;
    uint64_t from_members[TRANSFER_MAX_SQUAD], to_members[TRANSFER_MAX_SQUAD];
    int from_count = transfer_roster(source_address, &from, from_members);
    int from_index = transfer_member_index(from_members, from_count, player);
    if (from_count < 0 || from_index == -2) return "ERR membership\n";
    if (source == destination) return from_index >= 0 ? "OK already\n" : "ERR membership\n";

    int to_count = transfer_roster(destination_address, &to, to_members);
    if (to_count < 0 ||
        (from.start < to.capacity && to.start < from.capacity)) return "ERR membership\n";
    int to_index = transfer_member_index(to_members, to_count, player);
    if (from_index == -1 && to_index >= 0 && !transfer_has_other_contracts(player)) {
        /* Recover the old pointer-only move. The intended destination already holds the player once. */
        uint64_t slot = to.start + to_index * sizeof(player);
        const struct transfer_patch recovery[] = {
            {slot, &player, &player, 8, destination_address, to},
            {source_address + 8, &from.end, &from.end, 8, source_address, from},
            {destination_address + 8, &to.end, &to.end, 8, destination_address, to},
            {player + PLAYER_TEAM, &source, &destination, 8, 0, {0}},
            {contract + CONTRACT_TEAM, &employer, &destination, 8, 0, {0}},
            {contract + CONTRACT_SENIOR, &senior, &destination, 8, 0, {0}},
        };
        return apply_transfer(player, uid, contract, contract, recovery, sizeof(recovery) / sizeof(recovery[0]));
    }
    if (from_index < 0 || to_index != -1) return "ERR membership\n";
    if (to.capacity - to.end < 8) return "ERR capacity\n";
    uint64_t previous_tail;
    if (!rd(to.end, &previous_tail, sizeof(previous_tail))) return "ERR membership\n";

    /* Keep the remaining players in order and leave both vector allocations owned by FM. */
    uint64_t from_end = from.end - 8, to_end = to.end + 8;
    size_t moved = (from_count - from_index - 1) * sizeof(player);
    struct transfer_patch patches[7];
    size_t count = 0;
    if (moved)
        patches[count++] = (struct transfer_patch){from.start + from_index * sizeof(player),
            from_members + from_index, from_members + from_index + 1, moved, source_address, from};
    patches[count++] = (struct transfer_patch){source_address + 8, &from.end, &from_end, 8, source_address, from};
    patches[count++] = (struct transfer_patch){player + PLAYER_TEAM, &source, &destination, 8, 0, {0}};
    patches[count++] = (struct transfer_patch){contract + CONTRACT_TEAM, &employer, &destination, 8, 0, {0}};
    patches[count++] = (struct transfer_patch){contract + CONTRACT_SENIOR, &senior, &destination, 8, 0, {0}};
    patches[count++] = (struct transfer_patch){to.end, &previous_tail, &player, 8, destination_address, to};
    patches[count++] = (struct transfer_patch){destination_address + 8, &to.end, &to_end, 8, destination_address, to};
    return apply_transfer(player, uid, contract, contract, patches, count);
}

/* Release follows the public FMLibreEditor departure plan: remove squad and
 * captain references first, then clear the player links without recycling the contract. */
static const char *release_team_player(uint64_t player, uint32_t uid, uint64_t expected_team) {
    if (!transfer_pointer(player)) return "ERR player\n";
    uint64_t source = transfer_read_pointer(player + PLAYER_TEAM);
    uint64_t contract = transfer_read_pointer(player + PLAYER_CONTRACT);
    uint64_t club = transfer_senior_club(source);
    if (!club || source != expected_team) return "ERR senior\n";
    if (!transfer_pointer(contract) || !transfer_identity(player, uid, contract) ||
        !transfer_contract_owner(player, contract) || transfer_has_other_contracts(player) ||
        transfer_read_pointer(contract + CONTRACT_TEAM) != source ||
        transfer_read_pointer(contract + CONTRACT_SENIOR) != source) return "ERR contract\n";

    struct roster_vector club_teams, vector;
    uint64_t teams[TRANSFER_MAX_SQUAD];
    int teams_count = transfer_roster(club + CLUB_TEAMS, &club_teams, teams);
    if (teams_count <= 0 || teams_count > TRANSFER_MAX_CLUB_TEAMS || teams[0] != source) return "ERR membership\n";
    uint64_t members[TRANSFER_MAX_CLUB_TEAMS][TRANSFER_MAX_SQUAD];
    uint64_t ends[TRANSFER_MAX_CLUB_TEAMS], shorter[TRANSFER_MAX_CLUB_TEAMS];
    uint64_t zero = 0, identity = player + PLAYER_IDENTITY;
    struct transfer_patch patches[4 * TRANSFER_MAX_CLUB_TEAMS + 2];
    size_t count = 0;
    for (int i = 0; i < teams_count; ++i) {
        uint64_t team = teams[i];
        if (!transfer_pointer(team) || transfer_read_pointer(team + TEAM_CLUB) != club ||
            transfer_member_index(teams, i, team) != -1) return "ERR membership\n";
        uint64_t roster = team + TEAM_ROSTER;
        int size = transfer_roster(roster, &vector, members[i]);
        int index = transfer_member_index(members[i], size, player);
        if (size < 0 || index == -2 || (i == 0 && index < 0)) return "ERR membership\n";
        if (index >= 0) {
            size_t moved = (size - index - 1) * sizeof(player);
            if (moved) patches[count++] = (struct transfer_patch){vector.start + index * sizeof(player),
                members[i] + index, members[i] + index + 1, moved, roster, vector};
            ends[i] = vector.end;
            shorter[i] = vector.end - 8;
            patches[count++] = (struct transfer_patch){roster + 8, &ends[i], &shorter[i], 8, roster, vector};
        }
        for (uint64_t field = TEAM_CAPTAIN; field <= TEAM_VICE_CAPTAIN; field += 8) {
            uint64_t captain;
            if (!rd(team + field, &captain, 8)) return "ERR membership\n";
            if (captain == identity)
                patches[count++] = (struct transfer_patch){team + field, &identity, &zero, 8, 0, {0}};
        }
    }
    patches[count++] = (struct transfer_patch){player + PLAYER_TEAM, &source, &zero, 8, 0, {0}};
    patches[count++] = (struct transfer_patch){player + PLAYER_CONTRACT, &contract, &zero, 8, 0, {0}};
    return apply_transfer(player, uid, contract, 0, patches, count);
}
