/* GPL-3.0-or-later. Based on FMLibreEditor's signing.rs and object_pool.rs;
 * see THIRD_PARTY_NOTICES.md. Used only with a verified Steam macOS build. */

enum { CONTRACT_SIZE = 200, MAX_POOL_CHUNKS = 4096, PLAYER_ABILITY = 0x25C,
       PLAYER_POSITIONS = 0x148, PLAYER_GENDER = 0x3A1, CLUB_GENDER = 0xB9 };

struct contract_pool_counters { uint64_t head; uint32_t free_count, used; };
struct contract_pool {
    struct roster_vector chunks;
    struct contract_pool_counters counters;
    uint32_t slot_size, initial_slots, later_slots, padding;
};

static int valid_game_date(uint32_t value) {
    unsigned int year = value >> 16, day = value & 0x1FF;
    unsigned int leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
    return year >= 1900 && year <= 2200 && day >= 1 && day <= 365 + leap;
}

static int slot_of_pool(const struct contract_pool *pool, const uint64_t *chunks, size_t count, uint64_t slot) {
    for (size_t i = 0; i < count; ++i) {
        uint64_t length = (uint64_t)(i ? pool->later_slots : pool->initial_slots) * CONTRACT_SIZE;
        if (slot >= chunks[i] && slot - chunks[i] < length && (slot - chunks[i]) % CONTRACT_SIZE == 0) return 1;
    }
    return 0;
}

static size_t read_contract_pool(const struct contract_pool *pool, uint64_t model, uint64_t *chunks) {
    struct roster_vector v = pool->chunks;
    if (pool->slot_size != CONTRACT_SIZE || !pool->initial_slots || !pool->later_slots ||
        !transfer_pointer(v.start) || v.end <= v.start || v.capacity < v.end ||
        v.capacity - v.start > MAX_POOL_CHUNKS * 8 || (v.end - v.start) % 8) return 0;
    size_t count = (v.end - v.start) / 8;
    if ((uint64_t)pool->initial_slots + (count - 1) * (uint64_t)pool->later_slots !=
        (uint64_t)pool->counters.free_count + pool->counters.used ||
        !rd(v.start, chunks, count * sizeof(*chunks))) return 0;
    for (size_t i = 0; i < count; ++i)
        if (!transfer_pointer(chunks[i])) return 0;
    return slot_of_pool(pool, chunks, count, model) ? count : 0;
}

/* Search only the loaded game's writable static data, identifying the pool
 * by a live contract's slot and the pool's capacity/count invariants. */
static uint64_t find_contract_pool(uint64_t start, size_t size, uint64_t model) {
    enum { READ_CHUNK = 32768 };
    unsigned char bytes[READ_CHUNK + sizeof(struct contract_pool)];
    uint64_t chunks[MAX_POOL_CHUNKS], match = 0;
    for (size_t offset = 0; offset + sizeof(struct contract_pool) <= size; offset += READ_CHUNK) {
        size_t available = size - offset;
        size_t length = available < sizeof(bytes) ? available : sizeof(bytes);
        if (!rd(start + offset, bytes, length)) continue;
        for (size_t i = 0; i < READ_CHUNK && i + sizeof(struct contract_pool) <= length; i += 8) {
            struct contract_pool pool;
            memcpy(&pool, bytes + i, sizeof(pool));
            if (!read_contract_pool(&pool, model, chunks)) continue;
            if (match) return 0;
            match = start + offset + i;
        }
    }
    return match;
}

static uint64_t contract_template(uint64_t player, uint64_t team, const uint64_t *members, int count,
                                  unsigned char contract[CONTRACT_SIZE]) {
    uint16_t ability;
    if (!rd(player + PLAYER_ABILITY, &ability, 2) || ability < 1 || ability > 200) return 0;
    uint64_t best = 0;
    int distance = 201;
    for (int i = 0; i < count; ++i) {
        uint64_t member = members[i];
        if (!transfer_pointer(member) || transfer_read_pointer(member + PLAYER_TEAM) != team) continue;
        uint64_t model = transfer_read_pointer(member + PLAYER_CONTRACT);
        uint16_t level;
        unsigned char candidate[CONTRACT_SIZE];
        if (!transfer_pointer(model) || !transfer_contract_owner(member, model) ||
            transfer_read_pointer(model + CONTRACT_TEAM) != team ||
            transfer_read_pointer(model + CONTRACT_SENIOR) != team ||
            !rd(member + PLAYER_ABILITY, &level, 2) || level < 1 || level > 200 ||
            !rd(model, candidate, sizeof(candidate))) continue;
        unsigned char kind = candidate[0xC3];
        if ((kind != 0 && kind != 1) || abs((int)level - ability) >= distance) continue;
        distance = abs((int)level - ability);
        best = model;
        memcpy(contract, candidate, sizeof(candidate));
    }
    return best;
}

static int signing_squad_room(struct roster_vector *roster) {
    if (roster->capacity > roster->end) return 1;
    /* These are the Mac game allocator's documented block sizes. Only use
     * verified zero slack inside the same allocation, as Libre does. */
    static const unsigned int classes[] = {144, 160, 176, 192, 224, 256, 288, 320, 384, 448, 512, 640,
                                          768, 896, 1024, 1280, 1536, 1792, 2048, 2560, 3072, 3584, 4096};
    uint64_t used = roster->capacity - roster->start;
    if (!roster->start || used <= 144) return 0;
    for (size_t i = 0; i < sizeof(classes) / sizeof(classes[0]); ++i) {
        if (classes[i] < used) continue;
        if (classes[i] == used) return 0;
        unsigned char slack[4096];
        size_t length = classes[i] - used;
        if (!rd(roster->capacity, slack, length)) return 0;
        for (size_t j = 0; j < length; ++j) if (slack[j]) return 0;
        return 1;
    }
    return 0;
}

static int signing_allocate(size_t size, uint64_t *address);
static void signing_deallocate(uint64_t address, size_t size);

static const char *sign_free_agent(uint64_t player, uint32_t uid, uint64_t team, uint32_t wage, uint32_t expiry,
                                   uint64_t date_address, uint64_t data_start, size_t data_size, int dry_run) {
    uint32_t today;
    if (!rd(date_address, &today, 4) || !valid_game_date(today) || !valid_game_date(expiry) ||
        expiry <= (today & 0xFFFF01FF) || expiry & 0xFE00 || wage > 1000000) return "ERR terms\n";
    uint64_t club = transfer_senior_club(team);
    if (!club) return "ERR senior\n";
    if (!transfer_pointer(player) || !transfer_identity(player, uid, 0) ||
        transfer_read_pointer(player + PLAYER_TEAM) || transfer_has_other_contracts(player)) return "ERR not_free\n";
    uint8_t player_flags, club_gender, goalkeeping;
    if (!rd(player + PLAYER_GENDER, &player_flags, 1) || !rd(club + CLUB_GENDER, &club_gender, 1) ||
        !rd(player + PLAYER_POSITIONS, &goalkeeping, 1) || !!(player_flags & 0x10) != !!club_gender)
        return "ERR eligibility\n";

    uint64_t roster_address = team + TEAM_ROSTER;
    struct roster_vector roster;
    uint64_t members[TRANSFER_MAX_SQUAD];
    int count = transfer_roster(roster_address, &roster, members);
    if (count < 0 || transfer_member_index(members, count, player) != -1) return "ERR membership\n";
    int grow = !signing_squad_room(&roster);
    /* The Mac game allocator recycles blocks up to 4096 bytes. As in Libre,
     * keep any new buffer handed to FM in that range, where FM can recycle it. */
    if (grow && (count + 4 > TRANSFER_MAX_SQUAD || !roster.start)) return "ERR capacity\n";
    unsigned char contract[CONTRACT_SIZE], unused[CONTRACT_SIZE];
    uint64_t model = contract_template(player, team, members, count, contract);
    if (!model) return "ERR template\n";
    uint64_t pool_address = find_contract_pool(data_start, data_size, model);
    struct contract_pool pool;
    uint64_t chunks[MAX_POOL_CHUNKS];
    if (!pool_address || !rd(pool_address, &pool, sizeof(pool))) return "ERR pool\n";
    size_t chunk_count = read_contract_pool(&pool, model, chunks);
    uint64_t slot = pool.counters.head, next;
    if (!chunk_count || !pool.counters.free_count || !slot_of_pool(&pool, chunks, chunk_count, slot) ||
        !rd(slot, unused, sizeof(unused))) return "ERR pool\n";
    memcpy(&next, unused, sizeof(next));
    if ((pool.counters.free_count == 1 && next) ||
        (pool.counters.free_count > 1 && (next == slot || next == model || !slot_of_pool(&pool, chunks, chunk_count, next))))
        return "ERR pool\n";
    if (slot == model) return "ERR pool\n";
    if (dry_run) return "OK ready\n";

    uint64_t owner = player + PLAYER_IDENTITY;
    memcpy(contract + CONTRACT_OWNER, &owner, 8);
    memcpy(contract + CONTRACT_TEAM, &team, 8);
    memcpy(contract + CONTRACT_SENIOR, &team, 8);
    memcpy(contract + 0x20, &wage, 4);
    const unsigned int date_offsets[] = {0x44, 0x48, 0x4C};
    for (size_t i = 0; i < sizeof(date_offsets) / sizeof(date_offsets[0]); ++i) {
        uint32_t previous;
        memcpy(&previous, contract + date_offsets[i], 4);
        uint32_t value = ((i == 1 ? expiry : today) & 0xFFFF01FF) | (previous & 0xFE00);
        memcpy(contract + date_offsets[i], &value, 4);
    }
    contract[0x54] = goalkeeping >= 12 && goalkeeping <= 20 ? 20 : 4;
    contract[0x57] &= ~3;
    contract[0x5D] = 255;
    memset(contract + 0x28, 0, 16);
    memset(contract + 0x38, 0, 4);
    memset(contract + 0x68, 0, 64);

    uint64_t zero = 0, old_tail = 0, allocated = 0;
    struct contract_pool_counters counters = {next, pool.counters.free_count - 1, pool.counters.used + 1};
    struct roster_vector grown = roster;
    size_t length = (size_t)(count + 4) * 8;
    if (grow) {
        if (!signing_allocate(length, &allocated)) return "ERR capacity\n";
        members[count] = player;
        size_t used = (size_t)(count + 1) * 8;
        uint64_t confirmed[TRANSFER_MAX_SQUAD];
        if (!wr(allocated, members, used) || !rd(allocated, confirmed, used) || memcmp(members, confirmed, used)) {
            signing_deallocate(allocated, length);
            return "ERR capacity\n";
        }
        grown = (struct roster_vector){allocated, allocated + used, allocated + length};
    } else {
        if (!rd(roster.end, &old_tail, 8) || (roster.capacity == roster.end && old_tail)) return "ERR changed\n";
        grown.end += 8;
        if (grown.capacity < grown.end) grown.capacity = grown.end;
    }
    struct transfer_patch patches[8] = {
        {date_address, &today, &today, 4, 0, {0}},
        {pool_address + offsetof(struct contract_pool, counters), &pool.counters, &counters, sizeof(counters), 0, {0}},
        {slot, unused, contract, sizeof(contract), 0, {0}},
        {roster.start, members, members, (size_t)count * 8, 0, {0}},
    };
    size_t patch_count = 4;
    if (!grow) patches[patch_count++] = (struct transfer_patch){roster.end, &old_tail, &player, 8, 0, {0}};
    patches[patch_count++] = (struct transfer_patch){roster_address, &roster, &grown, sizeof(roster), 0, {0}};
    patches[patch_count++] = (struct transfer_patch){player + PLAYER_TEAM, &zero, &team, 8, 0, {0}};
    patches[patch_count++] = (struct transfer_patch){player + PLAYER_CONTRACT, &zero, &slot, 8, 0, {0}};
    const char *reply = apply_transfer(player, uid, 0, slot, patches, patch_count);
    if (grow && strcmp(reply, "ERR changed\n") == 0) signing_deallocate(allocated, length);
    return strcmp(reply, "OK moved\n") == 0 ? "OK signed\n" : reply;
}
