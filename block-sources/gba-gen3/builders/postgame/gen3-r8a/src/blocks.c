/* UNTESTED DRAFT (2026-12-02). Gen 3 Un-Nerf blocks REMATCH, FACILITY255, FACILITYHACKMONS.
 * Compiled once per game and block by q7.py (-DBLOCK_x -DFAM_x, addresses in game.h).
 * Every block lives in its own free-space region and hooks its own functions, so the blocks
 * apply in any mix and any order. Blocks see each other only at run time:
 *   LEVEL255 present  <=> the extended experience table word for level 101 is not 0xFFFFFFFF.
 * No writable globals: all state is in saved vars (REMATCH) or in the game's own RAM. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed int s32;
#include "game.h"

#define FN(ret, name, args) ((ret (*) args)(A_##name | 1))
#define CreateMonWithNature FN(void, CreateMonWithNature, (void *, u16, u8, u8, u8))
#define SetMonData FN(void, SetMonData, (void *, s32, const void *))
#define GetMonData FN(u32, GetMonData, (void *, s32, void *))
#define CalculateMonStats FN(void, CalculateMonStats, (void *))
#define SetMonMoveSlot FN(void, SetMonMoveSlot, (void *, u16, u8))
#define ZeroEnemyPartyMons FN(void, ZeroEnemyPartyMons, (void))
#define Random FN(u16, Random, (void))
#define VarGet FN(u16, VarGet, (u16))
#define VarSet FN(u8, VarSet, (u16, u16))

#define MON_DATA_SPECIES 11
#define MON_DATA_HELD_ITEM 12
#define MON_DATA_EXP 25
#define MON_DATA_HP_EV 26
#define MON_DATA_FRIENDSHIP 32
#define MON_DATA_ABILITY_NUM 46
#define MON_DATA_LEVEL 56

#define ENEMY ((u8 *)A_gEnemyParty)
#define MON(i) (ENEMY + 100 * (i))

struct Rec { u16 species, item, moves[4]; u8 evs[6]; u8 nature, ability, iv, friendship; };

static int l255(void)
{
    return *(volatile const u32 *)(L255_TABLE + 101 * 4) != 0xFFFFFFFF;
}

/* n random in [0, n) without division */
static u32 rnd(u32 n)
{
    return ((u32)Random() * n) >> 16;
}

static void build(u8 *mon, const struct Rec *r, u32 level)
{
    u32 v;
    int i;
    CreateMonWithNature(mon, r->species, level, r->iv, r->nature);
    v = r->item;
    SetMonData(mon, MON_DATA_HELD_ITEM, &v);
    for (i = 0; i < 4; i++)
        SetMonMoveSlot(mon, r->moves[i], i);
    for (i = 0; i < 6; i++)
    {
        v = r->evs[i];
        SetMonData(mon, MON_DATA_HP_EV + i, &v);
    }
    v = r->ability;
    SetMonData(mon, MON_DATA_ABILITY_NUM, &v);
    v = r->friendship;
    SetMonData(mon, MON_DATA_FRIENDSHIP, &v);
    CalculateMonStats(mon);
}

/* ------------------------------------------------------------------ REMATCH */
#ifdef BLOCK_REMATCH
extern const struct Rec rm_teams[];   /* [leader][RM_TEAMS][6] */
extern const u16 rm_ids[];            /* [leader][4], 0xFFFF = none */
extern const u16 rm_ladder[];         /* rounds 1..6, then "after" */
extern const u8 rm_slot[];            /* [leader][2] = var index 0..2, bit shift */
u32 orig_CreateNPCTrainerParty(void *party, u32 trainerNum, u32 first);
void orig_BattleAI_SetupAIData(u32 d);

static u32 active(void) { return VarGet(RM_VAR0 + 2) >> 12; }

static void set_active(u32 a)
{
    u16 v = VarGet(RM_VAR0 + 2);
    VarSet(RM_VAR0 + 2, (u16)((v & 0x0FFF) | (a << 12)));
}

static u32 count(u32 i)
{
    return (VarGet(RM_VAR0 + rm_slot[i * 2]) >> rm_slot[i * 2 + 1]) & 7;
}

static int match(u32 a, u32 trainer)
{
    const u16 *p = &rm_ids[(a - 1) * 4];
    int k;
    for (k = 0; k < 4; k++)
        if (p[k] == trainer)
            return 1;
    return 0;
}

/* agbcc callers do not extend narrow arguments (the callee does), so arguments are taken as u32 and masked */
u32 rm_CreateNPCTrainerParty(void *party, u32 trainerNum, u32 first)
{
    u32 n = orig_CreateNPCTrainerParty(party, (u16)trainerNum, (u8)first);
    u32 a = active();
    if (a && a <= RM_LEADERS && party == (void *)ENEMY && match(a, trainerNum & 0xFFFF))
    {
        u32 c = count(a - 1);
        u32 lvl;
        const struct Rec *t;
        int i;
        if (c > 6)
            c = 6;
        lvl = rm_ladder[c];
        if (lvl > 100 && !l255())
            lvl = 100;
        t = &rm_teams[((a - 1) * RM_TEAMS + rnd(RM_TEAMS)) * 6];
        ZeroEnemyPartyMons();
        for (i = 0; i < 6; i++)
            build(MON(i), &t[i], lvl);
        n = 6;
    }
    return n & 0xFF;
}

void rm_BattleAI_SetupAIData(u32 d)
{
    u32 a;
    orig_BattleAI_SetupAIData(d);
    a = active();
    if (a && a <= RM_LEADERS && match(a, *(volatile u16 *)A_gTrainerBattleOpponent))
        AI_FLAGS_PTR |= RM_AI_FLAGS;
}

/* callnative targets (script side) */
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

/* ------------------------------------------------------------------ shared: relevel to 255 */
#if defined(BLOCK_F255)
static void relevel255(u8 *mon)
{
    u32 sp = GetMonData(mon, MON_DATA_SPECIES, 0);
    u32 g, exp;
    if (!sp)
        return;
    g = ((const u8 *)A_gBaseStats)[sp * 28 + 0x13];
    exp = ((const u32 *)L255_TABLE)[g * 256 + 255];
    SetMonData(mon, MON_DATA_EXP, &exp);
    CalculateMonStats(mon);
}
#endif

/* ------------------------------------------------------------------ FACILITY255 */
#ifdef BLOCK_F255
#ifdef FAM_RS
/* Battle Tower (solo only in R/S): StartSpecialBattle case 0 builds the party; relevel after it. */
void orig_StartSpecialBattle(void);
void f255_StartSpecialBattle(void)
{
    u16 which = *(volatile u16 *)A_gSpecialVar_0x8004;
    int i;
    orig_StartSpecialBattle();
    if (which == 0 && l255())
        for (i = 0; i < 3; i++)
            relevel255(MON(i));
}
#endif
#ifdef FAM_FRLG
/* Trainer Tower: every mode is solo; the enemy level is the player's highest level. */
s32 orig_GetPartyMaxLevel(void);
s32 f255_GetPartyMaxLevel(void)
{
    if (l255())
        return 255;
    return orig_GetPartyMaxLevel();
}
#endif
#ifdef FAM_EM
/* Battle Frontier: GetFrontierEnemyMonLevel is the one level rule of all seven facilities
 * (trainers, Frontier Brains, Factory rentals of both sides, record-mixing trainers).
 * Solo = VAR_FRONTIER_BATTLE_MODE singles/doubles; multis and link multis keep the retail rule. */
#define GetHighestLevelInPlayerParty FN(s32, GetHighestLevelInPlayerParty, (void))
static int solo(void) { return VarGet(VAR_FRONTIER_BATTLE_MODE) < 2; }
u32 f255_GetFrontierEnemyMonLevel(u32 lvlMode)
{
    s32 l;
    if (l255() && solo())
        return 255;
    if ((lvlMode & 0xFF) != 1)
        return 50;
    l = GetHighestLevelInPlayerParty();
    if (l < 60)
        l = 60;
    return l & 0xFF;
}
void orig_GenerateBattlePyramidWildMon(void);
void f255_GenerateBattlePyramidWildMon(void)
{
    orig_GenerateBattlePyramidWildMon();
    if (l255() && solo())
        relevel255(MON(0));
}
u32 orig_TryGenerateBattlePikeWildMon(u32 k);
u32 f255_TryGenerateBattlePikeWildMon(u32 k)
{
    u32 r = orig_TryGenerateBattlePikeWildMon(k);
    if (r && l255() && solo())
        relevel255(MON(0));
    return r;
}
#endif
#endif

/* ------------------------------------------------------------------ FACILITYHACKMONS */
#ifdef BLOCK_FH
extern const struct Rec fh_pool[];
#ifdef FAM_RS
/* Battle Tower: after the retail builder ran (at its level), the three opponents are
 * replaced by random pool sets (species and items unique, as the retail builder keeps them). */
void orig_FillBattleTowerTrainerParty(void);
void fh_FillBattleTowerTrainerParty(void)
{
    u32 lvl, pick[3];
    int n = 0, tries = 0, i;
    orig_FillBattleTowerTrainerParty();
    lvl = GetMonData(MON(0), MON_DATA_LEVEL, 0);
    if (!lvl)
        return;
    while (n < 3 && tries < 200)
    {
        u32 p = rnd(FH_POOL);
        tries++;
        for (i = 0; i < n; i++)
            if (fh_pool[pick[i]].species == fh_pool[p].species
             || (fh_pool[p].item && fh_pool[pick[i]].item == fh_pool[p].item))
                break;
        if (i == n)
            pick[n++] = p;
    }
    while (n < 3)
    {
        pick[n] = pick[n - 1] + 1;
        if (pick[n] >= FH_POOL)
            pick[n] = 0;
        n++;
    }
    ZeroEnemyPartyMons();
    for (i = 0; i < 3; i++)
        build(MON(i), &fh_pool[pick[i]], lvl);
}
#endif
#ifdef FAM_FRLG
/* Trainer Tower: per-trainer teams. Single (and mixed) floors use one team's first two members,
 * double floors one member from each of two teams, knockout floors one member. */
extern const u16 fh_teams[];  /* [FH_TEAMS][3] pool indexes */
void orig_BuildEnemyParty(void);
void fh_BuildEnemyParty(void)
{
    const u8 *st;
    u32 ct, lvl, a, b;
    orig_BuildEnemyParty();
    lvl = GetMonData(MON(0), MON_DATA_LEVEL, 0);
    if (!lvl)
        return;
    st = *(const u8 *const *)A_sTrainerTowerState;
    ct = st[4 + 8 + st[0] * 0x3E0 + 2];
    a = rnd(FH_TEAMS);
    b = rnd(FH_TEAMS - 1);
    if (b >= a)
        b++;
    if (ct == 1)
    {
        build(MON(0), &fh_pool[fh_teams[a * 3]], lvl);
        if (GetMonData(MON(1), MON_DATA_SPECIES, 0))
            build(MON(1), &fh_pool[fh_teams[b * 3]], lvl);
    }
    else if (ct == 2)
    {
        build(MON(0), &fh_pool[fh_teams[a * 3]], lvl);
    }
    else
    {
        build(MON(0), &fh_pool[fh_teams[a * 3]], lvl);
        if (GetMonData(MON(1), MON_DATA_SPECIES, 0))
            build(MON(1), &fh_pool[fh_teams[a * 3 + 1]], lvl);
    }
}
#endif
#endif

#ifdef FAM_EM
#ifdef BLOCK_FH
/* Emerald FACILITYHACKMONS (lane E2): the pool has its own set table (fh_mons); every literal reference to
 * gBattleFrontierMons points at it. Tower multis and link multis get the retail table back here.
 * Pool sets carry POOL_MARK in evSpread (bit 7) and their ability slot in bit 6. */
struct FMon { u16 species, moves[4]; u8 item, evSpread, nature, pad[3]; };
extern const struct FMon fh_mons[];
#define MON_DATA_HP_IV 39
#define CreateMonEVSpread FN(void, CreateMonWithEVSpreadNatureOTID, (void *, u16, u8, u8, u8, u8, u32))
static int solo(void) { return VarGet(VAR_FRONTIER_BATTLE_MODE) < 2; }
#define FACILITY_MONS (*(volatile u32 *)A_gFacilityTrainerMons)

u32 orig_SetFacilityPtrsGetLevel(void);
u32 fh_SetFacilityPtrsGetLevel(void)
{
    u32 r = orig_SetFacilityPtrsGetLevel();
    if (!solo() && FACILITY_MONS == (u32)fh_mons)
        FACILITY_MONS = A_gBattleFrontierMons;
    return r;
}

static void pool_fix(u8 *mon, u32 evSpread)
{
    u32 v;
    int i;
    for (i = 0; i < 6; i++)
    {
        v = 31;
        SetMonData(mon, MON_DATA_HP_IV + i, &v);
        if (evSpread & (1 << i))
        {
            v = 255;
            SetMonData(mon, MON_DATA_HP_EV + i, &v);
        }
    }
    v = (evSpread & POOL_SLOT) ? 1 : 0;
    SetMonData(mon, MON_DATA_ABILITY_NUM, &v);
    CalculateMonStats(mon);
}

void orig_CreateMonWithEVSpreadNatureOTID(void *mon, u16 species, u8 level, u8 nature, u8 fixedIV, u8 evSpread, u32 otId);
void fh_CreateMonWithEVSpreadNatureOTID(void *mon, u16 species, u8 level, u8 nature, u8 fixedIV, u8 evSpread, u32 otId)
{
    if (!(evSpread & POOL_MARK))
    {
        orig_CreateMonWithEVSpreadNatureOTID(mon, species, level, nature, fixedIV, evSpread, otId);
        return;
    }
    orig_CreateMonWithEVSpreadNatureOTID(mon, species, level, nature, 31, evSpread & 0x3F, otId);
    pool_fix(mon, evSpread);
}

/* Battle Dome tourney preview (lane R8a): the stat estimate of a pool set uses what the set really gets
 * (IVs 31, EVs 255 in every flagged stat, nature); retail sets keep the retail estimate. */
#define ModifyStatByNature FN(u16, ModifyStatByNature, (u8, u16, u8))
#define Div FN(s32, __divsi3, (s32, s32))
#define SPECIES_SHEDINJA 303
void orig_CalcDomeMonStats(u16 species, int level, int ivs, u8 evBits, u8 nature, int *stats);
void fh_CalcDomeMonStats(u16 species, int level, int ivs, u8 evBits, u8 nature, int *stats)
{
    const u8 *base;
    int i, s;
    if (!(evBits & POOL_MARK))
    {
        orig_CalcDomeMonStats(species, level, ivs, evBits, nature, stats);
        return;
    }
    base = (const u8 *)A_gSpeciesInfo + SPECIES_INFO_SIZE * species;
    for (i = 0; i < 6; i++)
    {
        s = Div((2 * base[i] + 31 + ((evBits & (1 << i)) ? 63 : 0)) * level, 100);
        if (i == 0)
            stats[0] = species == SPECIES_SHEDINJA ? 1 : s + level + 10;
        else
            stats[i] = ModifyStatByNature(nature, s + 5, i);
    }
}

/* Battle Factory: the parties are rebuilt from the saved rentals with CreateMon and a 510/count split;
 * rentals of pool sets get IVs 31, EVs 255 per flagged stat and their ability slot here. */
void orig_SetPlayerAndOpponentParties(void);
void fh_SetPlayerAndOpponentParties(void)
{
    const u8 *rent;
    const struct FMon *tab;
    int i;
    orig_SetPlayerAndOpponentParties();
    tab = (const struct FMon *)FACILITY_MONS;
    if (tab != fh_mons)
        return;
    rent = *(u8 *const *)A_gSaveBlock2Ptr + RENTAL_OFS;
    for (i = 0; i < 6; i++)
    {
        u16 id = *(const u16 *)(rent + RENTAL_SIZE * i);
        u8 *mon = i < 3 ? (u8 *)A_gPlayerParty + 100 * i : ENEMY + 100 * (i - 3);
        if (!(tab[id].evSpread & POOL_MARK))
            continue;
        if (GetMonData(mon, MON_DATA_SPECIES, 0) != tab[id].species)
            continue;
        pool_fix(mon, tab[id].evSpread);
    }
}
#endif
#endif
