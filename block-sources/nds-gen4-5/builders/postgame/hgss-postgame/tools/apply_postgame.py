#!/usr/bin/env python3
# is2l Un-Nerf post-game for HeartGold/SoulSilver: applies the post-game script edits to the work copy
# of pret pokeheartgold. Always starts again from the read-only pristine scripts, so it can be rerun.
import os, re, json, glob, shutil, sys, collections

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRISTINE = os.environ.get("PRET_HGSS", os.path.expanduser("~/AI/pret/pokeheartgold"))
TREE = os.environ.get("PG_TREE", os.path.join(HERE, "pokeheartgold"))
SD = "files/fielddata/script/scr_seq"
DATA = os.path.join(HERE, "tools", "data")
BUILD = os.environ.get("PG_BUILD", os.path.join(HERE, "build"))

changed = set()
report = []
cache = {}


def sp(name):
    return os.path.join(TREE, SD, name)


def rd(name):
    if name not in cache:
        cache[name] = open(sp(name), encoding="utf-8").read()
    return cache[name]


def wr(name, text):
    cache[name] = text
    changed.add(name)


def replace_once(name, old, new):
    t = rd(name)
    n = t.count(old)
    if n != 1:
        raise SystemExit("%s: expected exactly one match for %r, found %d" % (name, old[:80], n))
    wr(name, t.replace(old, new))


def add_include(name):
    t = rd(name)
    if '#include "macros/postgame.inc"' in t:
        return
    old = '#include "macros/script.inc"\n'
    if old not in t:
        raise SystemExit("%s has no script.inc include" % name)
    wr(name, t.replace(old, old + '#include "macros/postgame.inc"\n', 1))


def reset():
    src = os.path.join(PRISTINE, SD)
    dst = os.path.join(TREE, SD)
    for f in os.listdir(src):
        if f.endswith(".s") or f.endswith(".h"):
            shutil.copyfile(os.path.join(src, f), os.path.join(dst, f))
    shutil.copyfile(os.path.join(HERE, "src", "postgame.inc"), os.path.join(TREE, "asm", "macros", "postgame.inc"))


def bank_file(bank):
    if bank is None:
        return None
    return bank[:-4] + ".s" if bank.endswith("_bin") else bank


def load_maps():
    t = open(os.path.join(TREE, "src/data/map_headers.h")).read()
    rows = []
    for k, b in re.findall(r"\[(MAP_\w+)\]\s*=\s*\{(.*?)\n\s*\},", t, re.S):
        def g(f):
            m = re.search(r"\." + f + r"\s*=\s*(\w+)", b)
            return m.group(1) if m else None
        rows.append({"map": k, "scripts": bank_file(g("scriptsBank")), "hdr": bank_file(g("scriptHeaderBank")),
                     "events": g("eventsBank")})
    return rows


MAPS = load_maps()


def pair_for_events(evname):
    rows = [r for r in MAPS if r["events"] == "NARC_zone_event_%s_bin" % evname]
    pairs = {(r["scripts"], r["hdr"]) for r in rows}
    if len(pairs) != 1:
        raise SystemExit("zone_event %s maps to %r" % (evname, pairs))
    return pairs.pop()


def pair_for_scripts(sfile):
    pairs = {(r["scripts"], r["hdr"]) for r in MAPS if r["scripts"] == sfile}
    if len(pairs) != 1:
        raise SystemExit("scripts %s maps to %r" % (sfile, pairs))
    return pairs.pop()


ZONE = {}
for f in glob.glob(os.path.join(TREE, "files/fielddata/eventdata/zone_event/*.json")):
    ZONE[os.path.basename(f)[:-5]] = json.load(open(f))


PREFER = {"FLAG_HIDE_BURNED_TOWER_STATIC_SUICUNE": "204_D18R0102"}


def pair_for_flag(flag):
    hits = [ev for ev, d in ZONE.items() for o in d.get("objects", []) if o.get("eventFlag") == flag]
    hits = sorted(set(hits))
    if flag in PREFER and PREFER[flag] in hits:
        hits = [PREFER[flag]]
    if len(hits) != 1:
        raise SystemExit("object flag %s found in %r" % (flag, hits))
    return pair_for_events(hits[0])


def item_ids():
    ids = {}
    for l in open(os.path.join(TREE, "include/constants/items.h")):
        m = re.match(r"#define (ITEM_\w+)\s+(\d+)", l)
        if m:
            ids[m.group(1)] = int(m.group(2))
    return ids


ITEMS = item_ids()
ITEMNAME = {v: k for k, v in ITEMS.items()}

UNITS = collections.OrderedDict()


def add_unit(pair, lines, tag):
    UNITS.setdefault(pair, []).append((tag, lines))


def collect_itemballs():
    s = rd("scr_seq_0141.s")
    item = {}
    for m in re.finditer(r"^scr_seq_0141_(\d+):\n\s+SetVar VAR_SPECIAL_x8008, (\d+)", s, re.M):
        item[7000 + int(m.group(1))] = int(m.group(2))
    std = {}
    for l in open(os.path.join(TREE, "include/constants/std_script.h")):
        m = re.match(r"#define (std_itemball_\w+)\s+(\d+)", l)
        if m:
            std[m.group(1)] = int(m.group(2))
    tm_flags = set()
    for l in open(os.path.join(DATA, "hg_regen_table.tsv")):
        p = l.rstrip("\n").split("\t")
        if len(p) >= 5 and p[4] == "ball":
            tm_flags.add(p[1])
    extra = {ITEMS[n] for n in ("ITEM_RARE_CANDY", "ITEM_PP_UP", "ITEM_PP_MAX", "ITEM_HP_UP", "ITEM_PROTEIN",
                                "ITEM_IRON", "ITEM_CALCIUM", "ITEM_ZINC", "ITEM_CARBOS")}
    n = 0
    for ev in sorted(ZONE):
        for o in ZONE[ev].get("objects", []):
            sid = o.get("scriptId")
            if not isinstance(sid, str) or sid not in std:
                continue
            it = item.get(std[sid], 0)
            flag = o.get("eventFlag")
            if flag in tm_flags or it in extra:
                pair = pair_for_events(ev)
                add_unit(pair, ["\tClearFlag %s" % flag], "ball %s %s" % (ITEMNAME.get(it, it), flag))
                n += 1
    found = {u[0].split()[-1] for v in UNITS.values() for u in v}
    missing = tm_flags - found
    if missing:
        raise SystemExit("TM ball flags not found in zone events: %r" % sorted(missing))
    report.append("item balls regenerating: %d (21 single-copy TMs + vitamins, Rare Candy, PP Up/Max)" % n)


GIFT_FLAGS = [
    ("scr_seq_0877_T24GYM0101.s", "FLAG_GOT_TM01_FROM_CHUCK"),
    ("scr_seq_0760_T04GYM0101.s", "FLAG_GOT_TM03_FROM_MISTY"),
    ("scr_seq_0232_R32.s", "FLAG_GOT_TM05_FROM_ROUTE_32_MAN"),
    ("scr_seq_0932_T28GYM0101.s", "FLAG_GOT_TM07_FROM_PRYCE"),
    ("scr_seq_0031_D23R0103.s", "FLAG_GOT_TM11_FROM_RADIO_TOWER_WOMAN"),
    ("scr_seq_0786_T07GYM0101.s", "FLAG_GOT_TM19_FROM_ERIKA"),
    ("scr_seq_0913_T26GYM0101.s", "FLAG_GOT_TM23_FROM_JASMINE"),
    ("scr_seq_0778_T06GYM0101.s", "FLAG_GOT_TM34_FROM_LT_SURGE"),
    ("scr_seq_0222_R27R0101.s", "FLAG_GOT_TM37_FROM_ROUTE_27_WOMAN"),
    ("scr_seq_0224_R28R0101.s", "FLAG_GOT_TM47_FROM_ROUTE_28_CELEBRITY"),
    ("scr_seq_0829_T11GYM0101.s", "FLAG_GOT_TM48_FROM_SABRINA"),
    ("scr_seq_0015_D11R0106.s", "FLAG_GOT_TM50_FROM_BLAINE"),
    ("scr_seq_0752_T03GYM0101.s", "FLAG_GOT_TM80_FROM_BROCK"),
    ("scr_seq_0809_T08GYM0101.s", "FLAG_GOT_TM84_FROM_JANINE"),
    ("scr_seq_0741_T02.s", "FLAG_GOT_TM85_FROM_VIRIDIAN_CITY_MAN"),
    ("scr_seq_0743_T02GYM0101.s", "FLAG_GOT_TM92_FROM_BLUE"),
    ("scr_seq_0181_R05R0202.s", "FLAG_UNK_164"),
    ("scr_seq_0869_T23GYM0102.s", "FLAG_GOT_TM89_FROM_BUGSY"),
    ("scr_seq_0886_T25GYM0101.s", "FLAG_GOT_TM45_FROM_WHITNEY"),
    ("scr_seq_0922_T27GYM0101.s", "FLAG_GOT_TM30_FROM_MORTY"),
]


def collect_gifts():
    for sfile, flag in GIFT_FLAGS:
        if re.search(r"\b%s\b" % flag, rd(sfile)) is None:
            raise SystemExit("%s not used in %s" % (flag, sfile))
        add_unit(pair_for_scripts(sfile), ["\tClearFlag %s" % flag], "gift %s" % flag)
    report.append("gift givers re-armed on map entry: %d (+ Falkner once per visit, + Pryce re-give branch)" % len(GIFT_FLAGS))


LEGENDS = [
    ("FLAG_HIDE_CERULEAN_CAVE_MEWTWO", ["\tClearFlag FLAG_HIDE_CERULEAN_CAVE_MEWTWO"]),
    ("FLAG_HIDE_SEAFOAM_ISLAND_ARTICUNO", ["\tClearFlag FLAG_HIDE_SEAFOAM_ISLAND_ARTICUNO"]),
    ("FLAG_HIDE_MT_SILVER_CAVE_MOLTRES", ["\tClearFlag FLAG_HIDE_MT_SILVER_CAVE_MOLTRES"]),
    ("FLAG_HIDE_ROUTE_10_ZAPDOS", ["\tCheckBadge BADGE_EARTH, VAR_TEMP_x4004", "\tCompare VAR_TEMP_x4004, 1",
                                   "\tGoToIfNe {L}", "\tClearFlag FLAG_HIDE_ROUTE_10_ZAPDOS"]),
    ("FLAG_HIDE_BELL_TOWER_HO_OH", ["\tClearFlag FLAG_HIDE_BELL_TOWER_HO_OH"]),
    ("FLAG_HIDE_WHIRL_ISLAND_LUGIA", ["\tClearFlag FLAG_HIDE_WHIRL_ISLAND_LUGIA"]),
    ("FLAG_HIDE_ROUTE_36_SUDOWOODO", ["\tClearFlag FLAG_HIDE_ROUTE_36_SUDOWOODO"]),
    ("FLAG_HIDE_LAKE_OF_RAGE_RED_GYARADOS", ["\tClearFlag FLAG_HIDE_LAKE_OF_RAGE_RED_GYARADOS"]),
    ("FLAG_HIDE_ROUTE_12_SNORLAX", ["\tGoToIfUnset FLAG_SNORLAX_MEET, {L}", "\tClearFlag FLAG_HIDE_ROUTE_12_SNORLAX"]),
    ("FLAG_HIDE_BURNED_TOWER_STATIC_SUICUNE", ["\tCompare VAR_SCENE_ROUTE_25, 3", "\tGoToIfNe {L}",
                                               "\tClearFlag FLAG_HIDE_BURNED_TOWER_STATIC_SUICUNE",
                                               "{L}:",
                                               "\tCompare VAR_ROAMER_RAIKOU_STATUS, 0", "\tGoToIfEq {L}b",
                                               "\tSetVar VAR_ROAMER_RAIKOU_STATUS, 0", "\tCreateRoamer 0",
                                               "{L}b:",
                                               "\tCompare VAR_ROAMER_ENTEI_STATUS, 0", "\tGoToIfEq {L}c",
                                               "\tSetVar VAR_ROAMER_ENTEI_STATUS, 0", "\tCreateRoamer 1",
                                               "{L}c:"]),
    ("FLAG_HIDE_EMBEDDED_TOWER_RAYQUAZA", ["\tClearFlag FLAG_HIDE_EMBEDDED_TOWER_RAYQUAZA"]),
    ("FLAG_HIDE_PEWTER_CITY_LATIOS", ["\tCompare VAR_UNK_4083, 5", "\tGoToIfNe {L}", "\tSetVar VAR_UNK_4083, 4"]),
]

TOWER = [
    ("FLAG_HIDE_EMBEDDED_TOWER_GROUDON", "GoToIfEq"),
    ("FLAG_HIDE_EMBEDDED_TOWER_KYOGRE", "GoToIfNe"),
]


def collect_legends():
    for flag, lines in LEGENDS:
        add_unit(pair_for_flag(flag), lines, "legend %s" % flag)
    vermilion = pair_for_scripts("scr_seq_0776_T06.s")
    add_unit(vermilion, ["\tCompare VAR_ROAMER_LATIAS_STATUS, 0", "\tGoToIfEq {L}",
                         "\tSetVar VAR_ROAMER_LATIAS_STATUS, 0", "\tCreateRoamer 2", "{L}:",
                         "\tCompare VAR_ROAMER_LATIOS_STATUS, 0", "\tGoToIfEq {L}b",
                         "\tSetVar VAR_ROAMER_LATIOS_STATUS, 0", "\tCreateRoamer 3", "{L}b:"],
             "roamers Latias/Latios")
    for flag, br in TOWER:
        add_unit(pair_for_flag(flag), ["\tClearFlag FLAG_BEAT_OR_ESCAPED_FROM_GROUDON_OR_KYOGRE",
                                       "\tCompare VAR_SCENE_EMBEDDED_TOWER, 4", "\tGoToIfLt {L}",
                                       "\tGetGameVersion VAR_TEMP_x4000", "\tCompare VAR_TEMP_x4000, 7",
                                       "\t%s _0040" % br, "\tGoTo _004A"], "tower %s" % flag)
    report.append("legendary/static places re-armed on entry: %d + roamers + Embedded Tower" % len(LEGENDS))


def scrdef_labels(text):
    head = text.split("ScrDefEnd", 1)[0]
    return re.findall(r"^\tScrDef (\S+)", head, re.M)


def compose(units, sfile):
    out = ["\tGoToIfUnset FLAG_GAME_CLEAR, _pg_tr_end"]
    for i, (tag, lines) in enumerate(units):
        lab = "_pg_tr_%d" % i
        body = [l.replace("{L}", lab) for l in lines]
        out.append("\t// %s" % tag)
        out += body
        jumps = any(re.search(r"\b%s\b" % lab, l) for l in body if not l.endswith(":"))
        if jumps and ("%s:" % lab) not in body:
            out.append("%s:" % lab)
    out.append("_pg_tr_end:")
    return out


def insert_transitions():
    for (sfile, hfile), units in UNITS.items():
        s = rd(sfile)
        h = rd(hfile)
        block = compose(units, sfile)
        m = re.search(r"^\s*InitScriptEntry_OnTransition (.+)$", h, re.M)
        if m:
            expr = m.group(1).strip()
            mm = re.match(r"_EV_(scr_seq_\w+?_\d+) \+ 1$", expr)
            if mm:
                label = mm.group(1)
            else:
                idx = int(expr.split("+")[0].strip())
                label = scrdef_labels(s)[idx]
            key = "\n%s:\n" % label
            if s.count(key) != 1:
                raise SystemExit("%s: OnTransition label %s not found once" % (sfile, label))
            s = s.replace(key, key + "\n".join(block) + "\n", 1)
            how = "prepended to %s" % label
        else:
            labels = scrdef_labels(s)
            idx = len(labels)
            name = "_pg_scr_transition"
            if "\tScrDefEnd" not in s:
                raise SystemExit("%s has no ScrDefEnd" % sfile)
            s = s.replace("\tScrDefEnd", "\tScrDef %s\n\tScrDefEnd" % name, 1)
            s = s.rstrip("\n") + "\n\n%s:\n%s\n\tEnd\n\t.balign 4, 0\n" % (name, "\n".join(block))
            if "\tInitScriptEntryEnd" not in h:
                raise SystemExit("%s has no InitScriptEntryEnd" % hfile)
            h = h.replace("\tInitScriptEntryEnd", "\tInitScriptEntry_OnTransition %d\n\tInitScriptEntryEnd" % (idx + 1), 1)
            wr(hfile, h)
            how = "new OnTransition script %d" % idx
        wr(sfile, s)
        sharing = [r["map"] for r in MAPS if r["scripts"] == sfile]
        report.append("%s (%s): %s; %d units; maps %s" % (sfile, hfile, how, len(units), ",".join(sharing[:4]) + ("..." if len(sharing) > 4 else "")))


def edit_tower_catch():
    for f, mon in (("scr_seq_0133_D52R0101.s", "GROUDON"), ("scr_seq_0134_D52R0102.s", "KYOGRE")):
        replace_once(f, "\tSetVar VAR_SCENE_EMBEDDED_TOWER, 4\n\tSetFlag FLAG_CAUGHT_%s\n" % mon,
                     "\tCompare VAR_SCENE_EMBEDDED_TOWER, 4\n\tGoToIfGe _pg_tower_keep\n"
                     "\tSetVar VAR_SCENE_EMBEDDED_TOWER, 4\n_pg_tower_keep:\n\tSetFlag FLAG_CAUGHT_%s\n" % mon)


def edit_other_tower():
    for f, mon, jump in (("scr_seq_0133_D52R0101.s", "GROUDON", "GoToIfNe"), ("scr_seq_0134_D52R0102.s", "KYOGRE", "GoToIfEq")):
        room = f[13:21]
        replace_once(f, "scr_seq_%s_001:\n" % room,
                     "scr_seq_%s_001:\n\tGetGameVersion VAR_TEMP_x4000\n\tCompare VAR_TEMP_x4000, 7\n\t%s _xs_end\n"
                     "\tCompare VAR_SCENE_EMBEDDED_TOWER, 4\n\tGoToIfNe _xs_end\n\tGoToIfSet FLAG_CAUGHT_%s, _xs_end\n"
                     "\tGoTo _0072\n_xs_end:\n" % (room, jump, mon))
    f = "scr_seq_0260_R47.s"
    for tag, other, join in (("a", "_004F", "_0067"), ("b", "_0148", "_0160")):
        old = ("\tGetGameVersion VAR_TEMP_x4000\n\tCompare VAR_TEMP_x4000, 7\n\tGoToIfNe %s\n"
               "\tMoveWarp 4, 87, 385\n\tMoveWarp 5, 87, 389\n\tMoveWarp 6, 87, 385\n\tGoTo %s\n" % (other, join))
        new = ("\tGetGameVersion VAR_TEMP_x4000\n\tCompare VAR_SCENE_EMBEDDED_TOWER, 4\n\tGoToIfNe _xs_%s0\n"
               "\tCompare VAR_TEMP_x4000, 7\n\tGoToIfNe _xs_%s1\n\tGoToIfSet FLAG_CAUGHT_GROUDON, _xs_%s0\n\tGoTo %s\n"
               "_xs_%s1:\n\tGoToIfSet FLAG_CAUGHT_KYOGRE, _xs_%s0\n\tGoTo _xs_%s2\n"
               "_xs_%s0:\n\tCompare VAR_TEMP_x4000, 7\n\tGoToIfNe %s\n_xs_%s2:\n"
               "\tMoveWarp 4, 87, 385\n\tMoveWarp 5, 87, 389\n\tMoveWarp 6, 87, 385\n\tGoTo %s\n"
               % (tag, tag, tag, other, tag, tag, tag, tag, other, tag, join))
        replace_once(f, old, new)


def edit_events():
    f = "scr_seq_0092_D36R0101.s"
    add_include(f)
    replace_once(f, "\tFollowerPokeIsEventTrigger EVENT_SPIKY_EARED_PICHU, VAR_TEMP_x4000, VAR_TEMP_x4001\n",
                 "\tPgEventTrigger EVENT_SPIKY_EARED_PICHU, VAR_TEMP_x4000, VAR_TEMP_x4001\n")
    replace_once(f, "\tFollowerPokeIsEventTrigger EVENT_CELEBI, VAR_TEMP_x4006, VAR_TEMP_x4007\n",
                 "\tPgEventTrigger EVENT_CELEBI, VAR_TEMP_x4006, VAR_TEMP_x4007\n")
    n = 0
    for f in ("scr_seq_0037_D24R0101.s", "scr_seq_0042_D24R0205.s", "scr_seq_0053_D24R0216.s",
              "scr_seq_0055_D24R0218.s", "scr_seq_0131_D51R0201.s"):
        t = rd(f)
        k = t.count("\tFollowerPokeIsEventTrigger EVENT_ARCEUS_")
        if k == 0:
            raise SystemExit("%s: no Arceus trigger" % f)
        n += k
        wr(f, t.replace("\tFollowerPokeIsEventTrigger EVENT_ARCEUS_", "\tPgEventTrigger EVENT_ARCEUS_"))
        add_include(f)
    report.append("event triggers loosened after the Champion: Spiky-eared Pichu, Celebi, %d Arceus sites" % n)


def edit_pryce():
    f = "scr_seq_0932_T28GYM0101.s"
    replace_once(f, "_0178:\n\tGoToIfSet FLAG_GAME_CLEAR, _0198\n",
                 "_0178:\n"
                 "\tGoToIfUnset FLAG_GAME_CLEAR, _pg_pryce_orig\n"
                 "\tGoToIfSet FLAG_GOT_TM07_FROM_PRYCE, _pg_pryce_orig\n"
                 "\tGoToIfNoItemSpace ITEM_TM07, 1, _018E\n"
                 "\tCallStd std_give_item_verbose\n"
                 "\tSetFlag FLAG_GOT_TM07_FROM_PRYCE\n"
                 "\tNPCMsg msg_0622_T28GYM0101_00004\n"
                 "\tWaitButton\n"
                 "\tCloseMsg\n"
                 "\tReleaseAll\n"
                 "\tEnd\n\n"
                 "_pg_pryce_orig:\n"
                 "\tGoToIfSet FLAG_GAME_CLEAR, _0198\n")


def edit_falkner():
    f = "scr_seq_0859_T22GYM0101.s"
    add_include(f)
    replace_once(f, "_0168:\n\tGoToIfUnset FLAG_GOT_TM51_FROM_FALKNER, _0126\n",
                 "_0168:\n"
                 "\tGoToIfUnset FLAG_GAME_CLEAR, _pg_falkner_orig\n"
                 "\tGoToIfSet PGF_VISIT_A, _pg_falkner_orig\n"
                 "\tGoToIfNoItemSpace ITEM_TM51, 1, _015E\n"
                 "\tCallStd std_give_item_verbose\n"
                 "\tSetFlag PGF_VISIT_A\n"
                 "\tNPCMsg msg_0558_T22GYM0101_00004\n"
                 "\tWaitButton\n"
                 "\tCloseMsg\n"
                 "\tReleaseAll\n"
                 "\tEnd\n\n"
                 "_pg_falkner_orig:\n"
                 "\tGoToIfUnset FLAG_GOT_TM51_FROM_FALKNER, _0126\n")


def edit_elm():
    f = "scr_seq_0843_T20R0101.s"
    add_include(f)
    replace_once(f, "\tScrDef scr_seq_T20R0101_000\n", "\tScrDef _pg_elm_entry\n")
    wr(f, rd(f) + "\n"
                 "\t.space PG_ELM_PAD\n"
                 "_pg_elm_entry:\n"
                 "\tGoToIfUnset FLAG_GAME_CLEAR, scr_seq_T20R0101_000\n"
                 "\tCompare VAR_SCENE_ELMS_LAB, 9\n"
                 "\tGoToIfLt scr_seq_T20R0101_000\n"
                 "\tGoToIfSet PGF_VISIT_A, scr_seq_T20R0101_000\n"
                 "\tPlaySE SEQ_SE_DP_SELECT\n"
                 "\tLockAll\n"
                 "\tFacePlayer\n"
                 "\tBufferPlayersName 0\n"
                 "\tGenderMsgBox msg_0543_T20R0101_00060, msg_0543_T20R0101_00061\n"
                 "\tSetVar VAR_SPECIAL_x8004, ITEM_MASTER_BALL\n"
                 "\tSetVar VAR_SPECIAL_x8005, 1\n"
                 "\tHasSpaceForItem VAR_SPECIAL_x8004, VAR_SPECIAL_x8005, VAR_SPECIAL_RESULT\n"
                 "\tCompare VAR_SPECIAL_RESULT, 0\n"
                 "\tGoToIfNe _pg_elm_give\n"
                 "\tCallStd std_bag_is_full\n"
                 "\tCloseMsg\n"
                 "\tReleaseAll\n"
                 "\tEnd\n\n"
                 "_pg_elm_give:\n"
                 "\tCallStd std_give_item_verbose\n"
                 "\tSetFlag PGF_VISIT_A\n"
                 "\tBufferPlayersName 0\n"
                 "\tGenderMsgBox msg_0543_T20R0101_00062, msg_0543_T20R0101_00063\n"
                 "\tWaitButton\n"
                 "\tCloseMsg\n"
                 "\tReleaseAll\n"
                 "\tEnd\n"
                 "\t.balign 4, 0\n")


DELIVERY = r"""
_pg_dm_vis:
	GoToIfUnset FLAG_GAME_CLEAR, _pg_dm_vis_end
	Call _pg_dm_pending
	Compare VAR_TEMP_x4003, 0
	GoToIfEq _pg_dm_vis_end
	ClearFlag FLAG_HIDE_MYSTERY_GIFT_DELIVERYMAN
_pg_dm_vis_end:
	Return

_pg_dm_pending:
	SetVar VAR_TEMP_x4003, 1
	GoToIfUnset PGF_ENIGMA_STONE, _pg_dm_pending_end
#if PG_CELEBI_GIFT
	GoToIfUnset PGF_CELEBI, _pg_dm_pending_end
#endif
#if PG_JIRACHI_GIFT
	GoToIfUnset PGF_JIRACHI, _pg_dm_pending_end
#endif
	GoToIfUnset PGF_MANAPHY_EGG, _pg_dm_pending_end
#if PG_ARCEUS_GIFT
	GoToIfUnset PGF_ARCEUS, _pg_dm_pending_end
#endif
	SetVar VAR_TEMP_x4003, 0
_pg_dm_pending_end:
	Return

_pg_dm_greet:
	ScrCmd_379 VAR_SPECIAL_RESULT
	BufferPlayersName 0
	Compare VAR_SPECIAL_RESULT, 0
	GoToIfNe _pg_dm_greet_1
	NPCMsg msg_0209_00000
	Return

_pg_dm_greet_1:
	Compare VAR_SPECIAL_RESULT, 1
	GoToIfNe _pg_dm_greet_2
	NPCMsg msg_0209_00001
	Return

_pg_dm_greet_2:
	NPCMsg msg_0209_00002
	Return

_pg_dm_talk:
	GoToIfUnset FLAG_GAME_CLEAR, _pg_dm_none
	GoToIfUnset PGF_ENIGMA_STONE, _pg_dm_enigma
#if PG_CELEBI_GIFT
	GoToIfUnset PGF_CELEBI, _pg_dm_celebi
#endif
#if PG_JIRACHI_GIFT
	GoToIfUnset PGF_JIRACHI, _pg_dm_jirachi
#endif
	GoToIfUnset PGF_MANAPHY_EGG, _pg_dm_manaphy
#if PG_ARCEUS_GIFT
	GoToIfUnset PGF_ARCEUS, _pg_dm_arceus
#endif
_pg_dm_none:
	NPCMsg msg_0209_00003
	WaitButton
	GoTo _0178

_pg_dm_enigma:
	Call _pg_dm_greet
	HasSpaceForItem ITEM_ENIGMA_STONE, 1, VAR_SPECIAL_RESULT
	Compare VAR_SPECIAL_RESULT, 0
	GoToIfEq _pg_dm_bagfull
	GiveItem ITEM_ENIGMA_STONE, 1, VAR_SPECIAL_RESULT
	SetVar VAR_UNK_4043, 0x06F2
	SetFlag PGF_ENIGMA_STONE
	PlayFanfare SEQ_ME_ITEM
	BufferPlayersName 0
	BufferItemName 1, ITEM_ENIGMA_STONE
	NPCMsg msg_0209_00009
	WaitFanfare
	GoTo _pg_dm_done

_pg_dm_bagfull:
	BufferItemName 0, ITEM_ENIGMA_STONE
	NPCMsg msg_0209_00005
	WaitButton
	GoTo _0178

_pg_dm_partyfull:
	NPCMsg msg_0209_00004
	WaitButton
	GoTo _0178

#if PG_CELEBI_GIFT
_pg_dm_celebi:
	Call _pg_dm_greet
	GetPartyCount VAR_SPECIAL_RESULT
	Compare VAR_SPECIAL_RESULT, 6
	GoToIfGe _pg_dm_partyfull
	GiveMon SPECIES_CELEBI, 30, 0, 0, 0, VAR_SPECIAL_RESULT
	SetFlag PGF_CELEBI
	SetVar VAR_TEMP_x4002, SPECIES_CELEBI
	GoTo _pg_dm_mon_msg
#endif

#if PG_JIRACHI_GIFT
_pg_dm_jirachi:
	Call _pg_dm_greet
	GetPartyCount VAR_SPECIAL_RESULT
	Compare VAR_SPECIAL_RESULT, 6
	GoToIfGe _pg_dm_partyfull
	GiveMon SPECIES_JIRACHI, 5, 0, 0, 0, VAR_SPECIAL_RESULT
	SetFlag PGF_JIRACHI
	SetVar VAR_TEMP_x4002, SPECIES_JIRACHI
	GoTo _pg_dm_mon_msg
#endif

#if PG_ARCEUS_GIFT
_pg_dm_arceus:
	Call _pg_dm_greet
	GetPartyCount VAR_SPECIAL_RESULT
	Compare VAR_SPECIAL_RESULT, 6
	GoToIfGe _pg_dm_partyfull
	GiveMon SPECIES_ARCEUS, 80, 0, 0, 0, VAR_SPECIAL_RESULT
	SetFlag PGF_ARCEUS
	SetVar VAR_TEMP_x4002, SPECIES_ARCEUS
	GoTo _pg_dm_mon_msg
#endif

_pg_dm_manaphy:
	Call _pg_dm_greet
	GetPartyCount VAR_SPECIAL_RESULT
	Compare VAR_SPECIAL_RESULT, 6
	GoToIfGe _pg_dm_partyfull
	GiveEgg SPECIES_MANAPHY, 9
	SetFlag PGF_MANAPHY_EGG
	PlayFanfare SEQ_ME_ITEM
	BufferPlayersName 0
	NPCMsg msg_0209_00013
	WaitFanfare
	GoTo _pg_dm_done

_pg_dm_mon_msg:
	PlayFanfare SEQ_ME_ITEM
	BufferPlayersName 0
	BufferSpeciesName 1, VAR_TEMP_x4002, 0, 0
	NPCMsg msg_0209_00007
	WaitFanfare
_pg_dm_done:
	NPCMsg msg_0209_00020
	WaitButton
	GoTo _0178
"""


def edit_deliveryman():
    f = "scr_seq_0144.s"
    add_include(f)
    t = rd(f)
    old_a = "\tGoToIfNe _0056\n\tSetFlag FLAG_HIDE_MYSTERY_GIFT_DELIVERYMAN\n\tGoTo _005A\n"
    old_b = "\tGoToIfNe _00A4\n\tSetFlag FLAG_HIDE_MYSTERY_GIFT_DELIVERYMAN\n\tGoTo _00A8\n"
    for old in (old_a, old_b):
        if t.count(old) != 1:
            raise SystemExit("deliveryman visibility site not found")
        t = t.replace(old, old.replace("\tSetFlag FLAG_HIDE_MYSTERY_GIFT_DELIVERYMAN\n",
                                       "\tSetFlag FLAG_HIDE_MYSTERY_GIFT_DELIVERYMAN\n\tCall _pg_dm_vis\n"))
    old_c = "_016D:\n\tNPCMsg msg_0209_00003\n\tWaitButton\n\tGoTo _0178\n"
    if t.count(old_c) != 1:
        raise SystemExit("deliveryman no-gift site not found")
    t = t.replace(old_c, "_016D:\n\tGoTo _pg_dm_talk\n")
    t = t.rstrip("\n")
    if t.endswith("\t.balign 4, 0"):
        t = t[: -len("\t.balign 4, 0")].rstrip("\n")
    t += "\n" + DELIVERY + "\t.balign 4, 0\n"
    wr(f, t)
    report.append("deliveryman (scr_seq_0144): post-game gifts Enigma Stone, Manaphy Egg; Celebi Lv30 if PG_CELEBI_GIFT, "
                  "Jirachi Lv5 if PG_JIRACHI_GIFT, Arceus Lv80 if PG_ARCEUS_GIFT")


def main():
    reset()
    collect_itemballs()
    collect_gifts()
    collect_legends()
    insert_transitions()
    edit_tower_catch()
    edit_other_tower()
    edit_events()
    edit_pryce()
    edit_falkner()
    edit_elm()
    edit_deliveryman()
    for name in sorted(changed):
        open(sp(name), "w", encoding="utf-8").write(cache[name])
    os.makedirs(BUILD, exist_ok=True)
    scripts = sorted(n for n in changed if n.endswith(".s"))
    open(os.path.join(BUILD, "changed_scripts.txt"), "w").write("\n".join(scripts) + "\n")
    open(os.path.join(BUILD, "apply_report.txt"), "w").write("\n".join(report) + "\n")
    print("\n".join(report))
    print("changed script files: %d" % len(scripts))


if __name__ == "__main__":
    main()
