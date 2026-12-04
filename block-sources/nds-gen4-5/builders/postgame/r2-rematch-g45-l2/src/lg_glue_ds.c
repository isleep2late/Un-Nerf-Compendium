/* lg_glue_ds.c - lane R2-rom-g45 copy of lane W3-gen4-5's glue (is2l v1.0.4 quant14, 2026-12-03). UNTESTED DRAFT.
 * One change: rematch() hands each generated member's nature, natural ability slot and EV value to pc_note()
 * (pc_glue_ds.c), which writes them into the member while the game builds the party.
 *
 *
 * LIVE sub-switch of the REMATCH and FACILITYHACKMONS blocks for Diamond, Pearl, Platinum, HeartGold, SoulSilver,
 * Black, White, Black 2 and White 2: the team (REMATCH) or the set (Battle Tower / Frontier / Subway / PWT) is made
 * by the shared on-the-fly generator (../../../rematch/livegen/livegen.c, linked unchanged) when the game reads it.
 *
 * Hook: every game reads a trainer party and a facility set through a small tail-call wrapper that ends in
 * "ldr r3, =ReadFile; bx r3" with (dest, archive, member) in r0-r2. The builder points that wrapper's literal at
 * lg_hook below, which first calls the game's own reader (so the baked POOL bytes are still read and are the
 * fallback), then overwrites the bytes the game is about to use. Nothing else in the game changes.
 *
 * Lives in the ITCM code cave (RAM, copied from the ARM9 autoload block at boot). Its state (request, output,
 * set cache) is the lg_ram struct, also in the cave, so it uses no heap and only a little stack.
 *
 * Built per game with -D values from w3live.py: LG_FMT (1 DP, 2 Pt, 3 HGSS, 5 Gen 5), LG_TRP_ARC (trainer party
 * archive), LG_SET_ARC0..3 (facility set archives, 0xFFFF unused), LG_READ_ADDR / LG_MT_ADDR (the game's reader
 * and MT random function, bit 0 = Thumb) and the generated header lg_game.h (rematch trainer ranges, theme type).
 */
#include <stdint.h>
#include "livegen.h"
#include "lg_game.h"   /* LG_NREM, lg_rem[] = {first, last, theme} */

/* the game's own file reader (the wrapper's original literal, mode bit included) and its 32-bit Mersenne Twister;
 * called through pointers so the BLX picks ARM or Thumb from bit 0 (BW1's are ARM code) */
typedef void (*read_fn)(void *dst, uint32_t arc, uint32_t idx);
typedef uint32_t (*mt_fn)(void);
#define game_read ((read_fn)LG_READ_ADDR)
#define game_mt ((mt_fn)LG_MT_ADDR)
extern const unsigned char lg_table[];
extern void pc_note(int i, uint8_t nat, uint8_t slot, uint8_t ev);

#define NCACHE 64      /* facility sets kept so a set number read again (rebuilds, rentals, swaps) gives the same set */

struct lg_ent { uint32_t key; uint16_t age; uint8_t set[16]; uint16_t pad; };
struct lg_state {
    uint8_t req[LG_REQ_SIZE];
    uint8_t out[LG_OUT_SIZE];
    uint16_t tick;
    uint8_t last[3];   /* cache slots of the last three new sets (their species and items are excluded) */
    uint8_t nlast;
    struct lg_ent c[NCACHE];
};
/* zero-filled, in the cave (section kept inside .text by the link, so it is copied with the cave) */
__attribute__((section(".text.zz_lgram"), aligned(4))) struct lg_state lg_ram;

static void clr(uint8_t *p, int n) { while (n--) *p++ = 0; }
static void cp(uint8_t *d, const uint8_t *s, int n) { while (n--) *d++ = *s++; }
static uint16_t g16(const uint8_t *p) { return (uint16_t)(p[0] | p[1] << 8); }
static void p16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }

static uint32_t rng_cb(void *ctx) { (void)ctx; return game_mt(); }

static int gen(uint8_t mode, uint8_t theme, uint8_t size, uint8_t flags) {
    struct lg_state *s = &lg_ram;
    s->req[LG_RQ_MODE] = mode;
    s->req[LG_RQ_THEME] = theme;
    s->req[LG_RQ_PARTNER] = 0xFF;
    s->req[LG_RQ_SIZE] = size;
    s->req[LG_RQ_FLAGS] = flags;
    s->req[LG_RQ_LEVEL] = 0;
    return lg_generate(lg_table, s->req, s->out, rng_cb, 0);
}

/* ---- REMATCH: overwrite the baked party (format 3: moves and items) with a generated team, same levels */
#if LG_FMT == 1
#define STRIDE 16
#else
#define STRIDE 18
#endif

static void rematch(uint8_t *party, uint32_t tid) {
    int i, n, k;
    uint8_t theme = 0xFE;
    for (k = 0; k < LG_NREM; k++)
        if (tid >= lg_rem[k][0] && tid <= lg_rem[k][1]) { theme = (uint8_t)lg_rem[k][2]; break; }
    if (theme == 0xFE) return;
    clr(lg_ram.req, LG_REQ_SIZE);
    n = gen(0, theme, 6, 0);
    if (n < 1) return;            /* table or request error: the baked team stays */
    for (i = 0; i < n; i++) {
        const uint8_t *m = lg_ram.out + i * LG_MEMBER_SIZE;
        uint8_t *e = party + i * STRIDE;
        uint8_t slot = m[LG_M_ABSLOT];
        uint16_t ev = g16(m + LG_M_EV);
        if (slot == 0xFF) slot = 0;
        pc_note(i, m[LG_M_NATURE], slot, (uint8_t)(ev > 255 ? 255 : ev));
#if LG_FMT == 5
        /* Gen 5: u8 difficulty, u8 gender/ability, u8 level, u8 pad, u16 species, u16 form, u16 item, u16 moves[4] */
        e[0] = 255;
        e[1] = (uint8_t)(((slot > 2 ? 2 : slot) + 1) << 4);
        p16(e + 4, g16(m + LG_M_SPECIES));
        p16(e + 6, m[LG_M_FORM]);
        p16(e + 8, g16(m + LG_M_ITEM));
        cp(e + 10, m + LG_M_MOVES, 8);
#else
        /* Gen 4: difficulty, level (kept), species | form << 10, item, moves[4] (+ ball seal, kept) */
#if LG_FMT == 3
        e[0] = 255;
        e[1] = (uint8_t)(((slot > 1 ? 1 : slot) + 1) << 4);
#else
        p16(e, 255);
#endif
        p16(e + 4, (uint16_t)(g16(m + LG_M_SPECIES) | (m[LG_M_FORM] << 10)));
        p16(e + 6, g16(m + LG_M_ITEM));
        cp(e + 8, m + LG_M_MOVES, 8);
#endif
    }
}

/* ---- FACILITYHACKMONS: one 16-byte set (species, moves[4], EV flags, nature, item, form) per set number.
 * The game reads a set number several times (pick, duplicate check, build, Factory rentals and swaps), so a new set
 * is kept in a 64-entry cache; it is excluded from the next new sets by species and item, so the game's own
 * duplicate checks pass for the sets of one trainer. */
static void facility(uint8_t *set, uint32_t key) {
    struct lg_state *s = &lg_ram;
    int i, best = 0, n;
    s->tick++;
    for (i = 0; i < NCACHE; i++) {
        if (s->c[i].age && s->c[i].key == key) {
            cp(set, s->c[i].set, 16);
            s->c[i].age = s->tick ? s->tick : 1;
            return;
        }
    }
    clr(s->req, LG_REQ_SIZE);
    for (i = 0; i < s->nlast; i++) {
        const uint8_t *o = s->c[s->last[i]].set;
        p16(s->req + LG_RQ_EXSP + 2 * i, g16(o));
        p16(s->req + LG_RQ_EXIT + 2 * i, g16(o + 12));
    }
    s->req[LG_RQ_NEXSP] = s->nlast;
    s->req[LG_RQ_NEXIT] = s->nlast;
    n = gen(1, 0xFF, 1, LG_RF_ITEMCLAUSE);
    if (n < 1) return;            /* error: the baked set stays */
    {
        const uint8_t *m = s->out;
        cp(set + 2, m + LG_M_MOVES, 8);
        p16(set, g16(m + LG_M_SPECIES));
        set[10] = 0x3F;           /* every stat flagged: 1530 / 6 = 255 each with FACILITYHACKMONS' EV split */
        set[11] = m[LG_M_NATURE] == 0xFF ? 0 : m[LG_M_NATURE];
        p16(set + 12, g16(m + LG_M_ITEM));
        p16(set + 14, m[LG_M_FORM]);
    }
    for (i = 1; i < NCACHE; i++)  /* least recently used slot (age 0 = empty) */
        if (s->c[i].age < s->c[best].age) best = i;
    s->c[best].key = key;
    s->c[best].age = s->tick ? s->tick : 1;
    cp(s->c[best].set, set, 16);
    if (s->nlast < 3) s->nlast++;
    s->last[2] = s->last[1];
    s->last[1] = s->last[0];
    s->last[0] = (uint8_t)best;
}

__attribute__((section(".text.lg_hook"))) void lg_hook(void *dst, uint32_t arc, uint32_t idx) {
    game_read(dst, arc, idx);
    if (arc == LG_TRP_ARC) {
#ifdef LG_WITH_REMATCH_TABLE
        rematch((uint8_t *)dst, idx);
#endif
    } else if (arc == LG_SET_ARC0 || arc == LG_SET_ARC1 || arc == LG_SET_ARC2 || arc == LG_SET_ARC3) {
        facility((uint8_t *)dst, (arc << 16) | idx);
    }
}
