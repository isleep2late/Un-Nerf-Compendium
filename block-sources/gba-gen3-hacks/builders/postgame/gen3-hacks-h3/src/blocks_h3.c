/* UNTESTED DRAFT (2026-12-02, lane H3). REMATCH, FACILITY255, FACILITYHACKMONS for Emerald-based hacks.
 * Port of gen3-e2/src/blocks.c (lanes D3/E2) to hacks: addresses come from the hack (refsym or signature), MON_DATA
 * ids from the hack's own code, and nothing depends on the LEVEL255 block's table: the hack's maximum level is read
 * at run time by building a level-255 Pokemon with the game's own CreateMon and reading its level back (100 without
 * LEVEL255, 150 on TRE Johto, 255 with LEVEL255), so the blocks stack with any LEVEL255/EVTOTAL build in any order.
 * Compiled once per hack and block by h3.py (-DBLOCK_x -DENG_x, addresses in game.h). No writable globals. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed int s32;
#include "game.h"

#define FN(ret, name, args) ((ret (*) args)(A_##name | 1))
#define CreateMon FN(void, CreateMon, (void *, u16, u8, u8, u8, u32, u8, u32))
#define SetMonData FN(void, SetMonData, (void *, s32, const void *))
#define GetMonData FN(u32, GetMonData, (void *, s32, void *))
#define CalculateMonStats FN(void, CalculateMonStats, (void *))
#define SetMonMoveSlot FN(void, SetMonMoveSlot, (void *, u16, u8))
#define ZeroEnemyPartyMons FN(void, ZeroEnemyPartyMons, (void))
#define VarGet FN(u16, VarGet, (u16))
#define VarSet FN(u8, VarSet, (u16, u16))
#ifdef RANDOM32
#define Random32 FN(u32, Random32, (void))
static u32 rand32(void) { return Random32(); }
static u32 rand16(void) { return Random32() >> 16; }
#else
#define Random FN(u16, Random, (void))
static u32 rand32(void) { return ((u32)Random() << 16) | Random(); }
static u32 rand16(void) { return Random(); }
#endif

#define ENEMY ((u8 *)A_gEnemyParty)
#define MON(i) (ENEMY + 100 * (i))
#define OT_ID_RANDOM_NO_SHINY 2

struct Rec { u16 species, item, moves[4]; u8 evs[6]; u8 nature, ability, iv, friendship; };

static u32 rnd(u32 n) { return (rand16() * n) >> 16; }

/* the hack's maximum level for a species: CreateMon at 255 (the game's own experience lookup and level loop) */
static u32 max_level(u16 species)
{
    u32 tmp[25];
    CreateMon(tmp, species, 255, 0, 0, 0, OT_ID_RANDOM_NO_SHINY, 0);
    return GetMonData(tmp, MD_LEVEL, 0) & 0xFF;
}

#if defined(BLOCK_REMATCH)
static void build(u8 *mon, const struct Rec *r, u32 level)
{
    u32 v, p;
    int i;
    p = (rand32() >> 5) * 25u + r->nature;        /* personality k * 25 + nature: the set's nature, no division */
    CreateMon(mon, r->species, level, r->iv, 1, p, OT_ID_RANDOM_NO_SHINY, 0);
#ifdef MD_HIDDEN_NATURE
    v = r->nature;
    SetMonData(mon, MD_HIDDEN_NATURE, &v);
#endif
    v = r->item;
    SetMonData(mon, MD_HELD_ITEM, &v);
    for (i = 0; i < 4; i++)
        SetMonMoveSlot(mon, r->moves[i], i);
    for (i = 0; i < 6; i++)
    {
        v = r->evs[i];
        SetMonData(mon, MD_HP_EV + i, &v);
    }
    v = r->ability;
    SetMonData(mon, MD_ABILITY_NUM, &v);
    v = r->friendship;
    SetMonData(mon, MD_FRIENDSHIP, &v);
    CalculateMonStats(mon);
}
#endif

/* ------------------------------------------------------------------ REMATCH */
#ifdef BLOCK_REMATCH
extern const struct Rec rm_teams[];   /* [leader][RM_TEAMS][6] */
extern const u16 rm_ids[];            /* [leader][RM_IDS], 0xFFFF = none */
extern const u16 rm_ladder[];         /* rounds 1..6, then "after" */
extern const u8 rm_slot[];            /* [leader][2] = var index 0..2, bit shift */
u32 orig_CreateNPCTrainerParty(void *party, u32 trainerNum, u32 first);

static u32 active(void) { return VarGet(RM_VAR0 + 2) >> 12; }

static void set_active(u32 a)
{
    u16 v = VarGet(RM_VAR0 + 2);
    VarSet(RM_VAR0 + 2, (u16)((v & 0x0FFF) | (a << 12)));
}

static u32 count(u32 i) { return (VarGet(RM_VAR0 + rm_slot[i * 2]) >> rm_slot[i * 2 + 1]) & 7; }

static int match(u32 a, u32 trainer)
{
    const u16 *p = &rm_ids[(a - 1) * RM_IDS];
    int k;
    for (k = 0; k < RM_IDS; k++)
        if (p[k] == trainer)
            return 1;
    return 0;
}

u32 rm_CreateNPCTrainerParty(void *party, u32 trainerNum, u32 first)
{
    u32 n = orig_CreateNPCTrainerParty(party, trainerNum & 0xFFFF, first & 0xFF);
    u32 a = active();
    if (a && a <= RM_LEADERS && party == (void *)ENEMY && match(a, trainerNum & 0xFFFF))
    {
        u32 c = count(a - 1), lvl, cap;
        const struct Rec *t;
        int i;
        if (c > 6)
            c = 6;
        t = &rm_teams[((a - 1) * RM_TEAMS + rnd(RM_TEAMS)) * 6];
        lvl = rm_ladder[c];
        cap = max_level(t[0].species);
        if (lvl > 100)
            lvl = cap > 100 ? (lvl < cap ? lvl : cap) : 100;   /* clamped to the hack's own maximum */
        ZeroEnemyPartyMons();
        for (i = 0; i < 6; i++)
            build(MON(i), &t[i], lvl);
        n = 6;
    }
    return n & 0xFF;
}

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
            u16 var = RM_VAR0 + rm_slot[i * 2];
            u32 sh = rm_slot[i * 2 + 1];
            u16 v = VarGet(var);
            VarSet(var, (u16)((v & ~(7u << sh)) | ((c + 1) << sh)));
        }
    }
    set_active(0);
}
#endif

/* ------------------------------------------------------------------ FACILITY255 */
#ifdef BLOCK_F255
static int solo(void) { return VarGet(VAR_FRONTIER_BATTLE_MODE) < 2; }

/* relevel to the hack's maximum: experience of a fresh level-max Pokemon of the same species */
static void relevel(u8 *mon, u32 cap)
{
    u32 tmp[25], sp, exp;
    sp = GetMonData(mon, MD_SPECIES, 0);
    if (!sp)
        return;
    CreateMon(tmp, sp, cap, 0, 0, 0, OT_ID_RANDOM_NO_SHINY, 0);
    exp = GetMonData(tmp, MD_EXP, 0);
    SetMonData(mon, MD_EXP, &exp);
    CalculateMonStats(mon);
}

u32 orig_GetFrontierEnemyMonLevel(u32 lvlMode);
u32 f255_GetFrontierEnemyMonLevel(u32 lvlMode)
{
    u32 cap;
    if (solo())
    {
        cap = max_level(PROBE_SPECIES);
        if (cap > 100)
            return cap;
    }
    return orig_GetFrontierEnemyMonLevel(lvlMode & 0xFF) & 0xFF;
}
#ifdef A_GenerateBattlePyramidWildMon
void orig_GenerateBattlePyramidWildMon(void);
void f255_GenerateBattlePyramidWildMon(void)
{
    u32 cap;
    orig_GenerateBattlePyramidWildMon();
    if (solo() && (cap = max_level(PROBE_SPECIES)) > 100)
        relevel(MON(0), cap);
}
#endif
#ifdef A_TryGenerateBattlePikeWildMon
u32 orig_TryGenerateBattlePikeWildMon(u32 k);
u32 f255_TryGenerateBattlePikeWildMon(u32 k)
{
    u32 cap, r = orig_TryGenerateBattlePikeWildMon(k & 0xFF);
    if (r && solo() && (cap = max_level(PROBE_SPECIES)) > 100)
        relevel(MON(0), cap);
    return r;
}
#endif
#endif

/* ------------------------------------------------------------------ FACILITYHACKMONS */
#ifdef BLOCK_FH
#define FACILITY_MONS (*(volatile u32 *)A_gFacilityTrainerMons)
static int fh_solo(void) { return VarGet(VAR_FRONTIER_BATTLE_MODE) < 2; }
extern const u8 fh_mons[];
u32 orig_SetFacilityPtrsGetLevel(void);
u32 fh_SetFacilityPtrsGetLevel(void)
{
    u32 r = orig_SetFacilityPtrsGetLevel();
    if (!fh_solo() && FACILITY_MONS == (u32)fh_mons)
        FACILITY_MONS = A_gBattleFrontierMons;      /* multis and link multis keep the retail sets */
    return r & 0xFF;
}
#ifdef ENG_LEGACY
/* legacy FacilityMon (16 bytes): pool sets carry POOL_MARK in evSpread bit 7, their ability slot in bit 6 */
struct FMon { u16 species, moves[4]; u8 item, evSpread, nature, pad[3]; };
static void pool_fix(u8 *mon, u32 evSpread)
{
    u32 v;
    int i;
    for (i = 0; i < 6; i++)
    {
        v = 31;
        SetMonData(mon, MD_HP_IV + i, &v);
        if (evSpread & (1 << i))
        {
            v = 255;
            SetMonData(mon, MD_HP_EV + i, &v);
        }
    }
    v = (evSpread & POOL_SLOT) ? 1 : 0;
    SetMonData(mon, MD_ABILITY_NUM, &v);
    CalculateMonStats(mon);
}
void orig_CreateMonWithEVSpreadNatureOTID(void *mon, u32 species, u32 level, u32 nature, u32 fixedIV, u32 evSpread, u32 otId);
void fh_CreateMonWithEVSpreadNatureOTID(void *mon, u32 species, u32 level, u32 nature, u32 fixedIV, u32 evSpread, u32 otId)
{
    evSpread &= 0xFF;
    if (!(evSpread & POOL_MARK))
    {
        orig_CreateMonWithEVSpreadNatureOTID(mon, species & 0xFFFF, level & 0xFF, nature & 0xFF, fixedIV & 0xFF, evSpread, otId);
        return;
    }
    orig_CreateMonWithEVSpreadNatureOTID(mon, species & 0xFFFF, level & 0xFF, nature & 0xFF, 31, evSpread & 0x3F, otId);
    pool_fix(mon, evSpread);
}
#ifdef RENTAL_OFS
void orig_SetPlayerAndOpponentParties(void);
void fh_SetPlayerAndOpponentParties(void)
{
    const u8 *rent;
    const struct FMon *tab;
    int i;
    orig_SetPlayerAndOpponentParties();
    tab = (const struct FMon *)FACILITY_MONS;
    if ((const u8 *)tab != fh_mons)
        return;
    rent = *(u8 *const *)A_gSaveBlock2Ptr + RENTAL_OFS;
    for (i = 0; i < 6; i++)
    {
        u16 id = *(const u16 *)(rent + RENTAL_SIZE * i);
        u8 *mon = i < 3 ? (u8 *)A_gPlayerParty + 100 * i : ENEMY + 100 * (i - 3);
        if (!(tab[id].evSpread & POOL_MARK))
            continue;
        if (GetMonData(mon, MD_SPECIES, 0) != tab[id].species)
            continue;
        pool_fix(mon, tab[id].evSpread);
    }
}
#endif
#endif
#endif
