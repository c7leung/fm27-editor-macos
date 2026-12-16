#!/usr/bin/env python3
"""FM27 Editor API —— 所有语义都在这层，core 只提供原始内存访问"""
import socket, tomllib, os, struct
from datetime import date
from uuid import UUID
from localization import tr

SOCK = os.environ.get("FM27_SOCK")
LAYOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout-macos.toml")

def _load_layout():
    with open(LAYOUT, "rb") as f:
        return tomllib.load(f)
LAY = _load_layout()

# Verified against the finance screen and full finance records in Steam 26797085.
NEXT_SEASON_WAGE_BUILD = UUID("F53EAD40-BD51-307F-9BD8-BA24577BF2AF").bytes
NEXT_SEASON_WAGE_FINANCE_VTABLE = 0x567A398
NEXT_SEASON_WAGE_OFFSET = 0x834
# FM 27.2.0, Steam build 27154886. db::CLUB_FINANCE vtable, from its type info in the arm64 plugin.
BUILD_2720 = UUID("ACF6B30F-5992-3577-A193-257A78A01735").bytes
NEXT_SEASON_WAGE_VTABLES = {
    NEXT_SEASON_WAGE_BUILD: NEXT_SEASON_WAGE_FINANCE_VTABLE,
    BUILD_2720: 0x56D8618,
}

# macOS Steam profiles: GAME_UI and TRAINING_MANAGER static pointer offsets.
SAVE_LAYOUTS = {
    UUID("2A2D0ED6-324E-3D0D-A27D-10AEDBD0E270").bytes: (0x5740B60, 0x5741740),
    NEXT_SEASON_WAGE_BUILD: (0x5784B60, 0x5785758),
    BUILD_2720: (0x57E0B60, 0x57E1778),
}

# Static pointer to the tactics human managers keep, and the in-game date used when signing.
TACTIC_MANAGERS = {
    NEXT_SEASON_WAGE_BUILD: 0x5788320,
    BUILD_2720: 0x57E4398,
}
SIGNING_DATES = {
    NEXT_SEASON_WAGE_BUILD: 0x5791DC8,
    BUILD_2720: 0x57EDE40,
}
# On 27.2.0 the human manager's club sits at 0xC8 instead of the layout's 0x98.
MANAGER_CLUB_OFFSETS = {
    BUILD_2720: 0xC8,
}

# The role record starts eight bytes later on Apple silicon than on Steam Windows.
# Structure observations: FMLibreEditor, docs/recon/fm27-tactics-and-value.md.
TACTIC_BUILD = UUID("F53EAD40-BD51-307F-9BD8-BA24577BF2AF").bytes
# The pairing at 0x7B4 was checked against Cheltenham's two phases on this build.
TACTIC_PAIRING = 0x7B4
TACTIC_RECORD_SIZE = TACTIC_PAIRING + 11
TACTIC_CLUB_NATION = 0xE8  # Checked against the 27.1.1 scouting save.
TACTIC_POSITIONS = dict(zip((0, *range(2, 15)),
    ("GK", "DR", "DL", "DC", "WBR", "WBL", "DM", "MR", "ML", "MC", "AMR", "AML", "AMC", "ST")))
POSITION_KEYS = ("GK", "SW", "DL", "DC", "DR", "DM", "ML", "MC", "MR", "AML", "AMC", "AMR", "ST", "WBL", "WBR")

def send(cmd, timeout=120):
    if not SOCK:
        raise ConnectionError(tr("请从 FM27 Editor.app 启动编辑器"))
    data = bytearray()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(timeout)
        connection.connect(SOCK)
        connection.sendall((cmd + "\n").encode())
        while chunk := connection.recv(1 << 16):
            data.extend(chunk)
    return data.decode("utf-8", "replace")

# ---- 原始内存 ----
def peek(addr, length):
    r = send(f"PEEK {addr:x} {length}")
    if not r.startswith("OK"):
        return None
    parts = r.split()
    try:
        return bytes.fromhex(parts[2])
    except Exception:
        return None

def poke(addr, length, value):
    # core 的 POKE 用 %llx 解析数值，必须发十六进制！
    r = send(f"POKE {addr:x} {length} {value & 0xFFFFFFFFFFFFFFFF:x}")
    return r.strip()

# ---- 数组 ----
def arrays():
    r = send("ARRAYS")
    if r == "ERR unsupported_build\n":
        raise RuntimeError(tr("当前 FM27 游戏构建未受支持"))
    if not r.startswith("OK players"):
        return None
    p = r.split()
    # OK players b e n staff b e n clubs b e n base X
    out = {}
    for i, key in enumerate(["players", "staff", "clubs"]):
        base = 2 + i * 4          # tokens: name begin end count
        out[key] = (int(p[base], 16), int(p[base+1], 16), int(p[base+2]))
    out["gp_base"] = int(p[p.index("base") + 1], 16) if "base" in p else 0
    out["corporate_offset"] = (
        int(p[p.index("corporate") + 1], 16) if "corporate" in p else LAY["club_finance"]["corporate"]
    )
    return out

def teams():
    r = send("TEAMS")
    if not r.startswith("OK"):
        return []
    lines = r.strip().split("\n")
    out = []
    for l in lines[1:]:
        if l == "." or not l.strip():
            continue
        f = l.split("|")
        if len(f) == 2:
            out.append((int(f[0], 16), int(f[1])))
    return out

# ---- 球员列表 ----
def list_players(team_ptr=0, timeout=180):
    r = send(f"LIST {team_ptr:x}" if team_ptr else "LIST", timeout=timeout)
    if not r.startswith("OK"):
        return None, 0
    lines = r.strip().split("\n")
    total = int(lines[0].split()[1]) if len(lines[0].split()) > 1 else 0
    rows = []
    for l in lines[1:]:
        if l == "." or not l.strip():
            continue
        f = l.split("|")
        if len(f) < 9:
            continue
        rows.append({
            "ptr": int(f[0], 16), "name": f[1], "ca": int(f[2]), "pa": int(f[3]),
            "cond": int(f[4]), "jaded": int(f[5]), "morale": int(f[6]),
            "uid": int(f[7]), "team": int(f[8], 16),
        })
    return rows, total

# ---- 通用字段读写 ----
FMT = {"u8": ("<B", 1), "i8": ("<b", 1), "u16": ("<H", 2), "i16": ("<h", 2),
       "u32": ("<I", 4), "i32": ("<i", 4), "u64": ("<Q", 8), "ptr": ("<Q", 8)}

def get_field(obj_ptr, section, field, size=2):
    off = LAY[section][field]
    b = peek(obj_ptr + off, size)
    if b is None:
        return None
    return int.from_bytes(b, "little", signed=(size == 1))

def set_field(obj_ptr, section, field, value, size=2):
    off = LAY[section][field]
    return poke(obj_ptr + off, size, value & ((1 << (size*8)) - 1))

def get_str(obj_ptr, section, field):
    """FM string: [u32 len][bytes]"""
    p = get_field(obj_ptr, section, field, 8)
    if not p or p < 0x10000000:
        return None
    b = peek(p, 4)
    if not b:
        return None
    ln = int.from_bytes(b, "little")
    if ln == 0 or ln > 200:
        return None
    data = peek(p + 4, ln)
    if not data:
        return None
    try:
        return data.decode("utf-8", "replace")
    except Exception:
        return None

# ---- 完整球员信息（一次 PEEK 全部） ----
def dump_player(ptr, length=0x400):
    b = peek(ptr, length)
    if b is None:
        return None
    def u(off, size, signed=False):
        return int.from_bytes(b[off:off+size], "little", signed=signed)
    P = LAY["player"]
    d = {
        "ptr": ptr,
        "uid": u(P["uid"], 4),
        "ca": u(P["current_ability"], 2),
        "pa": u(P["potential_ability"], 2, True),
        "cond": u(P["condition"], 2),
        "sharp": u(P["match_sharpness"], 2),
        "jaded": u(P["jadedness"], 2, True),
        "morale": u(P["morale"], 1),
        "height": u(P["height"], 2),
        "team": u(P["team"], 8),
        "contract": u(P["contract"], 8),
        "injuries": u(P["injuries"], 8),
        "traits": u(P["traits"], 8),
        "value": u(P["transfer_value"], 4, True),
        "asking_price": u(P["asking_price"], 4, True),
        "birth_date": _doy_to_date(u(P["date_of_birth"] + 2, 2), u(P["date_of_birth"], 2) & 0x1FF),
        "city_pointer": u(P["city_of_birth"], 8),
        "nation_pointer": u(P["nation"], 8),
        "international_caps": u(P["international_caps"], 2),
        "international_goals": u(P["international_goals"], 2),
        "u21_caps": u(P["u21_caps"], 1),
        "u21_goals": u(P["u21_goals"], 1),
        "reputation": {
            key: u(P[key + "_reputation"], 2) for key in ("home", "current", "world")
        },
        "attributes": {
            key: max(1, (b[offset] + 2) // 5)
            for key, offset in P["attributes"].items()
            if offset < len(b) and b[offset] <= 100
        },
    }
    # 名字
    name = None
    np = u(P["full_name"], 8)
    if np > 0x10000000:
        name = _read_fmstr(np)
    if not name:
        def name_entry(key):
            entry = u(P[key], 8)
            if _valid_ptr(entry):
                reference = peek(entry, 8)
                if reference:
                    pointer = int.from_bytes(reference, "little")
                    if _valid_ptr(pointer):
                        return _read_fmstr(pointer)

        name = name_entry("common_name") or " ".join(
            part for part in (name_entry("first_name"), name_entry("last_name")) if part
        )
    d["name"] = name or f"<UID {d['uid']}>"
    # 位置熟练度（15 项）
    po = P["positions"]
    d["positions"] = list(b[po:po+15]) if po+15 <= len(b) else []
    # 合同
    if d["contract"] > 0x10000000:
        cb = peek(d["contract"], 0xC8)
        if cb:
            C = LAY["contract"]
            d["happiness"] = int.from_bytes(cb[C["happiness"]:C["happiness"]+1], "little", signed=True)
            d["playing_happiness"] = int.from_bytes(cb[C["playing_time_happiness"]:C["playing_time_happiness"]+1], "little", signed=True)
            d["wage"] = int.from_bytes(cb[C["wage"]:C["wage"]+4], "little")
            d["squad_status"] = cb[C["squad_status"]]
            d["squad_number"] = cb[C["squad_number"]]
    return d

def _read_fmstr(p):
    b = peek(p, 4)
    if not b:
        return None
    ln = int.from_bytes(b, "little")
    if ln == 0 or ln > 200:
        return None
    data = peek(p + 4, ln)
    if not data:
        return None
    return data.decode("utf-8", "replace")

if __name__ == "__main__":
    print("layout sections:", list(LAY.keys()))
    print("player fields:", len(LAY["player"]))
    print("arrays:", arrays())

# ---- 球队/俱乐部名 ----
def club_name(team_ptr):
    """team+0x30 = club 指针，club+0xC0 = 名字"""
    b = peek(team_ptr + LAY["team"]["club"], 8)
    if not b:
        return None
    club = int.from_bytes(b, "little")
    if club < 0x10000000:
        return None
    return get_str(club, "club", "name")

def team_list(maxn=40):
    """返回 [(team_ptr, 名字, 人数)]，按人数降序"""
    ts = teams()
    out = []
    for tp, cnt in ts[:maxn]:
        nm = club_name(tp)
        out.append((tp, nm or f"0x{tp:x}", cnt))
    return out

def is_women_team(team_ptr):
    """club+0xB9 非 0 = 女足"""
    b = peek(team_ptr + LAY["team"]["club"], 8)
    if not b: return False
    club = int.from_bytes(b, "little")
    if club < 0x10000000: return False
    w = peek(club + LAY["club"]["women"], 1)
    return bool(w and w[0] != 0)

# ---- 球队列表缓存（避免每次启动扫 4805 队）----
CACHE = os.path.expanduser("~/.fm27editor_teams.json")

def team_cache_load():
    try:
        import json
        with open(CACHE) as f:
            return json.load(f)
    except Exception:
        return None

def team_cache_save(data):
    try:
        import json
        with open(CACHE, "w") as f:
            json.dump(data, f)
    except Exception:
        pass

def build_team_list(force=False, *, save_key=None):
    """返回 [(team_ptr, name, count, is_women, reputation)]，带缓存（按 gp_base 校验）"""
    a = arrays()
    base = a["gp_base"] if a else 0
    if not force:
        c = team_cache_load()
        if (isinstance(c, dict) and c.get("base") == base and c.get("teams")
                and (save_key is None or c.get("save_key") == list(save_key))):
            return [tuple(x) for x in c["teams"]]
    rows, _ = list_players(0)
    seen = {}
    for r in rows:
        t = r["team"]
        if t and t > 0x10000000:
            seen[t] = seen.get(t, 0) + 1
    out = []
    for tp, cnt in seen.items():
        nm = club_name(tp)
        if not nm:
            continue
        wom = is_women_team(tp)
        b = peek(tp + LAY["team"]["reputation"], 4)
        rep = int.from_bytes(b, "little") if b else 0
        out.append((tp, nm, cnt, wom, rep))
    out.sort(key=lambda x: -x[2])
    team_cache_save({"base": base, "save_key": save_key, "teams": out})
    return out

# ---- 扩展：年龄 / 国籍 / 合同 ----
def nation_name(nation_ptr):
    if nation_ptr < 0x10000000:
        return None
    return get_str(nation_ptr, "nation", "name")

def player_age(ptr):
    """date_of_birth: u16 day-of-year(低9位) + u16 year"""
    b = peek(ptr + LAY["player"]["date_of_birth"], 4)
    if not b or len(b) < 4:
        return None
    doy = int.from_bytes(b[0:2], "little") & 0x1FF
    yr = int.from_bytes(b[2:4], "little")
    if yr < 1900 or yr > 2100 or doy == 0 or doy > 366:
        return None
    import datetime
    today = datetime.date.today()
    return today.year - yr - (1 if today.timetuple().tm_yday < doy else 0)

def player_full(ptr):
    """一次取全量详情"""
    d = dump_player(ptr, 0x400)
    if not d:
        return None
    P = LAY["player"]
    d["nation"] = nation_name(d["nation_pointer"]) or "-"
    d["birth_city"] = get_str(d["city_pointer"], "city", "name") if _valid_ptr(d["city_pointer"]) else None
    d["club"] = club_name(d["team"]) if _valid_ptr(d["team"]) else None
    # 年龄
    d["age"] = player_age(ptr)
    # 性格 8 项
    d["personality"] = player_personality(ptr)
    # 合同到期（contract+0x48，格式：天数偏移）
    if d.get("contract", 0) > 0x10000000:
        cb = peek(d["contract"], 0xC8)
        if cb:
            C = LAY["contract"]
            exp = int.from_bytes(cb[C["expires"]:C["expires"]+4], "little")
            d["expires_raw"] = exp
            d["squad_status"] = cb[C["squad_status"]]
    # 合同全量（到期日 / 类型 / 工资）
    d["contract_info"] = contract_info(ptr)
    # 身价：负数视为无价
    if d.get("value", 0) < 0:
        d["value"] = 0
    # 伤病处数
    d["injury_n"] = injury_count(ptr)
    return d

def player_personality(ptr):
    """8 项性格，1..20"""
    b = peek(ptr + LAY["player"]["personality"], 8)
    return list(b) if b else None

# ---------------- 俱乐部 / 财务 / 设施 ----------------
def club_ptr(team_ptr):
    b = peek(team_ptr + LAY["team"]["club"], 8)
    if not b: return 0
    v = int.from_bytes(b, "little")
    return v if v > 0x10000000 else 0


def club_team_reputation(club):
    """The senior team's reputation, including for players out on loan."""
    if not _valid_ptr(club):
        return None
    team_list = _read_uint(club + LAY["club"]["teams"], 8)
    if not _valid_ptr(team_list):
        return None
    team = _read_uint(team_list, 8)
    if not _valid_ptr(team) or club_ptr(team) != club:
        return None
    value = get_field(team, "team", "reputation", 2)
    return value if value and value <= 10_000 else None


def club_nation(club):
    if _valid_ptr(club):
        return _read_uint(club + TACTIC_CLUB_NATION, 8)
    return 0


def _game_plugin_uuid(base):
    header = peek(base, 32)
    if header is None or len(header) != 32:
        return None
    magic, _, _, _, count, size, _, _ = struct.unpack("<8I", header)
    if magic != 0xFEEDFACF or not 0 < size <= 65536 or count > size // 8:
        return None
    commands = peek(base + 32, size)
    if commands is None or len(commands) != size:
        return None
    cursor = 0
    for _ in range(count):
        if cursor + 8 > size:
            return None
        command, length = struct.unpack_from("<II", commands, cursor)
        if length < 8 or cursor + length > size:
            return None
        if command == 0x1B:  # LC_UUID
            return commands[cursor + 8:cursor + 24] if length == 24 else None
        cursor += length
    return None


def _next_season_wage_budget_address(finance, profile):
    if not profile or not (base := profile["gp_base"]):
        return None
    vtable = peek(finance, 8)
    expected = NEXT_SEASON_WAGE_VTABLES.get(_game_plugin_uuid(base))
    if (vtable and expected is not None
            and int.from_bytes(vtable, "little") == base + expected):
        return finance + NEXT_SEASON_WAGE_OFFSET
    return None


def save_identity(profile):
    base = profile["gp_base"]
    layout = SAVE_LAYOUTS.get(_game_plugin_uuid(base)) if base else None
    if layout:
        ui = int.from_bytes(peek(base + layout[0], 8) or b"", "little")
        if _valid_ptr(ui):
            loads = peek(ui + LAY["game"]["loads"], 4)
            if loads is not None:
                return (base, ui, int.from_bytes(loads, "little"))
    return (base, profile["players"][0], profile["clubs"][0])


def managed_club_teams(profile):
    """Find the senior teams stored for the human managers in this save."""
    base = profile["gp_base"]
    layout = SAVE_LAYOUTS.get(_game_plugin_uuid(base)) if base else None
    if not layout:
        return []
    fields = LAY["familiarity"]
    manager = int.from_bytes(peek(base + layout[1], 8) or b"", "little")
    bounds = peek(manager + fields["managers"], 16) if _valid_ptr(manager) else None
    if not bounds:
        return []
    begin, end = struct.unpack("<QQ", bounds)
    if not _valid_ptr(begin) or not 0 < end - begin <= 1024 or (end - begin) % 8:
        return []
    entries = peek(begin, end - begin)
    if not entries:
        return []

    teams = {}
    for (entry,) in struct.iter_unpack("<Q", entries):
        if not _valid_ptr(entry):
            continue
        club_offset = MANAGER_CLUB_OFFSETS.get(_game_plugin_uuid(base), fields["club"])
        club = int.from_bytes(peek(entry + club_offset, 8) or b"", "little")
        if not _valid_ptr(club):
            continue
        teams_begin = int.from_bytes(peek(club + LAY["club"]["teams"], 8) or b"", "little")
        if not _valid_ptr(teams_begin):
            continue
        team = int.from_bytes(peek(teams_begin, 8) or b"", "little")
        if _valid_ptr(team) and club_ptr(team) == club:
            teams[team] = None
    return list(teams)


def _read_uint(address, size):
    return int.from_bytes(peek(address, size) or b"", "little")


def _pointer_vector(address, limit):
    bounds = peek(address, 16)
    if not bounds or len(bounds) != 16:
        return ()
    start, end = struct.unpack("<QQ", bounds)
    size = end - start
    if not _valid_ptr(start) or not 0 < size <= 8 * limit or size % 8:
        return ()
    data = peek(start, size)
    return tuple(value for (value,) in struct.iter_unpack("<Q", data)) if data and len(data) == size else ()


def _team_tactic_entry(manager, team_id, fields):
    node = _read_uint(manager + fields["teams"], 8)
    for _ in range(64):
        if not _valid_ptr(node):
            return 0
        data = peek(node, fields["key"] + 4)
        if not data or len(data) != fields["key"] + 4:
            return 0
        key = struct.unpack_from("<i", data, fields["key"])[0]
        if key == team_id:
            return node + fields["value"]
        node = struct.unpack_from("<Q", data, 0 if team_id < key else 8)[0]
    return 0


def _decode_tactic_shape(raw):
    def position(offset):
        mask = struct.unpack_from("<I", raw, offset)[0]
        side = (mask >> 20) & 3
        middle = mask & ~(3 << 20)
        if middle.bit_count() != 1 or side == 3:
            return None
        label = TACTIC_POSITIONS.get(middle.bit_length() - 1)
        return (label, ("", "L", "R")[side]) if label else None

    if not raw or len(raw) < TACTIC_RECORD_SIZE:
        return None
    with_ball = [position(0x120 + 0x48 * i) for i in range(11)]
    without_ball = [position(0x440 + 0x48 * i) for i in range(11)]
    if any(None in phase or len(set(phase)) != 11 or phase.count(("GK", "")) != 1
           for phase in (with_ball, without_ball)):
        return None
    order = raw[TACTIC_PAIRING:TACTIC_RECORD_SIZE]
    keeper = with_ball.index(("GK", ""))
    if sorted(order) != list(range(11)) or without_ball[order[keeper]] != ("GK", ""):
        return None
    return tuple(zip(with_ball, (without_ball[i] for i in order)))


def current_tactic(profile, team_ptr):
    """Read the managed team's active tactic and its stored phase pairing."""
    base = profile["gp_base"]
    build = _game_plugin_uuid(base) if base else None
    if build not in TACTIC_MANAGERS:
        raise RuntimeError(tr("当前游戏构建不支持读取双阶段战术"))
    fields = LAY["tactics"]
    manager_root = _read_uint(base + TACTIC_MANAGERS[build], 8)
    if not _valid_ptr(manager_root):
        return None
    team_id = peek(team_ptr + fields["team_id"], 4)
    if not team_id or len(team_id) != 4:
        return None
    team_id = struct.unpack("<i", team_id)[0]
    for manager in _pointer_vector(manager_root + fields["managers"], 64):
        if not _valid_ptr(manager) or not (entry := _team_tactic_entry(manager, team_id, fields)):
            continue
        blocks = _pointer_vector(entry + 0x1008, 8)
        index = peek(entry + 0x1020, 1)
        if not index or index[0] >= len(blocks) or not _valid_ptr(blocks[index[0]]):
            continue
        shape = _decode_tactic_shape(peek(blocks[index[0]], TACTIC_RECORD_SIZE))
        if shape is not None and peek(entry + 0x1020, 1) == index:
            return index[0] + 1, shape
    return None


def scouting_players(women, slot, minimum):
    positions = [POSITION_KEYS.index(place) for place, _ in slot]
    reply = send(f"SCOUT {int(women)} {positions[0]} {positions[1]} {minimum}", timeout=180)
    if not reply.startswith("OK\n") or not reply.endswith(".\n"):
        raise RuntimeError(tr("球探扫描失败，请通过新版编辑器重新启动游戏"))
    attrs = LAY["player"]["attributes"]
    offset = LAY["player"]["positions"]
    for line in reply.splitlines()[1:-1]:
        ptr, team, club, uid, ca, value, asking, free, skills = line.split("|")
        data = bytes.fromhex(skills)
        if len(data) != 69:
            continue
        yield {"ptr": int(ptr, 16), "team": int(team, 16), "owner_club": int(club, 16),
               "uid": int(uid), "ca": int(ca), "value": int(value), "asking_price": int(asking),
               "free": free == "1", "positions": list(data[:15]),
               "attributes": {key: max(1, (data[at - offset] + 2) // 5)
                              for key, at in attrs.items() if data[at - offset] <= 100}}


def club_block(team_ptr):
    """返回俱乐部完整信息：财务 + 设施 + 基本信息"""
    club = club_ptr(team_ptr)
    if not club:
        return None
    out = {"club_ptr": club, "team_ptr": team_ptr}
    # 基本信息
    out["name"] = get_str(club, "club", "name")
    out["short_name"] = get_str(club, "club", "short_name")
    b = peek(club + LAY["club"]["uid"], 4)
    out["uid"] = int.from_bytes(b, "little") if b else 0
    # 财务
    fb = peek(club + LAY["club"]["finance"], 8)
    fin = int.from_bytes(fb, "little") if fb else 0
    if fin > 0x10000000:
        out["finance_ptr"] = fin
        CF = LAY["club_finance"]
        for k in ("balance", "transfer_budget", "total_wage_budget",
                  "wage_budget", "ticket_price"):
            v = peek(fin + CF[k], 4)
            if v:
                out[k] = int.from_bytes(v, "little", signed=(k in ("balance",)))
        profile = arrays()
        if profile:
            value = peek(fin + profile["corporate_offset"], 1)
            if value:
                out["corporate"] = value[0]
            address = _next_season_wage_budget_address(fin, profile)
            if address is not None and (value := peek(address, 4)) and len(value) == 4:
                budget = int.from_bytes(value, "little", signed=True)
                if budget == -1:
                    out["next_season_wage_budget"] = None
                elif check_range("next_season_wage_budget", budget)[0]:
                    out["next_season_wage_budget"] = budget
    # 设施
    ib = peek(club + LAY["club"]["info"], 8)
    info = int.from_bytes(ib, "little") if ib else 0
    if info > 0x10000000:
        out["info_ptr"] = info
        CI = LAY["club_info"]
        for k in ("training", "youth_facilities", "youth_coaching",
                  "youth_recruitment", "founded", "season_tickets"):
            v = peek(info + CI[k], 2 if k in ("founded", "season_tickets") else 1)
            if v:
                out[k] = int.from_bytes(v, "little")
    return out


def team_details(team_ptr):
    """Read the selected squad and its stadium from the supported macOS layout."""
    team = {
        "kind": get_field(team_ptr, "team", "kind", 1),
        "age_limit": get_field(team_ptr, "team", "age_limit", 1),
        "reputation": get_field(team_ptr, "team", "reputation", 2),
    }
    stadium_ptr = get_field(team_ptr, "stadium", "team_pointer", 8)
    if not stadium_ptr or not _valid_ptr(stadium_ptr):
        return team
    name = get_str(stadium_ptr, "stadium", "name")
    if name:
        team["stadium"] = {
            "name": name,
            **{key: get_field(stadium_ptr, "stadium", key, 4)
               for key in ("capacity", "seating", "used", "expansion")},
        }
    return team


def related_squads(info, known_teams):
    """List distinct loaded squads belonging to the same club record."""
    squads = [
        (ptr, count, reputation)
        for ptr, name, count, _, reputation in known_teams
        if name == info["name"] and club_ptr(ptr) == info["club_ptr"]
    ]
    return sorted(squads, key=lambda row: (-row[2], -row[1]))

def set_club_field(team_ptr, key, value):
    """写俱乐部财务/设施字段，返回是否成功"""
    club = club_ptr(team_ptr)
    if not club: return False
    if key in ("balance", "transfer_budget", "total_wage_budget", "wage_budget",
               "next_season_wage_budget", "ticket_price", "corporate"):
        b = peek(club + LAY["club"]["finance"], 8)
        if not b: return False
        fin = int.from_bytes(b, "little")
        if fin < 0x10000000: return False
        if key == "next_season_wage_budget":
            if type(value) is not int or not check_range(key, value)[0]:
                return False
            address = _next_season_wage_budget_address(fin, arrays())
            if address is None:
                return False
            previous = peek(address, 4)
            if previous is None or len(previous) != 4:
                return False
            previous_budget = int.from_bytes(previous, "little", signed=True)
            if previous_budget != -1 and not check_range(key, previous_budget)[0]:
                return False
            expected = value.to_bytes(4, "little", signed=True)
            if previous == expected:
                return True
            return poke(address, 4, value).startswith("OK") and peek(address, 4) == expected
        if key == "corporate":
            profile = arrays()
            if not profile:
                return False
            off, size = profile["corporate_offset"], 1
        else:
            off, size = LAY["club_finance"][key], 4
        base = fin
    else:
        b = peek(club + LAY["club"]["info"], 8)
        if not b: return False
        info = int.from_bytes(b, "little")
        if info < 0x10000000: return False
        off, size = LAY["club_info"][key], (2 if key in ("founded", "season_tickets") else 1)
        base = info
    r = poke(base + off, size, value)
    return r.strip().startswith("OK")

# ---------------- 安全范围（超出会崩游戏）----------------
FIELD_RANGES = {
    # 球员
    "current_ability":  (1, 200),
    "potential_ability":(1, 200),
    "condition":        (0, 10000),
    "match_sharpness":  (0, 10000),
    "jadedness":        (-500, 500),
    "morale":           (1, 20),
    "height":           (150, 220),
    # 合同
    "happiness":            (0, 100),
    "playing_time_happiness":(0, 100),
    "squad_number":     (0, 99),
    # 俱乐部
    "training":         (1, 20),
    "youth_facilities": (1, 20),
    "youth_coaching":   (1, 20),
    "youth_recruitment":(1, 20),
    "balance":          (-2_000_000_000, 2_000_000_000),
    "transfer_budget":  (0, 2_000_000_000),
    "total_wage_budget":(0, 2_000_000_000),
    "next_season_wage_budget": (0, 2_000_000_000),
    "wage_budget":      (0, 2_000_000_000),
}

# UI 里字段名 -> 范围键
UI_KEY_MAP = {
    "ca": "current_ability", "pa": "potential_ability",
    "cond": "condition", "sharp": "match_sharpness",
    "jaded": "jadedness", "morale": "morale",
    "height": "height",
    "happiness": "happiness", "playing_happiness": "playing_time_happiness",
}

def field_range(field):
    k = UI_KEY_MAP.get(field, field)
    return FIELD_RANGES.get(k)

def check_range(field, value):
    """返回 (ok, lo, hi)"""
    r = field_range(field)
    if not r:
        return True, None, None
    lo, hi = r
    return (lo <= value <= hi), lo, hi


# ==================== 合同 / 身价 / 伤病 / 转会 ====================
import datetime as _dt

CONTRACT_TYPES = {
    0: "未定义", 1: "全职", 2: "青年", 3: "兼职",
    4: "业余", 5: "非合同", 11: "MLS资深",
}

CONTRACT_RANGES = {
    "expires_year":  (2000, 2060),
    "transfer_value": (0, 500_000_000),
    "wage":          (0, 1_000_000),
    "contract_type": (1, 11),
}

def _valid_ptr(v):
    return 0x10000000 < v < 0x8000000000

def contract_ptr(player_ptr):
    b = peek(player_ptr + LAY["player"]["contract"], 8)
    if not b:
        return 0
    v = int.from_bytes(b, "little")
    return v if _valid_ptr(v) else 0

def _doy_to_date(year, doy):
    if not (1900 < year < 2100 and 1 <= doy <= 366):
        return None
    try:
        return (_dt.date(year, 1, 1) + _dt.timedelta(days=doy - 1)).isoformat()
    except Exception:
        return None

def contract_info(player_ptr):
    """合同全量：到期日 / 类型 / 工资 / 定位"""
    cp = contract_ptr(player_ptr)
    if not cp:
        return None
    C = LAY["contract"]
    b = peek(cp, 0xD0)
    if not b:
        return None
    def u32(o):
        return int.from_bytes(b[o:o+4], "little")
    out = {"ptr": cp}
    out["wage"] = u32(C["wage"])
    for k in ("signed", "expires", "joined"):
        v = u32(C[k])
        out[k + "_raw"] = v
        out[k + "_year"] = v >> 16
        out[k + "_doy"] = v & 0xFFFF
        out[k + "_date"] = _doy_to_date(v >> 16, v & 0xFFFF)
    ct = b[C["contract_type"]]
    out["contract_type"] = ct
    out["contract_type_cn"] = CONTRACT_TYPES.get(ct, f"类型{ct}")
    out["squad_status"] = b[C["squad_status"]]
    out["squad_number"] = b[C["squad_number"]]
    out["happiness"] = b[C["happiness"]]
    out["playing_time_happiness"] = b[C["playing_time_happiness"]]
    return out

def set_contract_year(player_ptr, year):
    """只改到期年份，保留月日"""
    cp = contract_ptr(player_ptr)
    if not cp:
        return False
    C = LAY["contract"]
    b = peek(cp + C["expires"], 4)
    if not b:
        return False
    v = int.from_bytes(b, "little")
    doy = v & 0xFFFF
    return poke(cp + C["expires"], 4, ((year & 0xFFFF) << 16) | doy).startswith("OK")

def set_wage(player_ptr, wage):
    cp = contract_ptr(player_ptr)
    if not cp:
        return False
    return poke(cp + LAY["contract"]["wage"], 4, wage).startswith("OK")

def set_contract_type(player_ptr, t):
    cp = contract_ptr(player_ptr)
    if not cp:
        return False
    return poke(cp + LAY["contract"]["contract_type"], 1, t).startswith("OK")

# ---- 身价 ----
def get_transfer_value(player_ptr):
    b = peek(player_ptr + LAY["player"]["transfer_value"], 4)
    return int.from_bytes(b, "little") if b else None

def set_transfer_value(player_ptr, value):
    return poke(player_ptr + LAY["player"]["transfer_value"], 4, value).startswith("OK")

# ---- 伤病 ----
# player+0xF0 指向 injury record；record 里：
#   +0x00/0x08/0x10 = 当前伤病 vector (begin/end/cap)
#   +0x18/0x20/0x28 = 停赛/缺席 vector（对应 layout [ban].list = 0x18）
INJ_BEGIN, INJ_END = 0x00, 0x08

def _injury_list(player_ptr):
    b = peek(player_ptr + LAY["player"]["injuries"], 8)
    if not b:
        return None
    ip = int.from_bytes(b, "little")
    if not _valid_ptr(ip):
        return None
    bb = peek(ip + INJ_BEGIN, 8)
    eb = peek(ip + INJ_END, 8)
    if not bb or not eb:
        return None
    return ip, int.from_bytes(bb, "little"), int.from_bytes(eb, "little")

def injury_count(player_ptr):
    r = _injury_list(player_ptr)
    if not r:
        return None
    ip, begin, end = r
    if end <= begin:
        return 0
    # 元素大小未知，按最少 8 字节估算
    return max(1, (end - begin) // 8)

def clear_injuries(player_ptr):
    """把伤病列表 end 拉回 begin = 清空。返回 True 表示已无伤/清除成功"""
    r = _injury_list(player_ptr)
    if not r:
        return False
    ip, begin, end = r
    if begin == end:
        return True
    return poke(ip + INJ_END, 8, begin).startswith("OK")

# ---- 搬人 ----
class TransferError(RuntimeError):
    def __init__(self, message, *, stop_batch=False):
        super().__init__(tr(message))
        self.stop_batch = stop_batch


def _transfer_reply(reply):
    if reply == "OK moved":
        return True
    if reply == "OK already":
        raise TransferError("该球员已在目标一线队")
    errors = {
        "ERR unknown": ("请退出 FM27，再从新版编辑器启动游戏以启用转队修复", True),
        "ERR senior": ("即时转队仅支持两家俱乐部的一线队", False),
        "ERR contract": ("球员没有可转移的一线队合同。自由身请在游戏中签约。", False),
        "ERR membership": ("球员所属球队与实际名单不一致，或无法核对名单，已取消转队", False),
        "ERR capacity": ("目标一线队名单没有可用空间，已取消转队", True),
        "ERR changed": ("转队时数据发生变化，未完成转队。请刷新名单后重试。", True),
        "ERR rollback": ("无法确认回滚完成。请停止编辑并读回转队前的存档。", True),
        "ERR signing_build": ("当前 FM27 构建不支持签入自由球员", True),
        "ERR terms": ("周薪或到期日无效。到期日须晚于存档中的今天。", False),
        "ERR not_free": ("该球员目前仍有球队或合同，无法按自由身签入", False),
        "ERR eligibility": ("该球员与目标一线队不匹配", False),
        "ERR template": ("目标球队没有可验证的成年球员合同可作模板", False),
        "ERR pool": ("无法验证合同时的可用位置，已取消签约", True),
    }
    if reply in errors:
        message, stop_batch = errors[reply]
        raise TransferError(message, stop_batch=stop_batch)
    return False


def transfer_player(player_ptr, new_team_ptr, *, expected_uid):
    """Move the player, contract and both native senior rosters together."""
    return _transfer_reply(send(f"MOVE2 {player_ptr:x} {new_team_ptr:x} {expected_uid}").strip())


def signing_game_date():
    profile = arrays()
    build = _game_plugin_uuid(profile["gp_base"]) if profile and profile["gp_base"] else None
    if not profile or not profile["players"][2] or build not in SIGNING_DATES:
        raise TransferError("当前 FM27 构建不支持签入自由球员")
    raw = _read_uint(profile["gp_base"] + SIGNING_DATES[build], 4)
    value = _doy_to_date(raw >> 16, raw & 0x1FF)
    if not value or not 1900 <= raw >> 16 <= 2200:
        raise TransferError("无法读取存档中的日期")
    return date.fromisoformat(value)


def sign_free_agent(player_ptr, team_ptr, *, expected_uid, wage, expires, dry_run=False):
    if type(wage) is not int or not 0 <= wage <= 1_000_000 or type(expires) is not date:
        raise TransferError("周薪或到期日无效。到期日须晚于存档中的今天。")
    packed = (expires.year << 16) | expires.timetuple().tm_yday
    command = "SIGNCHECK" if dry_run else "SIGN"
    reply = send(f"{command} {player_ptr:x} {team_ptr:x} {expected_uid} {wage} {packed}").strip()
    return (reply == ("OK ready" if dry_run else "OK signed")) or _transfer_reply(reply)


def release_player(player_ptr, *, expected_uid):
    """Release a player from the managed senior squad after checking active selections."""
    profile = arrays()
    build = _game_plugin_uuid(profile["gp_base"]) if profile and profile["gp_base"] else None
    if not profile or not profile["players"][2] or build not in TACTIC_MANAGERS:
        raise TransferError("当前游戏构建不支持核对解约所需的战术名单")
    team = get_field(player_ptr, "player", "team", 8)
    if not team or team not in managed_club_teams(profile):
        raise TransferError("只能释放当前执教球队的一线队球员")
    if get_field(player_ptr, "player", "uid", 4) != expected_uid:
        return False
    selection = LAY["selection"]
    person = _read_uint(player_ptr + selection["player_person"], 4)
    club_teams = _pointer_vector(club_ptr(team) + LAY["club"]["teams"], 32)
    tactics = LAY["tactics"]
    tactics_root = _read_uint(profile["gp_base"] + TACTIC_MANAGERS[build], 8)
    managers = _pointer_vector(tactics_root + tactics["managers"], 64) if _valid_ptr(tactics_root) else ()
    if not person or person == 0xFFFFFFFF or not club_teams or not managers:
        raise TransferError("无法核对执教球队的比赛名单，已取消解约")
    verified_senior = False
    for squad in club_teams:
        raw_id = peek(squad + tactics["team_id"], 4) if _valid_ptr(squad) else None
        if not raw_id or len(raw_id) != 4:
            raise TransferError("无法核对执教球队的比赛名单，已取消解约")
        ident = struct.unpack("<i", raw_id)[0]
        for manager in managers:
            entry = _team_tactic_entry(manager, ident, tactics)
            if not entry:
                continue
            # In 26797085 the prepared selection starts immediately before its +0x1008 list.
            table = peek(entry + 0x1000 + selection["slots"], 4 * selection["count"])
            if not table or len(table) != 4 * selection["count"]:
                raise TransferError("无法核对执教球队的比赛名单，已取消解约")
            if any(value == person for (value,) in struct.iter_unpack("<I", table)):
                raise TransferError("请先在 FM27 中把该球员从首发和替补名单移除，再释放为自由身")
            verified_senior |= squad == team
    if not verified_senior:
        raise TransferError("无法核对执教球队的比赛名单，已取消解约")
    return _transfer_reply(send(f"RELEASE {player_ptr:x} {team:x} {expected_uid}").strip())
