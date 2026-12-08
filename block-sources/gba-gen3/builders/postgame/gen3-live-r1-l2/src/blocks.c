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

#ifdef LIVE
/* ------------------------------------------------------------------ LIVE (lane W2-gen3): on-the-fly generator
 * The livegen Thumb blob (rematch/livegen/build/gba-thumb/livegen.bin, byte for byte) and the game's table
 * (rematch/livegen/tables/<game>.lgt) sit in the block region; the blob is called at base|1 (AAPCS).
 * RAM: the 36-byte request and one 40-byte member live on the stack. The generator's 40*n output goes into
 * the END of gEnemyParty (bytes 600-40n..599), which no slot built before it reaches (100*(first+n) <= 600)
 * and which the code clears afterwards; this keeps the stack use under ~0.6 KB (Emerald's user stack is ~1.4 KB). */
extern const u8 lg_code[];
extern const u8 lg_table[];
typedef int (*lg_fn)(const void *, const void *, void *, void *, void *);
#define ZeroMonData FN(void, ZeroMonData, (void *))

static void put16(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); }
static u32 get16(const u8 *p) { return p[0] | (p[1] << 8); }

/* Builds slots first..first+got-1 from one generator call; exclusions = species (and with the item clause,
 * items) of the filled slots in [0, first). Returns the member count, or <= 0 (slots first.. cleared). */
static int live_party(u32 first, u32 n, u32 mode, u32 theme, u32 flags, u32 level)
{
    u8 req[36];
    u8 m[40];
    struct Rec r;
    u8 *buf = ENEMY + 600 - 40 * n;
    u32 k, ne = 0, ni = 0, seed, x;
    int got, i;
    for (k = 0; k < 36; k++)
        req[k] = 0;
    req[0] = (u8)mode;
    req[1] = (u8)theme;
    req[2] = 0xFF;
    req[3] = (u8)n;
    req[4] = (u8)flags;
    for (k = 0; k < first && k < 6; k++)
    {
        x = GetMonData(MON(k), MON_DATA_SPECIES, 0);
        if (!x)
            continue;
        put16(req + 12 + 2 * ne++, x);
        x = GetMonData(MON(k), MON_DATA_HELD_ITEM, 0);
        if (x && (flags & 2))
            put16(req + 24 + 2 * ni++, x);
    }
    req[6] = (u8)ne;
    req[7] = (u8)ni;
    seed = Random();
    seed = (seed << 16) | Random();
    req[8] = (u8)seed; req[9] = (u8)(seed >> 8); req[10] = (u8)(seed >> 16); req[11] = (u8)(seed >> 24);
    got = ((lg_fn)((u32)lg_code | 1))(lg_table, req, buf, 0, 0);
    if (got < 1)
    {
        for (k = first; k < 6; k++)
            if ((u32)(MON(k) + 100) > (u32)buf)
                ZeroMonData(MON(k));
        return got;
    }
    for (i = 0; i < got; i++)
    {
        for (k = 0; k < 40; k++)
            m[k] = buf[40 * i + k];
        r.species = get16(m + 0);
        r.item = get16(m + 14);
        for (k = 0; k < 4; k++)
            r.moves[k] = get16(m + 6 + 2 * k);
        for (k = 0; k < 6; k++)
            r.evs[k] = m[26];
        r.nature = m[21] < 25 ? m[21] : 0;
        r.ability = m[20] == 1 ? 1 : 0;
        r.iv = m[25];
        r.friendship = 255;
        for (k = 0; k < 4; k++)
            if (r.moves[k] == 218)        /* Frustration */
                r.friendship = 0;
        build(MON(first + i), &r, level);
    }
    /* clear what is left of the output buffer (slots past the built ones that it reached) */
    for (k = first + got; k < 6; k++)
        if ((u32)(MON(k) + 100) > (u32)buf)
            ZeroMonData(MON(k));
    return got;
}
#endif

/* ------------------------------------------------------------------ REMATCH */
#ifdef BLOCK_REMATCH
#ifdef LIVE
extern const u8 rm_theme[];           /* [leader] game type id of the theme, 0xFF = mixed (Champion) */
#else
extern const struct Rec rm_teams[];   /* [leader][RM_TEAMS][6] */
#endif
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
#ifndef LIVE
        const struct Rec *t;
#endif
        int i;
        if (c > 6)
            c = 6;
        lvl = rm_ladder[c];
        if (lvl > 100 && !l255())
            lvl = 100;
#ifdef LIVE
        i = live_party(0, 6, 0, rm_theme[a - 1], 0, lvl);
        if (i >= 1)
            n = i;
        else
            n = orig_CreateNPCTrainerParty(party, (u16)trainerNum, (u8)first);
#else
        t = &rm_teams[((a - 1) * RM_TEAMS + (c > 5 ? 5 : c)) * 6];
        ZeroEnemyPartyMons();
        for (i = 0; i < 6; i++)
            build(MON(i), &t[i], lvl);
        n = 6;
#endif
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
#ifndef LIVE
extern const struct Rec fh_pool[];
#endif
#ifdef FAM_RS
/* Battle Tower: after the retail builder ran (at its level), the three opponents are
 * replaced by random pool sets (species and items unique, as the retail builder keeps them). */
void orig_FillBattleTowerTrainerParty(void);
#ifdef LIVE
/* LIVE: the three opponents are generated sets (facility single-set mode, size 3, item clause),
 * at the level the retail builder chose. */
void fh_FillBattleTowerTrainerParty(void)
{
    u32 lvl;
    orig_FillBattleTowerTrainerParty();
    lvl = GetMonData(MON(0), MON_DATA_LEVEL, 0);
    if (!lvl)
        return;
    live_party(0, 3, 1, 0xFF, 2, lvl);
}
#else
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
#endif
#ifdef FAM_FRLG
/* Trainer Tower: per-trainer teams. Single (and mixed) floors use one team's first two members,
 * double floors one member from each of two teams, knockout floors one member. */
void orig_BuildEnemyParty(void);
#ifdef LIVE
/* LIVE: per-trainer mixed teams generated at battle start. Single and mixed floors: one call for the
 * trainer's slots; double floors: one member per trainer (the second excludes the first's species);
 * knockout floors: one member. */
void fh_BuildEnemyParty(void)
{
    const u8 *st;
    u32 ct, lvl, two;
    orig_BuildEnemyParty();
    lvl = GetMonData(MON(0), MON_DATA_LEVEL, 0);
    if (!lvl)
        return;
    st = *(const u8 *const *)A_sTrainerTowerState;
    ct = st[4 + 8 + st[0] * 0x3E0 + 2];
    two = GetMonData(MON(1), MON_DATA_SPECIES, 0) != 0;
    if (ct == 1)
    {
        live_party(0, 1, 0, 0xFF, 0, lvl);
        if (two)
            live_party(1, 1, 0, 0xFF, 0, lvl);
    }
    else if (ct == 2)
        live_party(0, 1, 0, 0xFF, 0, lvl);
    else
        live_party(0, two ? 2 : 1, 0, 0xFF, 0, lvl);
}
#else
extern const u16 fh_teams[];  /* [FH_TEAMS][3] pool indexes */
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
#endif

#ifdef FAM_EM
#ifdef BLOCK_FH
/* Emerald FACILITYHACKMONS (lane E2): the pool has its own set table (fh_mons); every literal reference to
 * gBattleFrontierMons points at it. Tower multis and link multis get the retail table back here.
 * Pool sets carry POOL_MARK in evSpread (bit 7) and their ability slot in bit 6. */
struct FMon { u16 species, moves[4]; u8 item, evSpread, nature, pad[3]; };
#ifdef LIVE
/* lane Z3: LIVE has no pool set table; the Dome and Factory read the RAM cache (LC_MONS, see below) */
#define fh_mons ((const struct FMon *)LC_MONS)
#else
extern const struct FMon fh_mons[];
#endif
#define MON_DATA_HP_IV 39
#define CreateMonEVSpread FN(void, CreateMonWithEVSpreadNatureOTID, (void *, u16, u8, u8, u8, u8, u32))
static int solo(void) { return VarGet(VAR_FRONTIER_BATTLE_MODE) < 2; }
#define FACILITY_MONS (*(volatile u32 *)A_gFacilityTrainerMons)

u32 orig_SetFacilityPtrsGetLevel(void);
#ifndef LIVE
u32 fh_SetFacilityPtrsGetLevel(void)
{
    u32 r = orig_SetFacilityPtrsGetLevel();
    if (!solo() && FACILITY_MONS == (u32)fh_mons)
        FACILITY_MONS = A_gBattleFrontierMons;
    return r;
}
#endif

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


#if defined(FAM_EM) && defined(BLOCK_FH) && defined(LIVE)
/* Emerald LIVE (lane W2-gen3): opponents generated at battle start in the facilities whose teams are not
 * shown or saved before the battle: Battle Tower, Palace, Arena, Pike and Pyramid trainers (FillTrainerParty,
 * every regular Frontier trainer, any first slot), the Frontier Brains of those facilities
 * (CreateFrontierBrainPokemon), and the Pike and Pyramid wild Pokemon (their last CalculateMonStats call).
 * Facility single-set mode, item clause, exclusions = the species/items already in the party.
 * Battle Dome and Battle Factory keep the pool sets (their teams are chosen before the battle, shown on the
 * tourney/rental screens and saved by set id). Multis and link multis stay retail (solo() check). */
#define VAR_FRONTIER_FACILITY 0x40CF
#define FAC_DOME 1
#define FAC_FACTORY 4
#define GetLevelFromMonExp FN(u32, GetLevelFromMonExp, (void *))
static int live_here(void)
{
    u32 f = VarGet(VAR_FRONTIER_FACILITY);
    return solo() && f != FAC_DOME && f != FAC_FACTORY;
}

void orig_FillTrainerParty(u32 trainerId, u32 firstMonId, u32 monCount);
void fh_FillTrainerParty(u32 trainerId, u32 firstMonId, u32 monCount)
{
    u32 lvl, f = firstMonId & 0xFF, n = monCount & 0xFF;
    orig_FillTrainerParty(trainerId & 0xFFFF, f, n);
    if ((trainerId & 0xFFFF) >= FRONTIER_TRAINERS_COUNT || !live_here() || !n || f + n > 6)
        return;
    lvl = GetMonData(MON(f), MON_DATA_LEVEL, 0);
    if (!lvl)
        return;
    live_party(f, n, 1, 0xFF, 2, lvl);
}

void orig_CreateFrontierBrainPokemon(void);
static int z3_brain_dome(void);
void fh_CreateFrontierBrainPokemon(void)
{
    u32 n = 0, lvl;
    if (z3_brain_dome())         /* lane Z3: Tucker's three sets come from the Dome's cache */
        return;
    orig_CreateFrontierBrainPokemon();
    if (!live_here())
        return;
    while (n < 3 && GetMonData(MON(n), MON_DATA_SPECIES, 0))
        n++;
    if (!n)
        return;
    lvl = GetMonData(MON(0), MON_DATA_LEVEL, 0);
    live_party(0, n, 1, 0xFF, 2, lvl);
}

void orig_CalculateMonStats(void *mon);
void fh_CalculateMonStats(void *mon)
{
    u32 ra = (u32)__builtin_return_address(0) & ~1u;
    if (mon == (void *)ENEMY && (ra == RET_PIKE_WILD || ra == RET_PYRAMID_WILD) && live_here())
    {
        u32 lvl = GetLevelFromMonExp(mon);
        if (lvl && live_party(0, 1, 1, 0xFF, 0, lvl) >= 1)
            return;              /* build() already calculated the stats */
    }
    orig_CalculateMonStats(mon);
}
#endif


#if defined(FAM_EM) && defined(BLOCK_FH) && defined(LIVE)
/* ------------------------------------------------------------------ lane Z3: Battle Dome and Battle Factory LIVE
 * The Dome and the Factory pick their sets before the battle, show them (tourney cards, rental and swap screens) and
 * save them by set id (domeMonIds, rentalMons[].monId). In LIVE every set id they use is a slot of a RAM cache in free
 * EWRAM (LC_BASE, past the game's last EWRAM variable), and every literal &gBattleFrontierMons in the Dome/Factory
 * functions points at the cache, so every reader of a set id (preview, battle, swap, hints) reads the cache.
 *   ids 0..92   Dome tourney sets (drawn by GetRandomFrontierMonFromSet during the tourney draw)
 *   ids 93..95  Tucker (one 3-member call)
 *   ids 96..159 Factory sets (rentals, opponents, Noland: every GetFactoryMonId call)
 * A set is a pure function of (challenge seed, id): one generator call, facility single-set mode, item clause, seed
 * = challenge seed ^ (id * 0x9E3779B9). The challenge seeds live in saved bytes no code uses (see q7.py / report), so
 * after a reset the cache is rebuilt from the save and shows exactly what was shown before. */
struct LCache { u32 magic, dseed, fseed; u8 draw, dcnt, pad0, pad1; u8 valid[20]; u8 pad2[12]; struct FMon e[160]; u8 buf[120]; };
#define LCH ((struct LCache *)LC_BASE)
typedef char lc_size_check[(sizeof(struct LCache) == 48 + 160 * 16 + 120 && __builtin_offsetof(struct LCache, e) == LC_MONS - LC_BASE) ? 1 : -1];
#define LC_MAGIC 0x335A434Cu
#define DOME_N 93u
#define BRAIN_ID 93u
#define FAC_ID0 96u
#define TRAINER_FRONTIER_BRAIN 1022u
#define TRAINER_PLAYER 1023u
#define FRONTIER_LVL_TENT 2u
#define SB2 (*(u8 *const *)A_gSaveBlock2Ptr)
#define DomeSelected FN(s32, GetDomeTrainerSelectedMons, (u16))
#define DomeTourneyId FN(s32, TrainerIdToDomeTournamentId, (u16))
#define SetFacilityPtrsGetLevel FN(u32, SetFacilityPtrsGetLevel, (void))
extern const u16 fh_items[];

static struct LCache *lc(void)
{
    struct LCache *c = LCH;
    u32 k;
    if (c->magic != LC_MAGIC)
    {
        for (k = 0; k < 48; k++)
            ((u8 *)c)[k] = 0;
        c->magic = LC_MAGIC;
    }
    return c;
}
static int tent(void) { return (SB2[SB_LVLMODE] & 3) == FRONTIER_LVL_TENT; }
static u32 dseed_saved(void) { u8 *s = SB2; return s[SB_DSEED0] | (s[SB_DSEED0 + 1] << 8) | (s[SB_DSEED2] << 16) | ((u32)s[SB_DSEED3] << 24); }
static void dseed_set(u32 v) { u8 *s = SB2; s[SB_DSEED0] = (u8)v; s[SB_DSEED0 + 1] = (u8)(v >> 8); s[SB_DSEED2] = (u8)(v >> 16); s[SB_DSEED3] = (u8)(v >> 24); }
static u32 fseed_saved(void) { u8 *s = SB2; return s[SB_FSEED0] | (s[SB_FSEED1] << 8) | (s[SB_FSEED2] << 16); }
static void fseed_set(u32 v) { u8 *s = SB2; s[SB_FSEED0] = (u8)v; s[SB_FSEED1] = (u8)(v >> 8); s[SB_FSEED2] = (u8)(v >> 16); }
static u32 new_seed(u32 mask)
{
    u32 v;
    do
    {
        v = Random();
        v = ((v << 16) | Random()) & mask;
    } while (!v);
    return v;
}
static int valid(u32 id) { return (LCH->valid[id >> 3] >> (id & 7)) & 1; }
static void clear_ids(u32 lo, u32 hi)
{
    u32 k;
    for (k = lo; k < hi; k++)
        LCH->valid[k >> 3] &= (u8)~(1 << (k & 7));
}
static void sync_dome(void)
{
    struct LCache *c = lc();
    u32 s = dseed_saved();
    if (c->dseed != s)
    {
        clear_ids(0, FAC_ID0);
        c->dseed = s;
    }
}
static void sync_fac(void)
{
    struct LCache *c = lc();
    u32 s = fseed_saved();
    if (c->fseed != s)
    {
        clear_ids(FAC_ID0, 160);
        c->fseed = s;
    }
}
static u32 item_index(u32 item)
{
    u32 k;
    if (!item)
        return 0;
    for (k = 1; k < FH_NITEMS; k++)
        if (fh_items[k] == item)
            return k;
    return 0;
}
/* cache entries id..id+n-1 = one generator call (n members, facility single-set mode, item clause) */
static void gen(u32 seed, u32 id, u32 n)
{
    struct LCache *c = LCH;
    u8 req[36];
    u32 k, i, x;
    int got;
    for (k = 0; k < 36; k++)
        req[k] = 0;
    req[0] = 1;
    req[1] = 0xFF;
    req[2] = 0xFF;
    req[3] = (u8)n;
    req[4] = 2;
    x = seed ^ (id * 0x9E3779B9u);
    req[8] = (u8)x; req[9] = (u8)(x >> 8); req[10] = (u8)(x >> 16); req[11] = (u8)(x >> 24);
    got = ((lg_fn)((u32)lg_code | 1))(lg_table, req, c->buf, 0, 0);
    for (i = 0; i < n; i++)
    {
        u8 *e = (u8 *)&c->e[id + i];
        if ((int)i < got)
        {
            const u8 *m = c->buf + 40 * i;
            for (k = 0; k < 10; k++)                     /* species, moves[4] */
                e[k] = m[k < 2 ? k : k + 4];
            e[10] = (u8)item_index(get16(m + 14));
            e[11] = (m[26] ? 0x3F : 0) | POOL_MARK | (m[20] == 1 ? POOL_SLOT : 0);
            e[12] = m[21] < 25 ? m[21] : 0;
            e[13] = e[14] = e[15] = 0;
        }
        else                                             /* generator error: the retail set of that number */
        {
            const u8 *r = (const u8 *)A_gBattleFrontierMons + 16 * (id + i);
            for (k = 0; k < 16; k++)
                e[k] = r[k];
        }
        c->valid[(id + i) >> 3] |= (u8)(1 << ((id + i) & 7));
    }
}
static void need(u32 seed, u32 id, u32 n)
{
    if (!valid(id))
        gen(seed, id, n);
}

/* Dome: rebuild every set the saved tourney names (after a reset, or after the cache was used by the Factory) */
static void ensure_dome(void)
{
    u8 *s = SB2;
    u16 *mo = (u16 *)(s + SB_DOMEMONS);
    u32 i, j, t, adopt = 0, brain = 0;
    if (lc()->draw || !s[SB_DOMELVL])
        return;
    sync_dome();
    if (!LCH->dseed)
        adopt = 1;
    for (i = 0; i < 16; i++)
    {
        t = *(u16 *)(s + SB_DOMETR + SB_DOMETR_SIZE * i) & 0x3FF;
        if (t == TRAINER_PLAYER)
            continue;
        if (t == TRAINER_FRONTIER_BRAIN)
        {
            brain = 1;
            continue;
        }
        for (j = 0; j < 3; j++)
            if (mo[3 * i + j] >= DOME_N)
                adopt = 1;
    }
    if (adopt)                       /* a tourney saved before this patch: give it live sets once */
    {
        dseed_set(new_seed(0xFFFFFFFFu));
        for (i = 0; i < 16; i++)
        {
            t = *(u16 *)(s + SB_DOMETR + SB_DOMETR_SIZE * i) & 0x3FF;
            if (t != TRAINER_PLAYER && t != TRAINER_FRONTIER_BRAIN)
                for (j = 0; j < 3; j++)
                    mo[3 * i + j] = (u16)(3 * i + j);
        }
        sync_dome();
    }
    for (i = 0; i < 16; i++)
    {
        t = *(u16 *)(s + SB_DOMETR + SB_DOMETR_SIZE * i) & 0x3FF;
        if (t != TRAINER_PLAYER && t != TRAINER_FRONTIER_BRAIN)
            for (j = 0; j < 3; j++)
                need(LCH->dseed, mo[3 * i + j], 1);
    }
    if (brain)
        need(LCH->dseed, BRAIN_ID, 3);
}

/* Factory: rebuild the six saved rentals' sets */
static void ensure_fac(void)
{
    u8 *r;
    u32 k, id, adopt;
    if (tent())
        return;
    sync_fac();
    r = SB2 + RENTAL_OFS;
    adopt = !LCH->fseed;
    for (k = 0; k < 6; k++)
    {
        id = get16(r + RENTAL_SIZE * k);
        if (id < FAC_ID0 || id >= 160)
            adopt = 1;
    }
    if (adopt)                       /* rentals saved before this patch (or none yet) */
    {
        fseed_set(new_seed(0xFFFFFFu));
        for (k = 0; k < 6; k++)
            put16(r + RENTAL_SIZE * k, FAC_ID0 + k);
        SB2[SB_FCOUNT] = 6;
        sync_fac();
    }
    for (k = 0; k < 6; k++)
        need(LCH->fseed, get16(r + RENTAL_SIZE * k), 1);
}

/* the Dome's tourney draw (InitDomeTrainers, InitRandomTourneyTreeResults): every pick is a new cache slot */
u32 orig_GetRandomFrontierMonFromSet(u32 trainerId);
u32 fh_GetRandomFrontierMonFromSet(u32 trainerId)
{
    struct LCache *c = lc();
    u32 id;
    if (!c->draw)
        return orig_GetRandomFrontierMonFromSet(trainerId & 0xFFFF);
    if (c->draw == 2)                /* first pick of this draw: new tourney seed */
    {
        dseed_set(new_seed(0xFFFFFFFFu));
        c->draw = 1;
        c->dcnt = 0;
        sync_dome();
    }
    id = c->dcnt;
    if (++c->dcnt >= DOME_N)
        c->dcnt = 0;
    need(c->dseed, id, 1);
    FACILITY_MONS = LC_MONS;
    return id;
}

/* every Factory pick (rentals, opponents, Noland) is a new cache slot; the counter is saved (SB_FCOUNT) */
u32 orig_GetFactoryMonId(u32 lvlMode, u32 challengeNum, u32 better);
u32 fh_GetFactoryMonId(u32 lvlMode, u32 challengeNum, u32 better)
{
    u32 k, id;
    if (tent())
        return orig_GetFactoryMonId(lvlMode & 0xFF, challengeNum & 0xFF, better & 0xFF);
    sync_fac();
    if (!LCH->fseed)
    {
        fseed_set(new_seed(0xFFFFFFu));
        sync_fac();
    }
    k = SB2[SB_FCOUNT];
    SB2[SB_FCOUNT] = (u8)(k + 1);
    id = FAC_ID0 + (k & 63);
    need(LCH->fseed, id, 1);
    FACILITY_MONS = LC_MONS;
    return id;
}

void orig_CallBattleDomeFunction(void);
void fh_CallBattleDomeFunction(void)
{
    u32 fn = *(volatile u16 *)A_gSpecialVar_0x8004;
    struct LCache *c = lc();
    if (fn == DOME_FUNC_INIT_RESULTS_TREE || fn == DOME_FUNC_INIT_TRAINERS)
    {
        c->draw = 2;
        orig_CallBattleDomeFunction();
        c->draw = 0;
        return;
    }
    ensure_dome();
    orig_CallBattleDomeFunction();
}

void orig_CallBattleFactoryFunction(void);
void fh_CallBattleFactoryFunction(void)
{
    u32 fn = *(volatile u16 *)A_gSpecialVar_0x8004;
    if (!tent())
    {
        if (fn == FACTORY_FUNC_GENERATE_RENTAL_MONS)   /* a new challenge: new seed, counter 0 */
        {
            fseed_set(new_seed(0xFFFFFFu));
            SB2[SB_FCOUNT] = 0;
            sync_fac();
        }
        else
            ensure_fac();
    }
    orig_CallBattleFactoryFunction();
}

void orig_DoBattleFactorySelectScreen(void);
void fh_DoBattleFactorySelectScreen(void)
{
    ensure_fac();
    orig_DoBattleFactorySelectScreen();
}

void orig_DoBattleFactorySwapScreen(void);
void fh_DoBattleFactorySwapScreen(void)
{
    ensure_fac();
    orig_DoBattleFactorySwapScreen();
}

/* the shared pointer setter: Dome and Factory (solo, not the Slateport tent) get the cache */
u32 fh_SetFacilityPtrsGetLevel(void)
{
    u32 r = orig_SetFacilityPtrsGetLevel(), f;
    if (lc()->draw)
    {
        FACILITY_MONS = LC_MONS;
        return r;
    }
    if (tent() || !solo())
        return r;
    f = VarGet(VAR_FRONTIER_FACILITY);
    if (f == FAC_DOME)
    {
        ensure_dome();
        FACILITY_MONS = LC_MONS;
    }
    else if (f == FAC_FACTORY)
    {
        ensure_fac();
        FACILITY_MONS = LC_MONS;
    }
    return r;
}

/* Tucker: GetFrontierBrainMon* (tourney cards, AI picks, winning moves) and his battle party read the cache */
static int dome_brain_live(void) { return VarGet(VAR_FRONTIER_FACILITY) == FAC_DOME && solo(); }
static const struct FMon *brain(u32 i)
{
    ensure_dome();
    sync_dome();
    need(LCH->dseed, BRAIN_ID, 3);
    return &LCH->e[BRAIN_ID + (i < 3 ? i : 0)];
}
u32 orig_GetFrontierBrainMonSpecies(u32 i);
u32 fh_GetFrontierBrainMonSpecies(u32 i)
{
    if (!dome_brain_live())
        return orig_GetFrontierBrainMonSpecies(i & 0xFF);
    return brain(i & 0xFF)->species;
}
u32 orig_GetFrontierBrainMonMove(u32 i, u32 slot);
u32 fh_GetFrontierBrainMonMove(u32 i, u32 slot)
{
    if (!dome_brain_live())
        return orig_GetFrontierBrainMonMove(i & 0xFF, slot & 0xFF);
    return brain(i & 0xFF)->moves[slot & 3];
}
u32 orig_GetFrontierBrainMonNature(u32 i);
u32 fh_GetFrontierBrainMonNature(u32 i)
{
    if (!dome_brain_live())
        return orig_GetFrontierBrainMonNature(i & 0xFF);
    return brain(i & 0xFF)->nature;
}
u32 orig_GetFrontierBrainMonEvs(u32 i, u32 stat);
u32 fh_GetFrontierBrainMonEvs(u32 i, u32 stat)
{
    if (!dome_brain_live())
        return orig_GetFrontierBrainMonEvs(i & 0xFF, stat & 0xFF);
    return ((brain(i & 0xFF)->evSpread >> (stat & 7)) & 1) ? 255 : 0;
}
static int z3_brain_dome(void)
{
    u32 bits, lvl, i, k, n = 0;
    struct Rec r;
    const struct FMon *e;
    if (!dome_brain_live())
        return 0;
    bits = DomeSelected((u16)DomeTourneyId(TRAINER_FRONTIER_BRAIN));
    ZeroEnemyPartyMons();
    lvl = SetFacilityPtrsGetLevel();
    for (i = 0; i < 3; i++, bits >>= 1)
    {
        if (!(bits & 1))
            continue;
        e = brain(i);
        r.species = e->species;
        r.item = fh_items[e->item];
        r.friendship = 255;
        for (k = 0; k < 4; k++)
        {
            r.moves[k] = e->moves[k];
            if (e->moves[k] == 218)
                r.friendship = 0;
        }
        for (k = 0; k < 6; k++)
            r.evs[k] = ((e->evSpread >> k) & 1) ? 255 : 0;
        r.nature = e->nature;
        r.ability = (e->evSpread & POOL_SLOT) ? 1 : 0;
        r.iv = 31;
        build(MON(n), &r, lvl);
        n++;
    }
    return 1;
}
#endif
