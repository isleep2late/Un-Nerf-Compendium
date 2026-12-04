/* UNTESTED DRAFT (2026-12-02). Lane H2: Gen 3 FireRed-family hacks, Un-Nerf blocks PIECES, REMATCH,
 * FACILITY255, FACILITYHACKMONS. Compiled once per hack and block by h2.py (-DBLOCK_x -DFAC_x, addresses in game.h,
 * every address checked in that hack). Each block has its own free region and its own hook sites, so the
 * blocks (and R8b's LEVEL255 / EVTOTAL) apply in any mix and any order. Blocks see each other only at run time:
 *   LEVEL255 present <=> the byte at R8b's first LEVEL255 site holds its patched value.
 * No writable globals: state lives in saved vars (REMATCH) or the game's own RAM. */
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
#define FlagGet FN(u8, FlagGet, (u16))
#define FlagClear FN(u8, FlagClear, (u16))

#define MON_DATA_SPECIES 11
#define MON_DATA_HELD_ITEM 12
#define MON_DATA_EXP 25
#define MON_DATA_HP_EV 26
#define MON_DATA_FRIENDSHIP 32
#define MON_DATA_ABILITY_NUM 46
#define MON_DATA_LEVEL 56

#define BT_LINK 0x2u
#define BT_TRAINER 0x8u
#define BT_MULTI 0x40u
#define BT_TWO_OPP 0x200000u
#define BT_PARTNER 0x400000u
#define BT_FRONTIER (0x100u | 0x2000000u | 0x4000000u)    /* CFRU: tower | sands | circus */
#define FLAGS (*(volatile u32 *)A_gBattleTypeFlags)
#define OPPONENT (*(volatile u16 *)A_gTrainerBattleOpponent_A)

#define ENEMY ((u8 *)A_gEnemyParty)
#define MON(i) (ENEMY + 100 * (i))

struct Rec { u16 species, item, moves[4]; u8 evs[6]; u8 nature, ability, iv, friendship; };

static int l255(void)
{
    return *(volatile const u8 *)L255_SITE == L255_POST;
}

static u32 rnd(u32 n)
{
    return ((u32)Random() * n) >> 16;
}

#ifdef LIVE
/* lane K3: on-the-fly sets (LIVE sub-switch of REMATCH and FACILITYHACKMONS) */
#define PKSIZE 100
#define LG_SLOTS 2
static u32 rand32(void) { u32 a = Random(); return (a << 16) | Random(); }
#include "../../src/live_g3.h"
#endif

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

/* re-level an existing mon to 255: the experience for 255 comes from the game's own CreateMon (its own table,
 * whatever its layout), then the game's own stat calculation runs */
#if defined(BLOCK_F255)
static void relevel255(u8 *mon)
{
    u8 tmp[100];
    u32 sp = GetMonData(mon, MON_DATA_SPECIES, 0), exp;
    if (!sp)
        return;
    CreateMonWithNature(tmp, sp, 255, 0, 0);
    exp = GetMonData(tmp, MON_DATA_EXP, 0);
    SetMonData(mon, MON_DATA_EXP, &exp);
    CalculateMonStats(mon);
}
#endif

/* ------------------------------------------------------------------ PIECES: battled legendaries come back */
#ifdef BLOCK_PIECES
extern const u16 pc_flags[];          /* 0xFFFF-terminated */
void orig_ClearTempFieldEventData(void);
void pc_ClearTempFieldEventData(void)
{
    const u16 *p;
    orig_ClearTempFieldEventData();
    if (!FlagGet(GAME_CLEAR))
        return;
    for (p = pc_flags; *p != 0xFFFF; p++)
        FlagClear(*p);
}
#endif

/* ------------------------------------------------------------------ REMATCH */
#ifdef BLOCK_REMATCH
#ifdef LIVE
extern const u8 rm_theme[];           /* [leader] the hack's type id of the leader's theme, 0xFF = mixed (Champion) */
#else
extern const struct Rec rm_teams[];   /* [leader][RM_TEAMS][6] */
#endif
extern const u16 rm_ladder[];         /* rounds 1..6, then "after" */
extern const u8 rm_slot[];            /* [leader][2] = counter var index, bit shift */
extern const u16 rm_cvars[];          /* the counter vars (free saved vars of this hack) */
void orig_BattleAI_SetupAIData(u32 d);
#define CTL RM_VCTL                   /* bits 0-4 leader+1, bit 5 armed, bit 6 in a rematch battle */
#define TID RM_VTID

static u32 count(u32 i)
{
    return (VarGet(rm_cvars[rm_slot[i * 2]]) >> rm_slot[i * 2 + 1]) & 7;
}

/* hook right after the enemy party is built (retail and CFRU builders both end there) */
void rm_post_party(void)
{
    u32 c = VarGet(CTL), a = c & 0x1F;
    if ((c & 0x20) && a && a <= RM_LEADERS && (FLAGS & BT_TRAINER)
        && !(FLAGS & (BT_LINK | BT_MULTI | BT_TWO_OPP | BT_PARTNER | BT_FRONTIER)))
    {
        u32 n = count(a - 1), lvl;
        const struct Rec *t;
        int i;
        if (n > 6)
            n = 6;
        lvl = rm_ladder[n];
        if (lvl > 100 && !l255())
            lvl = 100;
        if (lvl > RM_MAXLVL)
            lvl = RM_MAXLVL;
#ifdef LIVE
        {
            struct Rec tl[6];
            int got = live_recs(tl, 6, 0, rm_theme[a - 1], 0, 0, 0);
            (void)t;
            ZeroEnemyPartyMons();
            for (i = 0; i < got; i++)
                build(MON(i), &tl[i], lvl);
        }
#else
        t = &rm_teams[((a - 1) * RM_TEAMS + rnd(RM_TEAMS)) * 6];
        ZeroEnemyPartyMons();
        for (i = 0; i < 6; i++)
            build(MON(i), &t[i], lvl);
#endif
        VarSet(TID, OPPONENT);
        VarSet(CTL, (u16)((c & 0x1F) | 0x40));
        return;
    }
    if (c & 0x60)
        VarSet(CTL, (u16)(c & 0x1F));   /* any other battle disarms and ends the rematch battle state */
}

void rm_BattleAI_SetupAIData(u32 d)
{
    orig_BattleAI_SetupAIData(d);
    if ((VarGet(CTL) & 0x40) && OPPONENT == VarGet(TID))
        AI_FLAGS_PTR |= RM_AI_FLAGS;
}

/* callnative targets (script side) */
void rm_begin(void) { VarSet(CTL, (u16)(((*(volatile u16 *)A_gSpecialVar_0x8004 + 1) & 0x1F) | 0x20)); }
void rm_clear(void) { VarSet(CTL, 0); }

void rm_won(void)
{
    u32 a = VarGet(CTL) & 0x1F;
    if (a && a <= RM_LEADERS)
    {
        u32 i = a - 1, n = count(i);
        if (n < 7)
        {
            u16 var = rm_cvars[rm_slot[i * 2]];
            u32 sh = rm_slot[i * 2 + 1];
            u16 v = VarGet(var);
            VarSet(var, (u16)((v & ~(7u << sh)) | ((n + 1) << sh)));
        }
    }
    VarSet(CTL, 0);
}
#endif

/* ------------------------------------------------------------------ FACILITY255 */
#ifdef BLOCK_F255
#ifdef FAC_TT
/* Trainer Tower (retail code kept by the hack): every mode is solo; the enemy level is the player's highest. */
s32 orig_GetPartyMaxLevel(void);
s32 f255_GetPartyMaxLevel(void)
{
    if (l255())
        return 255;
    return orig_GetPartyMaxLevel();
}
#endif
#ifdef FAC_CFRU
/* CFRU Battle Frontier (tower, sands, circus): after the party build, solo battles only */
void f255_post_party(void)
{
    int i;
    if (!l255() || !(FLAGS & BT_FRONTIER) || (FLAGS & (BT_LINK | BT_MULTI | BT_TWO_OPP | BT_PARTNER)))
        return;
    for (i = 0; i < 6; i++)
        relevel255(MON(i));
}
#endif
#endif

/* ------------------------------------------------------------------ FACILITYHACKMONS */
#ifdef BLOCK_FH
#ifdef LIVE
#ifdef FAC_TT
/* LIVE Trainer Tower: after the hack's builder ran, the floor's opponents are generated at battle start (team mode,
 * mixed): single and knockout floors one member, double floors two (one call, so two different species) */
void orig_BuildEnemyParty(void);
void fh_BuildEnemyParty(void)
{
    struct Rec tl[2];
    u32 lvl, n;
    int got, i;
    orig_BuildEnemyParty();
    lvl = GetMonData(MON(0), MON_DATA_LEVEL, 0);
    if (!lvl)
        return;
    n = GetMonData(MON(1), MON_DATA_SPECIES, 0) ? 2 : 1;
    got = live_recs(tl, n, 0, 0xFF, 0, 0, 0);
    for (i = 0; i < got; i++)
        build(MON(i), &tl[i], lvl);
}
#endif
#ifdef FAC_CFRU
/* LIVE CFRU Battle Frontier (solo): every opponent the hack built is replaced by a set generated at battle start, at
 * the level the hack gave it (or 255 after FACILITY255): one call, facility mode, item clause (different species and
 * items in the team) */
void fh_post_party(void)
{
    struct Rec tl[6];
    u32 lvl[6], n = 0, i, k;
    int got;
    if (!(FLAGS & BT_FRONTIER) || (FLAGS & (BT_LINK | BT_MULTI | BT_TWO_OPP | BT_PARTNER)))
        return;
    for (i = 0; i < 6; i++)
    {
        lvl[i] = GetMonData(MON(i), MON_DATA_SPECIES, 0) ? GetMonData(MON(i), MON_DATA_LEVEL, 0) : 0;
        if (lvl[i])
            n++;
    }
    if (!n)
        return;
    got = live_recs(tl, n, 1, 0xFF, 2, 0, 0);
    for (i = 0, k = 0; i < 6 && (int)k < got; i++)
        if (lvl[i])
            build(MON(i), &tl[k++], lvl[i]);
}
#endif
#else
extern const struct Rec fh_pool[];
#ifdef FAC_TT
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
        build(MON(0), &fh_pool[fh_teams[a * 3]], lvl);
    else
    {
        build(MON(0), &fh_pool[fh_teams[a * 3]], lvl);
        if (GetMonData(MON(1), MON_DATA_SPECIES, 0))
            build(MON(1), &fh_pool[fh_teams[a * 3 + 1]], lvl);
    }
}
#endif
#ifdef FAC_CFRU
/* CFRU Battle Frontier: every opponent built for a solo frontier battle becomes a random pool set at the level the
 * hack gave it (or 255 after FACILITY255); species and items unique within the team (the facility clauses). */
void fh_post_party(void)
{
    u32 lvl[6], pick[6], n = 0, tries = 0, i, k;
    if (!(FLAGS & BT_FRONTIER) || (FLAGS & (BT_LINK | BT_MULTI | BT_TWO_OPP | BT_PARTNER)))
        return;
    for (i = 0; i < 6; i++)
        lvl[i] = GetMonData(MON(i), MON_DATA_SPECIES, 0) ? GetMonData(MON(i), MON_DATA_LEVEL, 0) : 0;
    while (n < 6 && tries < 400)
    {
        u32 p = rnd(FH_POOL);
        tries++;
        for (k = 0; k < n; k++)
            if (fh_pool[pick[k]].species == fh_pool[p].species
             || (fh_pool[p].item && fh_pool[pick[k]].item == fh_pool[p].item))
                break;
        if (k == n)
            pick[n++] = p;
    }
    while (n < 6)
    {
        pick[n] = pick[n - 1] + 1;
        if (pick[n] >= FH_POOL)
            pick[n] = 0;
        n++;
    }
    for (i = 0; i < 6; i++)
        if (lvl[i])
            build(MON(i), &fh_pool[pick[i]], lvl[i]);
}
#endif
#endif /* LIVE */
#endif
