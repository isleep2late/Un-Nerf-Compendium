/* livegen.h - in-game hackmons team generator (is2l v1.0.4, UNC REMATCH / FACILITYHACKMONS / tournament).
 * Spec: SPEC.md. Freestanding C99: no libc, no heap, no globals, no recursion, bounded loops,
 * integer-only, deterministic for a seed. All multi-byte fields are little-endian. */
#ifndef LIVEGEN_H
#define LIVEGEN_H

#include <stdint.h>

#define LG_REQ_SIZE     36   /* request block, bytes */
#define LG_MEMBER_SIZE  40   /* one generated member, bytes */
#define LG_MAX_MEMBERS  6
#define LG_OUT_SIZE     (LG_MEMBER_SIZE * LG_MAX_MEMBERS)

/* request block (byte offsets) */
#define LG_RQ_MODE      0    /* 0 = team (themed or mixed), 1 = facility single set */
#define LG_RQ_THEME     1    /* game type id of the theme, 0xFF = mixed */
#define LG_RQ_PARTNER   2    /* game type id of the leader's partner type (Gen 1 disguise sprites/types), 0xFF none */
#define LG_RQ_SIZE      3    /* members wanted, 1..6 */
#define LG_RQ_FLAGS     4    /* bit0 Gen 1 disguises allowed, bit1 item clause (no duplicate items) */
#define LG_RQ_LEVEL     5    /* level used for Gen 1 disguise stats (0 = 100) */
#define LG_RQ_NEXSP     6    /* count of excluded species (0..6) */
#define LG_RQ_NEXIT     7    /* count of excluded items (0..6) */
#define LG_RQ_SEED      8    /* u32 seed (used when no rng callback is given; 0 is replaced by 0x6C8E9CF5) */
#define LG_RQ_EXSP      12   /* u16[6] excluded species (game ids): species already in the opponent's party */
#define LG_RQ_EXIT      24   /* u16[6] excluded items (game ids): facility item clause */

#define LG_RF_DISGUISE  1
#define LG_RF_ITEMCLAUSE 2

/* member record (byte offsets) */
#define LG_M_SPECIES    0    /* u16 species shown (game id; the sprite species for a Gen 1 disguise) */
#define LG_M_BASE       2    /* u16 species whose base stats it has (== species except disguises: Mewtwo/Mew) */
#define LG_M_TYPE1      4    /* u8 game type id */
#define LG_M_TYPE2      5    /* u8 game type id (== type1 when single-typed) */
#define LG_M_MOVES      6    /* u16[4] game move ids */
#define LG_M_ITEM       14   /* u16 game item id, 0 = none */
#define LG_M_ABILITY    16   /* u16 hackmons ability (free pick from Gen 4; the species' own in Gen 3), 0 none */
#define LG_M_ABNAT      18   /* u16 natural ability (best of the species' own slots) */
#define LG_M_ABSLOT     20   /* u8 slot of the natural ability 0/1/2 (2 = hidden), 0xFF none */
#define LG_M_NATURE     21   /* u8 0-24, 0xFF none */
#define LG_M_ROLE       22   /* u8 0 PHYS 1 SPEC 2 WALL 3 GLUE */
#define LG_M_FLAGS      23   /* bit0 disguise, bit1 off_type filler, bit2 dual_type filler */
#define LG_M_TERA       24   /* u8 game type id (Gen 9), 0xFF none */
#define LG_M_IV         25   /* u8 15 (DV) or 31 */
#define LG_M_EV         26   /* u16 65535 stat exp / 255 / 252 EVs / 200 AVs (Let's Go) / 10 effort levels (LA) */
#define LG_M_STATS      28   /* u16[5] hp atk def spe spc: Gen 1 disguises only, at LG_RQ_LEVEL, cap 999 */
#define LG_M_FORM       38   /* u8 form (Legends: Arceus), else 0 */

#define LG_ERR_TABLE   (-1)
#define LG_ERR_REQ     (-2)

typedef uint32_t (*lg_rng_fn)(void *ctx);

/* The one entry point. tables: the game's blob (gen_tables.py). req: LG_REQ_SIZE bytes. out: LG_OUT_SIZE bytes.
 * rng: when not NULL it is called exactly once and its 32-bit result is the seed; else the seed in req is used.
 * Returns the number of members written (1..6) or a negative error. */
int lg_generate(const void *tables, const void *req, void *out, lg_rng_fn rng, void *rng_ctx);

#endif
