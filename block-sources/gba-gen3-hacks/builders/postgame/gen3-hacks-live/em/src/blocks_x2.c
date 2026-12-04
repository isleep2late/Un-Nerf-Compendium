/* UNTESTED DRAFT (2026-12-02, lane X2, from lane H3's blocks_h3.c). PIECES, REMATCH, FACILITY255, FACILITYHACKMONS
 * for Emerald-based hacks. X2 changes: REMATCH counters for up to 30 leaders (5 per saved var, the active leader in
 * its own var), the strongest AI flags of the hack's reference in rematch battles (BattleAI_SetupFlags or GetAiFlags
 * wrapped), FACILITYHACKMONS IVs 31 for expansion TrainerMon pool sets (CreateFacilityMon wrapped), and PIECES. */
/* (H3 header follows)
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
#ifndef A_CreateMon
#define A_CreateMon 0
#endif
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

#ifdef LIVE
/* lane K3: on-the-fly sets (LIVE sub-switch of REMATCH and FACILITYHACKMONS) */
#define PKSIZE 100
#define LG_SLOTS 3
#include "../../src/live_g3.h"
#endif

/* the hack's maximum level for a species: CreateMon at 255 (the game's own experience lookup and level loop) */
static u32 max_level(u16 species)
{
    u32 tmp[25];
    CreateMon(tmp, species, 255, 0, 0, 0, OT_ID_RANDOM_NO_SHINY, 0);
    return GetMonData(tmp, MD_LEVEL, 0) & 0xFF;
}

#if defined(BLOCK_REMATCH) || (defined(BLOCK_FH) && defined(LIVE))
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
#ifdef LIVE
extern const u8 rm_theme[];           /* [leader] the hack's type id of the theme, 0xFF = mixed (Champion) */
#else
extern const struct Rec rm_teams[];   /* [leader][RM_TEAMS][6] */
#endif
extern const u16 rm_ids[];            /* [leader][RM_IDS], 0xFFFF = none */
extern const u16 rm_ladder[];         /* rounds 1..6, then "after" */
extern const u8 rm_slot[];            /* [leader][2] = var index 0..2, bit shift */
u32 orig_CreateNPCTrainerParty(void *party, u32 trainerNum, u32 first);

#define RM_ACTIVE (RM_VAR0 + RM_NCV)     /* leader + 1 while a rematch is armed or running, else 0 */
static u32 active(void) { return VarGet(RM_ACTIVE); }

static void set_active(u32 a) { VarSet(RM_ACTIVE, (u16)a); }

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
        int i, got = 6;
#ifdef LIVE
        struct Rec t[6];
        got = live_recs(t, 6, 0, rm_theme[a - 1], 0, 0, 0);
        if (got < 1)
            return n & 0xFF;
#else
        const struct Rec *t;
        t = &rm_teams[((a - 1) * RM_TEAMS + rnd(RM_TEAMS)) * 6];
#endif
        if (c > 6)
            c = 6;
        lvl = rm_ladder[c];
        cap = max_level(t[0].species);
        if (lvl > 100)
            lvl = cap > 100 ? (lvl < cap ? lvl : cap) : 100;   /* clamped to the hack's own maximum */
        ZeroEnemyPartyMons();
        for (i = 0; i < got; i++)
            build(MON(i), &t[i], lvl);
        n = got;
    }
    return n & 0xFF;
}

#define AI_STRUCT (*(volatile u32 *)(*(volatile u32 *)A_gBattleResources + 0x14))
#ifdef RM_AI_SETUPFLAGS
/* legacy / expansion 1.5-1.7: one aiFlags word in the AI struct (offset read from the hack's own setup code) */
void orig_BattleAI_SetupFlags(void);
void rm_BattleAI_SetupFlags(void)
{
    u32 a;
    orig_BattleAI_SetupFlags();
    a = active();
    if (a && a <= RM_LEADERS && match(a, *(volatile u16 *)A_gTrainerBattleOpponent_A))
        *(volatile u32 *)(AI_STRUCT + RM_AI_OFS) |= RM_AI_FLAGS;
}
#endif
#ifdef RM_AI_GETAIFLAGS
/* expansion 1.9: flags per battler from GetAiFlags(trainerId) */
u32 orig_GetAiFlags(u32 trainerId);
u32 rm_GetAiFlags(u32 trainerId)
{
    u32 r = orig_GetAiFlags(trainerId & 0xFFFF), a = active();
    if (a && a <= RM_LEADERS && match(a, trainerId & 0xFFFF))
        r |= RM_AI_FLAGS;
    return r;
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
#ifdef A_CreateFacilityMon
/* expansion TrainerMon pools: CreateFacilityMon takes its IVs from the facility's fixedIV argument; a pool set
 * (inside fh_mons) gets 31. */
extern const u8 fh_mons_end[];
void orig_CreateFacilityMon(const u8 *fmon, u32 level, u32 fixedIV, u32 otID, u32 flags, void *dst);
void fh_CreateFacilityMon(const u8 *fmon, u32 level, u32 fixedIV, u32 otID, u32 flags, void *dst)
{
    if (fmon >= fh_mons && fmon < fh_mons_end)
        fixedIV = 31;
    orig_CreateFacilityMon(fmon, level & 0xFFFF, fixedIV & 0xFF, otID, flags, dst);
}
#endif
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

#if defined(BLOCK_FH) && defined(LIVE)
/* lane K3 LIVE: at battle start every opponent of a solo Tower/Palace/Arena/Pike/Pyramid battle is replaced by a set
 * generated in the game (one call: facility mode, item clause), at the level the hack gave it. Dome and Factory keep
 * the pool (their sets are shown and saved before the battle). Bits: pokeemerald/expansion battle.h (same values). */
#define BTF (*(volatile u32 *)A_gBattleTypeFlags)
#define BT_TRAINER (1u << 3)
#define BT_TOWER (1u << 8)
#define BT_PALACE (1u << 17)
#define BT_ARENA (1u << 18)
#define BT_PIKE (1u << 20)
#define BT_PYRAMID (1u << 21)
#define BT_SKIP ((1u << 1) | (1u << 6) | (1u << 15) | (1u << 16) | (1u << 19) | (1u << 22) | (1u << 23) | (1u << 24))
#define MD_LEVEL_ MD_LEVEL
static void fh_live(void)
{
    struct Rec t[6];
    u32 lvl[6], n = 0, i, k;
    int got;
    for (i = 0; i < 6; i++)
    {
        lvl[i] = GetMonData(MON(i), MD_SPECIES, 0) ? (GetMonData(MON(i), MD_LEVEL_, 0) & 0xFF) : 0;
        if (lvl[i])
            n++;
    }
    if (!n)
        return;
    got = live_recs(t, n, 1, 0xFF, 2, 0, 0);
    for (i = 0, k = 0; i < 6 && (int)k < got; i++)
        if (lvl[i])
            build(MON(i), &t[k++], lvl[i]);
}
#define CB2_InitBattle FN(void, CB2_InitBattle, (void))
void fh_CB2_InitBattle(void)
{
    u32 f = BTF;
    if ((f & (BT_TOWER | BT_PALACE | BT_ARENA | BT_PIKE | BT_PYRAMID)) && !(f & BT_SKIP) && fh_solo()
        && ((f & (BT_PIKE | BT_PYRAMID)) || FACILITY_MONS == (u32)fh_mons))
        fh_live();
    CB2_InitBattle();
}
#endif

/* ------------------------------------------------------------------ PIECES */
#ifdef BLOCK_PIECES
/* hide flags read as clear while a rule holds; no save data changes (writes to such a flag are left to the game). */
struct PcGroup { u16 first, n, bag; };   /* taken flags pc_taken[first .. first+n), bag: VAR_STARTER_MON counts */
extern const u16 pc_legend[];             /* pairs (flag, battled flag), 0xFFFF-terminated */
extern const u16 pc_show[];               /* pairs (hide flag, group), 0xFFFF-terminated */
extern const struct PcGroup pc_groups[];
extern const u16 pc_taken[];
#define FlagGetX FN(u8, FlagGet, (u16))
#define GetStarterPokemon FN(u16, GetStarterPokemon, (u16))

/* 0 no member taken, 1 started and something left, 2 all taken */
static u32 state(u32 g)
{
    const struct PcGroup *G = &pc_groups[g];
    u32 i, t = 0, native = 0xFFFF;
    if (G->bag)
    {
        if (!FlagGetX(FLAG_SYS_POKEMON_GET))
            return 0;
        native = VarGet(VAR_STARTER_MON);
    }
    for (i = 0; i < G->n; i++)
        if (i == native || FlagGetX(pc_taken[G->first + i]))
            t++;
    if (!t)
        return 0;
    return t >= G->n ? 2 : 1;
}

u32 orig_FlagGet(u32 id);
/* K2: pairs (flag, battled flag): the flag reads clear after the Champion when the battled flag is truly set (for a
   legend object's hide flag and a trigger legendary's own "done" flag the pair is (flag, flag)) */
static int legend(u32 id)
{
    const u16 *p;
    for (p = pc_legend; *p != 0xFFFF; p += 2)
        if (p[0] == id && (p[1] == id || orig_FlagGet(p[1])))
            return 1;
    return 0;
}

u8 *orig_GetFlagPointer(u32 id);
#ifdef PC_HOOK_FLAGGET
u32 pc_FlagGet(u32 id)
{
    const u16 *p;
    id &= 0xFFFF;
    if (!orig_FlagGet(id))
        return 0;
    if (legend(id) && orig_FlagGet(GAME_CLEAR))
        return 0;
    for (p = pc_show; *p != 0xFFFF; p += 2)
        if (p[0] == id && state(p[1]) == 1)
            return 0;
    return 1;
}
#endif

/* callnatives: VAR_0x8005 = group -> VAR_RESULT = state; VAR_0x8005 = index -> VAR_0x8004 = the hack's starter */
void pc_state(void) { VarSet(0x800D, (u16)state(VarGet(0x8005))); }
#ifdef A_GetStarterPokemon
void pc_bag_species(void) { VarSet(0x8004, GetStarterPokemon(VarGet(0x8005))); }
#endif
#endif
