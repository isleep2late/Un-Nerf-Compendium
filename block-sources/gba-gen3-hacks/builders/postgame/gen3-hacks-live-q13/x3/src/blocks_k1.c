/* UNTESTED DRAFT (2026-12-02, lane K1: lane X3's blocks_x3.c plus SoulGold's CreateFacilityMon wrap, Elite Redux's
 * Pike/Pyramid hooks (addresses only) and block CHOICES' one native).
 * Lane X3's text follows: UNTESTED DRAFT (2026-12-02, lane X3). REMATCH, FACILITY255, FACILITYHACKMONS for Heart & Soul / SoulGold GBA
 * (pokeemerald-expansion 1.15: CreateMon(mon, species, level, personality, struct OriginalTrainerId), TrainerMon
 * frontier sets, CreateNPCTrainerPartyFromTrainer(party, trainer, first, battleTypeFlags)) and Elite Redux (its own
 * engine: 8-argument CreateMon, 76-byte Pokemon, 16-byte FacilityMon with a u16 item index and u16 ability slot).
 * Port of lane H3's blocks_h3.c. Addresses and MON_DATA ids come from x3.py (game.h). No writable globals.
 * The hack's maximum level is read at run time: CreateMon at 255, CalculateMonStats (level from experience), level
 * byte read back, so the blocks stack with any LEVEL255 build in any order. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed int s32;
#include "game.h"

#define FN(ret, name, args) ((ret (*) args)(A_##name | 1))
struct OTID { u32 method, value; };
#ifdef ENG_E115
#define CreateMonX FN(void, CreateMon, (void *, u32, u32, u32, struct OTID))
#else
#define CreateMonX FN(void, CreateMon, (void *, u32, u32, u32, u32, u32, u32, u32))
#endif
#define SetMonData FN(void, SetMonData, (void *, s32, const void *))
#define CalculateMonStats FN(void, CalculateMonStats, (void *))
#define SetMonMoveSlot FN(void, SetMonMoveSlot, (void *, u32, u32))
#define VarGet FN(u32, VarGet, (u32))
#define VarSet FN(u32, VarSet, (u32, u32))
#ifdef A_Random32
#define Random32 FN(u32, Random32, (void))
static u32 rand16(void) { return Random32() >> 16; }
static u32 rand32(void) { return Random32(); }
#else
#define Random FN(u32, Random, (void))
static u32 rand16(void) { return Random() & 0xFFFF; }
static u32 rand32(void) { return ((Random() & 0xFFFF) << 16) | (Random() & 0xFFFF); }
#endif
#define ENEMY ((u8 *)A_gEnemyParty)
#define OT_ID_RANDOM_NO_SHINY 2

struct Rec { u16 species, item, moves[4]; u8 evs[6]; u8 nature, ability, iv, friendship; };

static u32 rnd(u32 n) { return (rand16() * n) >> 16; }

#ifdef LIVE
/* lane K3: on-the-fly sets (LIVE sub-switch of REMATCH and FACILITYHACKMONS) */
#define LG_SLOTS 3
#include "../../src/live_g3.h"
#endif

static void create(void *mon, u32 species, u32 level, u32 pers)
{
#ifdef ENG_E115
    struct OTID o = { OT_ID_RANDOM_NO_SHINY, 0 };
    CreateMonX(mon, species, level, pers, o);
#else
    CreateMonX(mon, species, level, 31, 1, pers, OT_ID_RANDOM_NO_SHINY, 0);
#endif
}

/* the hack's maximum level: a level-255 Pokemon, stats (and level) recalculated from its experience */
static u32 max_level(u32 species)
{
    u32 tmp[(PKSIZE + 3) / 4 + 1];
    create(tmp, species, 255, 0);
    CalculateMonStats(tmp);
    return ((u8 *)tmp)[LVOFF];
}

static void set_ivs(void *mon)
{
    u32 v;
#if defined(MD_IVS)
    v = 0x3FFFFFFF;
    SetMonData(mon, MD_IVS, &v);
#elif defined(MD_HP_IV)
    int i;
    v = 31;
    for (i = 0; i < 6; i++)
        SetMonData(mon, MD_HP_IV + i, &v);
#endif
    (void)v;
}

static void set_evs(void *mon, const u8 *evs)
{
    u32 v;
    int i;
    for (i = 0; i < 6; i++)
    {
        v = evs ? evs[i] : 255;
        SetMonData(mon, MD_HP_EV + i, &v);
    }
}

#if defined(BLOCK_REMATCH) || (defined(BLOCK_FH) && defined(LIVE))
static void build(u8 *mon, const struct Rec *r, u32 level)
{
    u32 v;
    int i;
    create(mon, r->species, level, (rand32() >> 5) * 25u + r->nature);
    v = r->nature;
    SetMonData(mon, MD_HIDDEN_NATURE, &v);
    v = r->item;
    SetMonData(mon, MD_HELD_ITEM, &v);
    for (i = 0; i < 4; i++)
        SetMonMoveSlot(mon, r->moves[i], i);
    set_evs(mon, r->evs);
    set_ivs(mon);
    v = r->ability;
    SetMonData(mon, MD_ABILITY_NUM, &v);
    v = r->friendship;
    SetMonData(mon, MD_FRIENDSHIP, &v);
    CalculateMonStats(mon);
}
#endif

#if defined(BLOCK_REMATCH)
/* ------------------------------------------------------------------ REMATCH */
#ifdef LIVE
extern const u8 rm_theme[];           /* [leader] the hack's type id of the theme, 0xFF = mixed (Champion) */
#else
extern const struct Rec rm_teams[];   /* [leader][RM_TEAMS][6] */
#endif
extern const u16 rm_ids[];            /* [leader][RM_IDS], 0xFFFF = none */
extern const u16 rm_ladder[];         /* rounds 1..6, then "after" */
extern const u8 rm_slot[];            /* [leader][2] = var index 0..2, bit shift */

extern const u16 rm_vars[];           /* counter vars (5 leaders x 3 bits each), then the active-leader var */
static u32 rmvar(u32 k) { return rm_vars[k]; }
static u32 active(void) { return VarGet(RM_VACT); }
static void set_active(u32 a) { VarSet(RM_VACT, a); }
static u32 count(u32 i) { return (VarGet(rmvar(rm_slot[i * 2])) >> rm_slot[i * 2 + 1]) & 7; }

static int match(u32 a, u32 trainer)
{
    const u16 *p = &rm_ids[(a - 1) * RM_IDS];
    int k;
    for (k = 0; k < RM_IDS; k++)
        if (p[k] == trainer)
            return 1;
    return 0;
}

#ifdef LIVE
static void override(void)
{
    u32 a = active(), c, lvl, cap;
    int i, got;
    struct Rec t[6];
    got = live_recs(t, 6, 0, rm_theme[a - 1], 0, 0, 0);
    if (got < 1)
        return;
    c = count(a - 1);
    if (c > 6)
        c = 6;
    lvl = rm_ladder[c];
    cap = max_level(t[0].species);
    if (lvl > cap)
        lvl = cap;                    /* the hack's own maximum: 100 without LEVEL255 */
    for (i = 0; i < got; i++)
        build(ENEMY + PKSIZE * i, &t[i], lvl);
}
#else
static void override(void)
{
    u32 a = active(), c, lvl, cap;
    const struct Rec *t;
    int i;
    c = count(a - 1);
    if (c > 6)
        c = 6;
    t = &rm_teams[((a - 1) * RM_TEAMS + rnd(RM_TEAMS)) * 6];
    lvl = rm_ladder[c];
    cap = max_level(t[0].species);
    if (lvl > cap)
        lvl = cap;                    /* the hack's own maximum: 100 without LEVEL255 */
    for (i = 0; i < 6; i++)
        build(ENEMY + PKSIZE * i, &t[i], lvl);
}
#endif

#ifdef ENG_E115
/* two extra words are passed through: SoulGold's builder takes a fifth (stack) argument */
u32 orig_PartyBuilder(void *party, const void *trainer, u32 first, u32 flags, u32 x5, u32 x6);
u32 rm_PartyBuilder(void *party, const void *trainer, u32 first, u32 flags, u32 x5, u32 x6)
{
    u32 n = orig_PartyBuilder(party, trainer, first, flags, x5, x6), a = active();
    u32 opp = *(volatile u16 *)(A_gTrainerBattleParameter + 2);
    if (a && a <= RM_LEADERS && party == (void *)ENEMY && (first & 0xFF) && match(a, opp))
    {
        override();
        n = 6;
    }
    return n & 0xFF;
}
#else
u32 orig_PartyBuilder(void *party, u32 trainerNum, u32 first);
u32 rm_PartyBuilder(void *party, u32 trainerNum, u32 first)
{
    u32 n = orig_PartyBuilder(party, trainerNum & 0xFFFF, first & 0xFF), a = active();
    if (a && a <= RM_LEADERS && party == (void *)ENEMY && match(a, trainerNum & 0xFFFF))
    {
        override();
        n = 6;
    }
    return n & 0xFF;
}
#endif

void rm_begin(void) { set_active(*(volatile u16 *)A_gSpecialVar_0x8004 + 1); }
void rm_clear(void) { set_active(0); }
void rm_won(void)
{
    u32 a = active();
    if (a && a <= RM_LEADERS)
    {
        u32 i = a - 1, c = count(i);
        if (c < 7)
        {
            u32 var = rmvar(rm_slot[i * 2]), sh = rm_slot[i * 2 + 1];
            VarSet(var, (VarGet(var) & ~(7u << sh)) | ((c + 1) << sh));
        }
    }
    set_active(0);
}
#endif

/* ------------------------------------------------------------------ FACILITY255 */
#ifdef BLOCK_F255
static int solo(void) { return VarGet(VAR_FRONTIER_BATTLE_MODE) < 2; }
#ifdef F255_REPLACE
/* the hack's function begins with a branch: replaced whole, keeping its own rule (LV50 / max(party, LVOPEN_MIN)) */
#define GetHighestLevelInPlayerParty FN(u32, GetHighestLevelInPlayerParty, (void))
u32 f255_GetFrontierEnemyMonLevel(u32 lvlMode)
{
    u32 cap, l;
    if (solo() && (cap = max_level(PROBE_SPECIES)) > 100)
        return cap;
    if ((lvlMode & 0xFF) != 1)
        return LV50;
    l = GetHighestLevelInPlayerParty() & 0xFF;
    return l < LVOPEN_MIN ? LVOPEN_MIN : l;
}
#elif defined(A_GetFrontierEnemyMonLevel)
u32 orig_GetFrontierEnemyMonLevel(u32 lvlMode);
u32 f255_GetFrontierEnemyMonLevel(u32 lvlMode)
{
    u32 cap;
    if (solo() && (cap = max_level(PROBE_SPECIES)) > 100)
        return cap;
    return orig_GetFrontierEnemyMonLevel(lvlMode & 0xFF) & 0xFF;
}
#endif
#ifdef A_CreateFacilityMon
/* SoulGold: CreateFacilityMon(fmon, level, fixedIV, otID, flags, dst) wrapped at its level argument; the enemy party
 * only (the player's Factory rentals keep their level) */
void orig_CreateFacilityMon(const void *fmon, u32 level, u32 iv, u32 otid, u32 flags, void *dst);
void f255_CreateFacilityMon(const void *fmon, u32 level, u32 iv, u32 otid, u32 flags, void *dst)
{
    u32 cap;
    level &= 0xFFFF;
    if ((u8 *)dst >= ENEMY && (u8 *)dst < ENEMY + 6 * PKSIZE && solo() && (cap = max_level(PROBE_SPECIES)) > 100)
        level = cap;
    orig_CreateFacilityMon(fmon, level, iv & 0xFF, otid, flags, dst);
}
#endif
#if defined(MD_EXP) && (defined(A_GenerateBattlePyramidWildMon) || defined(A_TryGenerateBattlePikeWildMon))
#define GetMonData FN(u32, GetMonData, (void *, s32, void *))
static void relevel(u8 *mon, u32 cap)
{
    u32 tmp[(PKSIZE + 3) / 4 + 1], sp, exp;
    sp = GetMonData(mon, MD_SPECIES, 0);
    if (!sp)
        return;
    create(tmp, sp, cap, 0);
    exp = GetMonData(tmp, MD_EXP, 0);
    SetMonData(mon, MD_EXP, &exp);
    CalculateMonStats(mon);
}
#ifdef A_GenerateBattlePyramidWildMon
void orig_GenerateBattlePyramidWildMon(void);
void f255_GenerateBattlePyramidWildMon(void)
{
    u32 cap;
    orig_GenerateBattlePyramidWildMon();
    if (solo() && (cap = max_level(PROBE_SPECIES)) > 100)
        relevel(ENEMY, cap);
}
#endif
#ifdef A_TryGenerateBattlePikeWildMon
u32 orig_TryGenerateBattlePikeWildMon(u32 k);
u32 f255_TryGenerateBattlePikeWildMon(u32 k)
{
    u32 cap, r = orig_TryGenerateBattlePikeWildMon(k & 0xFF);
    if (r && solo() && (cap = max_level(PROBE_SPECIES)) > 100)
        relevel(ENEMY, cap);
    return r;
}
#endif
#endif
#endif

/* ------------------------------------------------------------------ FACILITYHACKMONS */
#ifdef BLOCK_FH
#define FACILITY_MONS (*(volatile u32 *)A_gFacilityTrainerMons)
extern const u8 fh_mons[];
#ifdef FH_MULTI
u32 orig_SetFacilityPtrsGetLevel(void);
u32 fh_SetFacilityPtrsGetLevel(void)
{
    u32 r = orig_SetFacilityPtrsGetLevel();
    if (VarGet(VAR_FRONTIER_BATTLE_MODE) >= 2 && FACILITY_MONS == (u32)fh_mons)
        FACILITY_MONS = A_gBattleFrontierMons;      /* multis and link multis keep the hack's own sets */
    return r & 0xFF;
}
#endif
#ifdef ENG_ER
/* Elite Redux FacilityMon: evSpread bit 7 marks a pool set (the hack's EV loop reads bits 0-5 only) */
void orig_CreateMonWithEVSpreadNatureOTID(void *mon, u32 species, u32 level, u32 nature, u32 fixedIV, u32 evSpread,
                                          u32 otId, u32 abilityNum);
void fh_CreateMonWithEVSpreadNatureOTID(void *mon, u32 species, u32 level, u32 nature, u32 fixedIV, u32 evSpread,
                                        u32 otId, u32 abilityNum)
{
    evSpread &= 0xFF;
    if (!(evSpread & 0x80))
    {
        orig_CreateMonWithEVSpreadNatureOTID(mon, species & 0xFFFF, level & 0xFF, nature & 0xFF, fixedIV & 0xFF,
                                             evSpread, otId, abilityNum & 0xFFFF);
        return;
    }
    orig_CreateMonWithEVSpreadNatureOTID(mon, species & 0xFFFF, level & 0xFF, nature & 0xFF, 31, evSpread & 0x3F,
                                         otId, abilityNum & 0xFFFF);
    set_evs(mon, 0);
    CalculateMonStats(mon);
}
#endif
#endif

#if defined(BLOCK_FH) && defined(LIVE)
/* lane K3 LIVE: at battle start every opponent of a solo Tower/Palace/Arena/Pike/Pyramid battle is replaced by a set
 * generated in the game (one call: facility mode, item clause), at the level the hack gave it. Dome and Factory keep
 * the pool (their sets are shown and saved before the battle). Bits: pokeemerald/expansion battle.h (same values). */
#ifndef GetMonData
#define GetMonData FN(u32, GetMonData, (void *, s32, void *))
#endif
#define BTF (*(volatile u32 *)A_gBattleTypeFlags)
#define BT_TOWER (1u << 8)
#define BT_PALACE (1u << 17)
#define BT_ARENA (1u << 18)
#define BT_PIKE (1u << 20)
#define BT_PYRAMID (1u << 21)
#define BT_SKIP ((1u << 1) | (1u << 6) | (1u << 15) | (1u << 16) | (1u << 19) | (1u << 22) | (1u << 23) | (1u << 24))
#define CB2_InitBattle FN(void, CB2_InitBattle, (void))
static void fh_live(void)
{
    struct Rec t[6];
    u32 lvl[6], n = 0, i, k;
    int got;
    for (i = 0; i < 6; i++)
    {
        lvl[i] = GetMonData(ENEMY + PKSIZE * i, MD_SPECIES, 0) ? (GetMonData(ENEMY + PKSIZE * i, MD_LEVEL, 0) & 0xFF) : 0;
        if (lvl[i])
            n++;
    }
    if (!n)
        return;
    got = live_recs(t, n, 1, 0xFF, 2, 0, 0);
    for (i = 0, k = 0; i < 6 && (int)k < got; i++)
        if (lvl[i])
            build(ENEMY + PKSIZE * i, &t[k++], lvl[i]);
}
void fh_CB2_InitBattle(void)
{
    u32 f = BTF;
    if ((f & (BT_TOWER | BT_PALACE | BT_ARENA | BT_PIKE | BT_PYRAMID)) && !(f & BT_SKIP)
        && VarGet(VAR_FRONTIER_BATTLE_MODE) < 2
        && ((f & (BT_PIKE | BT_PYRAMID)) || FACILITY_MONS == (u32)fh_mons))
        fh_live();
    CB2_InitBattle();
}
#endif

/* ------------------------------------------------------------------ PIECES: battled legendaries come back */
#ifdef BLOCK_PIECES
#define FlagGet FN(u32, FlagGet, (u32))
#define FlagClear FN(u32, FlagClear, (u32))
extern const u16 pc_flags[];          /* 0xFFFF-terminated hide/defeated flags of the hack's legendary objects */
void orig_PcHook(u32 a, u32 b, u32 c, u32 d);
void pc_PcHook(u32 a, u32 b, u32 c, u32 d)
{
    const u16 *p;
    if (FlagGet(PC_CHAMP_FLAG))       /* the Champion's trainer flag: set by the first Champion win */
        for (p = pc_flags; *p != 0xFFFF; p++)
            FlagClear(*p);
    orig_PcHook(a, b, c, d);          /* cleared before the hook's own work (object spawning reads them) */
}
#endif

/* ------------------------------------------------------------------ CHOICES (lane K1): scripts only, plus one native */
#ifdef BLOCK_CHOICES
#ifdef A_GetStarterPokemon
/* callnative: VAR_0x8004 = the hack's own GetStarterPokemon(VAR_0x8005) (Elite Redux: region/type set in VAR_0x800A) */
#define GetStarterPokemon FN(u32, GetStarterPokemon, (u32))
void ch_er_starter(void) { VarSet(0x8004, GetStarterPokemon(VarGet(0x8005) & 0xFFFF) & 0xFFFF); }
#endif
#endif
