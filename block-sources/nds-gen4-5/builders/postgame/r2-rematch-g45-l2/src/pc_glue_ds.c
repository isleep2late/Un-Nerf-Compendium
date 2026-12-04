/* pc_glue_ds.c - lane R2-rom-g45 (is2l v1.0.4 quant14, 2026-12-03). UNTESTED DRAFT.
 *
 * REMATCH post-create step for Diamond, Pearl, Platinum, HeartGold, SoulSilver, Black, White, Black 2, White 2 and the
 * Gens 4-5 hacks. The trainer party format has no field for EVs, nature or (D/P/Pt) the ability, so they are written
 * into each member while the game builds the party, through the game's own functions:
 *
 *   Gen 4: the builder's BL to the trainer-party reader goes to pc_load (calls the reader, then picks this trainer's
 *          six members); its four BLs to Pokemon_InitWith go to pc_init: the personality the builder computed keeps its
 *          low byte (gender; HGSS: ability bit from the trainer data) and gets high bits that give the wanted nature
 *          (personality mod 25); D/P/Pt also get the natural ability slot in bit 0. Then Pokemon_InitWith, the six EVs
 *          (Pokemon_SetValue 13..18) and Pokemon_CalcLevelAndStats.
 *   Gen 5: the BL to TrainerData_ReadParty goes to pc_load; the four BLs to TrainerUtil_SetupPkm go to pc_setup: the
 *          game's SetupPkm (friendship, form, ability from the trainer data, nature from the PID), then the six EVs
 *          (PokeParty_SetParam 0x0D..0x12) and PokeParty_SetNature (which recalculates the stats).
 *
 * Values: LIVE takes the generated member's nature, natural ability slot and EV value (lg_glue_ds.c fills pc_ram.live
 * when it writes the team); POOL (and LIVE when the generator gave up) takes the baked team's values from pc_set, the
 * same rematch/out/<game>.json teams the trainer data was baked from (team = (trainer - first) mod N_TEAMS).
 * Only rematch trainers (the ranges in pc_rng) are touched; every other trainer is built exactly as retail.
 */
#include <stdint.h>
#include "pc_game.h"

struct pc_mem { uint8_t nat; uint8_t slot; uint8_t ev; uint8_t ok; };
struct pc_state {
    uint32_t tid;
    uint8_t k;
    uint8_t act;
    uint8_t live_n;
    uint8_t pad;
    struct pc_mem m[6];
    struct pc_mem live[6];
};
__attribute__((section(".text.zz_pcram"), aligned(4))) struct pc_state pc_ram;

typedef void (*load_fn)(uint32_t tid, void *buf);
#define game_load ((load_fn)PC_LOAD_ADDR)

void pc_note(int i, uint8_t nat, uint8_t slot, uint8_t ev) {
    if (i < 0 || i > 5) return;
    pc_ram.live[i].nat = nat;
    pc_ram.live[i].slot = slot;
    pc_ram.live[i].ev = ev;
    pc_ram.live[i].ok = 1;
    if (pc_ram.live_n < i + 1) pc_ram.live_n = (uint8_t)(i + 1);
}

static int lookup(uint32_t tid) {
    int i, j;
    for (i = 0; i < PC_NLEAD; i++) {
        if (tid >= pc_rng[i][0] && tid <= pc_rng[i][1]) {
            uint32_t t = tid - pc_rng[i][0];
            while (t >= PC_NTEAMS) t -= PC_NTEAMS;
            for (j = 0; j < 6; j++) {
                const uint8_t *e = pc_set[i][t][j];
                pc_ram.m[j].nat = (e[0] & 0x80) ? (uint8_t)(e[0] & 0x1F) : 0xFF;
                pc_ram.m[j].slot = (e[0] & 0x80) ? (uint8_t)((e[0] >> 5) & 3) : 0xFF;
                pc_ram.m[j].ev = e[1];
                pc_ram.m[j].ok = 1;
            }
            return 1;
        }
    }
    return 0;
}

void pc_load(uint32_t tid, void *buf) {
    struct pc_state *s = &pc_ram;
    int i;
    s->live_n = 0;
    for (i = 0; i < 6; i++) s->live[i].ok = 0;
    s->act = 0;
    s->k = 0;
    s->tid = tid;
    game_load(tid, buf);
    if (!lookup(tid)) return;
    for (i = 0; i < 6; i++)
        if (s->live[i].ok) s->m[i] = s->live[i];
    s->act = 1;
}

static struct pc_mem *next_mem(void) {
    struct pc_state *s = &pc_ram;
    if (!s->act || s->k >= 6) return 0;
    return &s->m[s->k++];
}

#if PC_FMT == 5
typedef void (*setup_fn)(uint32_t tid, void *pkm, uint32_t form, uint32_t ga);
typedef void (*setp_fn)(void *pkm, uint32_t param, uint32_t value);
typedef void (*nat_fn)(void *pkm, uint32_t nature);
typedef void (*calc_fn)(void *pkm);
#define game_setup ((setup_fn)PC_SETUP_ADDR)
#define game_setparam ((setp_fn)PC_SETPARAM_ADDR)
#define game_setnature ((nat_fn)PC_SETNAT_ADDR)
#define game_recalc ((calc_fn)PC_RECALC_ADDR)

void pc_setup(uint32_t tid, void *pkm, uint32_t form, uint32_t ga) {
    struct pc_mem *m;
    uint32_t p;
    game_setup(tid, pkm, form, ga);
    if (tid != pc_ram.tid) return;
    m = next_mem();
    if (!m) return;
    if (m->ev)
        for (p = 0x0D; p <= 0x12; p++) game_setparam(pkm, p, m->ev);
    if (m->nat < 25) game_setnature(pkm, m->nat);
    else if (m->ev) game_recalc(pkm);
}
#else
typedef void (*init_fn)(void *mon, int sp, int lv, int iv, int fixed, uint32_t pid, int ott, uint32_t ot);
typedef void (*setv_fn)(void *mon, int param, const void *v);
typedef void (*calc_fn)(void *mon);
#define game_init ((init_fn)PC_INIT_ADDR)
#define game_setvalue ((setv_fn)PC_SETV_ADDR)
#define game_calc ((calc_fn)PC_CALC_ADDR)

static uint32_t mod25(uint32_t x) {
    uint32_t d = 25u << 26;
    int i;
    for (i = 0; i < 27; i++) {
        if (x >= d) x -= d;
        d >>= 1;
    }
    return x;
}

uint32_t pc_pid(uint32_t pid, uint8_t nat, uint8_t slot) {
    uint32_t lo = pid & 0xFF, hi = pid >> 8, h0, need;
#if PC_FMT != 3
    if (slot <= 2) lo = (lo & ~1u) | (slot ? 1u : 0u);
#else
    (void)slot;
#endif
    if (nat > 24) return (hi << 8) | lo;
    need = mod25(nat + 25 - mod25(lo));
    h0 = mod25(need * 21);
    hi = hi - mod25(hi) + h0;
    if (hi > 0xFFFFFFu) hi -= 25;
    return (hi << 8) | lo;
}

void pc_init(void *mon, int sp, int lv, int iv, int fixed, uint32_t pid, int ott, uint32_t ot) {
    struct pc_mem *m = next_mem();
    int p;
    uint32_t ev;
    if (m) pid = pc_pid(pid, m->nat, m->slot);
    game_init(mon, sp, lv, iv, fixed, pid, ott, ot);
    if (!m || !m->ev) return;
    ev = m->ev;
    for (p = 13; p <= 18; p++) game_setvalue(mon, p, &ev);
    game_calc(mon);
}
#endif
