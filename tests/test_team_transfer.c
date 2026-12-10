#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int rd(uint64_t address, void *data, size_t size);
static int wr(uint64_t address, const void *data, size_t size);

#include "../source/team_transfer.h"
#include "../source/player_signing.h"

struct fixture {
    uint64_t player[128], free_agent[128];
    uint64_t contract[25], pool_slots[2][25];
    uint64_t from[24], to[24], from_club[32], to_club[32];
    uint64_t from_teams[2], to_teams[2], from_members[4], to_members[4];
    uint64_t wide_roster[32], allocated_roster[32], chunks[1];
    uint32_t date;
    struct contract_pool pool;
};

static struct fixture data;
static int writes, fail_on, fail_after, deny_allocation;

static uint64_t address(const void *pointer) { return (uintptr_t)pointer; }

static int signing_allocate(size_t size, uint64_t *out) {
    assert(size <= sizeof(data.allocated_roster));
    if (deny_allocation) return 0;
    *out = address(data.allocated_roster);
    return 1;
}

static void signing_deallocate(uint64_t buffer, size_t size) {
    assert(buffer == address(data.allocated_roster) && size <= sizeof(data.allocated_roster));
    memset(data.allocated_roster, 0, sizeof(data.allocated_roster));
}

static int rd(uint64_t at, void *out, size_t size) {
    assert(at >= address(&data) && at <= address(&data) + sizeof(data) - size);
    memcpy(out, (const void *)(uintptr_t)at, size);
    return 1;
}

static int wr(uint64_t at, const void *in, size_t size) {
    assert(at >= address(&data) && at <= address(&data) + sizeof(data) - size);
    ++writes;
    if (writes != fail_on || fail_after) memcpy((void *)(uintptr_t)at, in, size);
    return writes != fail_on;
}

static void reset(void) {
    memset(&data, 0, sizeof(data));
    writes = fail_on = fail_after = deny_allocation = 0;
    uint32_t uid = 9;
    memcpy((uint8_t *)data.player + PLAYER_UID, &uid, sizeof(uid));
    data.player[PLAYER_TEAM / 8] = address(data.from);
    data.player[PLAYER_CONTRACT / 8] = address(data.contract);
    data.contract[CONTRACT_OWNER / 8] = address(data.player) + PLAYER_IDENTITY;
    ((uint8_t *)data.contract)[CONTRACT_JOB] = 1;
    data.contract[CONTRACT_TEAM / 8] = data.contract[CONTRACT_SENIOR / 8] = address(data.from);
    data.from[TEAM_CLUB / 8] = address(data.from_club);
    data.to[TEAM_CLUB / 8] = address(data.to_club);
    data.from_club[CLUB_TEAMS / 8] = address(data.from_teams);
    data.from_club[CLUB_TEAMS / 8 + 1] = address(data.from_teams + 1);
    data.from_club[CLUB_TEAMS / 8 + 2] = address(data.from_teams + 2);
    data.to_club[CLUB_TEAMS / 8] = address(data.to_teams);
    data.to_club[CLUB_TEAMS / 8 + 1] = address(data.to_teams + 1);
    data.to_club[CLUB_TEAMS / 8 + 2] = address(data.to_teams + 2);
    data.from_teams[0] = address(data.from);
    data.to_teams[0] = address(data.to);
    data.from[TEAM_ROSTER / 8] = address(data.from_members);
    data.from[TEAM_ROSTER / 8 + 1] = address(data.from_members + 3);
    data.from[TEAM_ROSTER / 8 + 2] = address(data.from_members + 4);
    data.to[TEAM_ROSTER / 8] = address(data.to_members);
    data.to[TEAM_ROSTER / 8 + 1] = address(data.to_members + 1);
    data.to[TEAM_ROSTER / 8 + 2] = address(data.to_members + 4);
    data.from_members[0] = 11;
    data.from_members[1] = address(data.player);
    data.from_members[2] = 13;
    data.to_members[0] = 19;
    data.to_members[1] = 55; /* Stale value outside the destination's current length. */
}

static const char *move(void) { return move_team_player(address(data.player), 9, address(data.to)); }

static void setup_signing(int expand) {
    reset();
    uint32_t uid = 10;
    uint16_t ability = 70;
    memcpy((uint8_t *)data.free_agent + PLAYER_UID, &uid, 4);
    memcpy((uint8_t *)data.free_agent + PLAYER_ABILITY, &ability, 2);
    memcpy((uint8_t *)data.player + PLAYER_ABILITY, &ability, 2);
    ((uint8_t *)data.contract)[0xC3] = 1;
    ((uint8_t *)data.contract)[0x57] = 3;
    memset((uint8_t *)data.contract + 0x68, 0xA5, 64);
    data.chunks[0] = address(data.contract);
    data.pool_slots[0][0] = address(data.pool_slots[1]);
    data.pool.chunks = (struct roster_vector){address(data.chunks), address(data.chunks + 1), address(data.chunks + 1)};
    data.pool.counters = (struct contract_pool_counters){address(data.pool_slots[0]), 2, 1};
    data.pool.slot_size = CONTRACT_SIZE;
    data.pool.initial_slots = 3;
    data.pool.later_slots = 1024;
    data.date = (2026u << 16) | 237;
    if (expand) {
        data.wide_roster[0] = address(data.player);
        data.from[TEAM_ROSTER / 8] = address(data.wide_roster);
        data.from[TEAM_ROSTER / 8 + 1] = data.from[TEAM_ROSTER / 8 + 2] = address(data.wide_roster + (expand == 1 ? 28 : 29));
    }
}

static const char *sign_it(int dry_run) {
    return sign_free_agent(address(data.free_agent), 10, address(data.from), 950, (2027u << 16) | 181,
                           address(&data.date), address(&data.pool), sizeof(data.pool), dry_run);
}

int main(void) {
    reset();
    assert(strcmp(move(), "OK moved\n") == 0);
    assert(data.player[PLAYER_TEAM / 8] == address(data.to));
    assert(data.contract[CONTRACT_TEAM / 8] == address(data.to));
    assert(data.contract[CONTRACT_SENIOR / 8] == address(data.to));
    assert(data.from[TEAM_ROSTER / 8 + 1] == address(data.from_members + 2));
    assert(data.to[TEAM_ROSTER / 8 + 1] == address(data.to_members + 2));
    assert(data.from_members[0] == 11 && data.from_members[1] == 13);
    assert(data.to_members[0] == 19 && data.to_members[1] == address(data.player));
    int move_writes = writes;
    assert(strcmp(move(), "OK already\n") == 0 && writes == move_writes);
    assert(strcmp(move_team_player(address(data.player), 9, address(data.from)), "OK moved\n") == 0);
    assert(data.player[PLAYER_TEAM / 8] == address(data.from));
    assert(data.from[TEAM_ROSTER / 8 + 1] == address(data.from_members + 3));
    assert(data.from_members[2] == address(data.player));
    assert(data.to[TEAM_ROSTER / 8 + 1] == address(data.to_members + 1));

    for (int step = 1; step <= move_writes; ++step) {
        for (int after = 0; after <= 1; ++after) {
            reset();
            struct fixture before = data;
            fail_on = step;
            fail_after = after;
            const char *result = move();
            if (step == move_writes && after && strcmp(result, "OK moved\n") == 0) continue;
            assert(strcmp(result, "ERR changed\n") == 0);
            assert(memcmp(&before, &data, sizeof(data)) == 0);
        }
    }

    reset();
    data.to[TEAM_ROSTER / 8 + 2] = data.to[TEAM_ROSTER / 8 + 1];
    assert(strcmp(move(), "ERR capacity\n") == 0 && writes == 0);
    reset();
    data.player[PLAYER_CONTRACT / 8] = 0;
    assert(strcmp(move(), "ERR contract\n") == 0 && writes == 0);
    reset();
    data.player[PLAYER_TEAM / 8] = address(data.to);
    data.contract[CONTRACT_TEAM / 8] = data.contract[CONTRACT_SENIOR / 8] = address(data.to);
    assert(strcmp(move(), "ERR membership\n") == 0 && writes == 0);
    reset();
    data.to_members[0] = address(data.player);
    assert(strcmp(move(), "ERR membership\n") == 0 && writes == 0);
    reset();
    data.to_teams[0] = address(data.from);
    assert(strcmp(move(), "ERR senior\n") == 0 && writes == 0);

    reset();
    data.player[PLAYER_TEAM / 8] = address(data.to);
    data.contract[CONTRACT_TEAM / 8] = data.contract[CONTRACT_SENIOR / 8] = address(data.to);
    data.from[TEAM_ROSTER / 8 + 2] = data.from[TEAM_ROSTER / 8 + 1];
    assert(strcmp(move_team_player(address(data.player), 9, address(data.from)), "OK moved\n") == 0);
    assert(writes == 3 && data.player[PLAYER_TEAM / 8] == address(data.from));
    assert(data.contract[CONTRACT_TEAM / 8] == address(data.from));
    assert(data.from_members[1] == address(data.player) && data.to_members[0] == 19);

    reset();
    data.from[TEAM_CAPTAIN / 8] = address(data.player) + PLAYER_IDENTITY;
    assert(strcmp(release_team_player(address(data.player), 9, address(data.from)), "OK moved\n") == 0);
    assert(!data.player[PLAYER_TEAM / 8] && !data.player[PLAYER_CONTRACT / 8]);
    assert(!data.from[TEAM_CAPTAIN / 8] && data.from_members[1] == 13);
    assert(data.from[TEAM_ROSTER / 8 + 1] == address(data.from_members + 2));
    assert(data.contract[CONTRACT_TEAM / 8] == address(data.from));
    int release_writes = writes;
    for (int step = 1; step <= release_writes; ++step) {
        reset();
        data.from[TEAM_CAPTAIN / 8] = address(data.player) + PLAYER_IDENTITY;
        struct fixture before = data;
        fail_on = step;
        assert(strcmp(release_team_player(address(data.player), 9, address(data.from)), "ERR changed\n") == 0);
        assert(memcmp(&before, &data, sizeof(data)) == 0);
    }
    for (int expand = 0; expand <= 2; ++expand) {
        setup_signing(expand);
        assert(strcmp(sign_it(1), "OK ready\n") == 0 && writes == 0);
        assert(strcmp(sign_it(0), "OK signed\n") == 0);
        assert(data.free_agent[PLAYER_TEAM / 8] == address(data.from));
        assert(data.free_agent[PLAYER_CONTRACT / 8] == address(data.pool_slots[0]));
        assert(data.pool.counters.head == address(data.pool_slots[1]) && data.pool.counters.free_count == 1 && data.pool.counters.used == 2);
        const unsigned char *created = (const unsigned char *)data.pool_slots[0];
        uint32_t wage, expires;
        memcpy(&wage, created + 0x20, 4);
        memcpy(&expires, created + 0x48, 4);
        assert(wage == 950 && expires == ((2027u << 16) | 181));
        assert(data.pool_slots[0][CONTRACT_OWNER / 8] == address(data.free_agent) + PLAYER_IDENTITY);
        assert(data.pool_slots[0][CONTRACT_TEAM / 8] == address(data.from));
        assert(created[0x57] == 0 && created[0x5D] == 255);
        for (size_t i = 0x68; i < 0xA8; ++i) assert(!created[i]);
        uint64_t *last = expand == 1 ? data.allocated_roster + 28 : expand == 2 ? data.wide_roster + 29 : data.from_members + 3;
        assert(*last == address(data.free_agent));
        assert(data.from[TEAM_ROSTER / 8 + 1] == address(last + 1));
        int sign_writes = writes;
        for (int step = 1; step <= sign_writes; ++step) {
            setup_signing(expand);
            struct fixture before = data;
            fail_on = step;
            const char *expected = expand == 1 && step == 1 ? "ERR capacity\n" : "ERR changed\n";
            assert(strcmp(sign_it(0), expected) == 0);
            assert(memcmp(&before, &data, sizeof(data)) == 0);
        }
    }
    setup_signing(1);
    deny_allocation = 1;
    assert(strcmp(sign_it(0), "ERR capacity\n") == 0 && writes == 0);
    setup_signing(0);
    data.pool_slots[0][0] = data.chunks[0];
    assert(strcmp(sign_it(0), "ERR pool\n") == 0 && writes == 0);
    setup_signing(0);
    data.free_agent[PLAYER_TEAM / 8] = address(data.to);
    assert(strcmp(sign_it(0), "ERR not_free\n") == 0 && writes == 0);
    puts("PASS: transfers, release, signing with and without extra roster capacity, rollback");
}
