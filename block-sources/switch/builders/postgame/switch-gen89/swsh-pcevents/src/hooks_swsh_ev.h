#ifndef EV_HOST
#define is2l_hook is2l_hook_base
#include HOOKS_BASE
#undef is2l_hook

__asm__(
    ".text\n"
    ".balign 8\n"
    "ev_works:\n"
    EV_WORKS_ASM
    "ev_perm:\n"
    "  .byte 0,1,2,3, 0,1,3,2, 0,2,1,3, 0,3,1,2, 0,2,3,1, 0,3,2,1, 1,0,2,3, 1,0,3,2\n"
    "  .byte 2,0,1,3, 3,0,1,2, 2,0,3,1, 3,0,2,1, 1,2,0,3, 1,3,0,2, 2,1,0,3, 3,1,0,2\n"
    "  .byte 2,3,0,1, 3,2,0,1, 1,2,3,0, 1,3,2,0, 2,1,3,0, 3,1,2,0, 2,3,1,0, 3,2,1,0\n"
    "  .byte 0,1,2,3, 0,1,3,2, 0,2,1,3, 0,3,1,2, 0,2,3,1, 0,3,2,1, 1,0,2,3, 1,0,3,2\n"
    "ev_inv:\n"
    "  .byte 0,1,2,4,3,5,6,7,12,18,13,19,8,10,14,20,16,22,9,11,15,21,17,23,0,1,2,4,3,5,6,7\n"
    ".balign 8\n"
    "ev_tab:\n"
    "  .incbin \"" EV_TABLE_PATH "\"\n"
    ".balign 4\n");

extern const u64 ev_works[] __attribute__((visibility("hidden")));
extern const u8 ev_perm[] __attribute__((visibility("hidden")));
extern const u8 ev_inv[] __attribute__((visibility("hidden")));
extern const u8 ev_tab[] __attribute__((visibility("hidden")));
#endif

#define EV_ID 0x7E57
#define EV_BITS 24
#define EV_REC 0x160
#define EV_PK 0x158
#define EV_STORED 0x148

typedef struct { u32 magic, pend, res, last_sp, last_box, gifts; } EvState;

static void ev_crypt(u8 *d, u32 n, u32 seed) {
    u32 i;
    for (i = 0; i + 1 < n; i += 2) {
        seed = seed * 0x41C64E6Du + 0x6073u;
        d[i] ^= (u8)(seed >> 16);
        d[i + 1] ^= (u8)(seed >> 24);
    }
}

static void ev_shuffle(const u8 *in, u8 *out, u32 row) {
    u32 b, k;
    for (k = 0; k < 8; k++) out[k] = in[k];
    for (b = 0; b < 4; b++) {
        const u8 *s = in + 8 + 0x50 * ev_perm[row * 4 + b];
        u8 *t = out + 8 + 0x50 * b;
        for (k = 0; k < 0x50; k++) t[k] = s[k];
    }
    for (k = EV_STORED; k < EV_PK; k++) out[k] = in[k];
}

static void ev_encrypt(u8 *dec, u8 *enc) {
    u32 ec = le32(dec), sv = (ec >> 13) & 31, sum = 0, k;
    for (k = 8; k < EV_STORED; k += 2) sum += le16(dec + k);
    w16(dec + 6, sum & 0xFFFF);
    ev_shuffle(dec, enc, ev_inv[sv]);
    ev_crypt(enc + 8, 0x140, ec);
    ev_crypt(enc + EV_STORED, 0x10, ec);
}

static u32 ev_slot_species(const u8 *enc) {
    u8 t[EV_PK], d[EV_PK];
    u32 ec = le32(enc), k, any = 0;
    for (k = 0; k < EV_PK; k++) { t[k] = enc[k]; any |= enc[k]; }
    if (!any) return 0;
    ev_crypt(t + 8, 0x140, ec);
    ev_shuffle(t, d, (ec >> 13) & 31);
    return le16(d + 8);
}

static void ev_name(u8 *dst, const u8 *src) {
    u32 k;
    for (k = 0; k < 26; k++) dst[k] = 0;
    for (k = 0; k < 12; k++) {
        if (!(src[2 * k] | src[2 * k + 1])) break;
        dst[2 * k] = src[2 * k]; dst[2 * k + 1] = src[2 * k + 1];
    }
}

static void ev_build(const u8 *rec, u8 *pk, const u8 *name, u32 id32, u32 gender, u32 lang, u32 ec, u32 pid) {
    u32 flags = le16(rec), mode = (flags >> 4) & 7, k, x;
    for (k = 0; k < EV_PK; k++) pk[k] = rec[8 + k];
    if (flags & 1) {
        ev_name(pk + 0xF8, name);
        w32(pk + 0x0C, id32);
        pk[0x125] = (u8)((pk[0x125] & 0x7F) | ((gender & 1) << 7));
    } else {
        ev_name(pk + 0xA8, name);
        pk[0xC2] = (u8)(gender & 1);
        pk[0xC3] = (u8)lang;
    }
    if (flags & 2) w32(pk, ec);
    x = le16(pk + 0x0C) ^ le16(pk + 0x0E);
    if (mode == 0) {
        if (((pid >> 16) ^ (pid & 0xFFFF) ^ x) < 16) pid ^= 0x10000000u;
        w32(pk + 0x1C, pid);
    } else if (mode == 1) {
        w32(pk + 0x1C, pid);
    } else if (mode == 2 || mode == 3) {
        u32 lo = le16(pk + 0x1C);
        w32(pk + 0x1C, ((x ^ lo ^ (mode == 2 ? 1u : 0u)) << 16) | lo);
    }
}

#ifndef EV_HOST
static u32 ev_wget(u8 *mainb, u64 h) {
    u64 p[3];
    p[0] = 8; p[1] = h; p[2] = 0;
    return (u32)((u64 (*)(u64, u64 *))(mainb + EV_WORKGET))(0, p);
}
static void ev_wset(u8 *mainb, u64 h, u32 v) {
    u64 p[3];
    p[0] = 16; p[1] = h; p[2] = v;
    ((u64 (*)(u64, u64 *))(mainb + EV_WORKSET))(0, p);
}
static u32 ev_count(void) { u32 n = le32(ev_tab + 8); return n > EV_BITS * EV_NWORKS ? EV_BITS * EV_NWORKS : n; }
static u32 ev_got(u8 *mainb, u32 i) { return (ev_wget(mainb, ev_works[i / EV_BITS]) >> (i % EV_BITS)) & 1; }
static u32 ev_left(u8 *mainb) {
    u32 n = ev_count(), i, c = 0, w = 0;
    for (i = 0; i < n; i++) {
        if (i % EV_BITS == 0) w = ev_wget(mainb, ev_works[i / EV_BITS]);
        if (!((w >> (i % EV_BITS)) & 1)) c++;
    }
    return c;
}
static u8 *ev_party(u8 *mainb) {
    u64 p = ld64((u64)(mainb + EV_GOT_PARTY));
    if (p) p = ld64(p);
    if (p) p = ld64(p + EV_PARTY_A);
    if (p) p = ld64(p + EV_PARTY_B);
    return (u8 *)p;
}
static u8 *ev_save(u8 *mainb, u32 off) {
    u64 p = ld64((u64)(mainb + EV_GOT_SAVE));
    if (p) p = ld64(p);
    if (p) p = ld64(p + off);
    return (u8 *)p;
}
static u8 *ev_member(u8 *party, u32 i) {
    u64 vt = ld64((u64)party);
    return ((u8 *(*)(u8 *, u32))ld64(vt + 0x50))(party, i);
}
static u8 *ev_box_slot(u8 *mainb) {
    u8 *box = ev_save(mainb, EV_SAVE_BOX), *lay;
    u32 trays, t, s;
    if (!box) return 0;
    lay = (u8 *)ld64((u64)(box + EV_BOX_LAYOUT));
    if (!lay) return 0;
    trays = lay[EV_BOX_TRAYS];
    if (trays > 31) trays = 31;
    for (t = 0; t < trays; t++)
        for (s = 0; s < 30; s++) {
            u8 *p = box + 0x60 + t * 0x2850u + s * 0x158u;
            if (!ev_slot_species(p)) return p;
        }
    return 0;
}
static u32 ev_give(u8 *mainb, EvState *e) {
    u8 pk[EV_PK], enc[EV_PK];
    u8 *party = ev_party(mainb), *ms = ev_save(mainb, EV_SAVE_STATUS), *slot = 0, *m0, *mn;
    const u8 *rec;
    u32 n = ev_count(), left = ev_left(mainb), cnt, r, i, k;
    if (!left || !party || !ms) return 0;
    cnt = party[0x88];
    if (cnt >= 6) {
        slot = ev_box_slot(mainb);
        if (!slot) return 3;
    }
    r = game_seed(mainb) % left;
    for (i = 0; i < n; i++) {
        if (ev_got(mainb, i)) continue;
        if (!r) break;
        r--;
    }
    if (i >= n) return 0;
    rec = ev_tab + 16 + EV_REC * i;
    ev_build(rec, pk, ms + 0x110, *(u32 *)(ms + 0x100), ms[0x105], ms[0x107], game_seed(mainb), game_seed(mainb));
    ev_encrypt(pk, enc);
    if (slot) {
        for (k = 0; k < EV_PK; k++) slot[k] = enc[k];
    } else {
        m0 = ev_member(party, 0);
        if (!m0) return 0;
        if (!(((u32 (*)(u8 *, u8 *))(mainb + EV_PARTY_ADD))(party, m0) & 1)) return 0;
        mn = ev_member(party, cnt);
        if (!mn) return 0;
        ((void (*)(u64, u8 *))(mainb + EV_DESER))(ld64((u64)(mn + 0x98)), enc);
    }
    ev_wset(mainb, ev_works[i / EV_BITS], ev_wget(mainb, ev_works[i / EV_BITS]) | (1u << (i % EV_BITS)));
    e->last_sp = le16(rec + 2);
    e->last_box = slot ? 1 : 0;
    e->gifts++;
    return slot ? 2 : 1;
}

__attribute__((used)) static void is2l_hook(u32 i, u32 phase, u8 *mainb, u64 *args, u8 *self, u64 ret) {
    EvState *e;
    if (i != H_EVENT) { is2l_hook_base(i, phase, mainb, args, self, ret); return; }
    e = (EvState *)(self + DATA_OFF + EV_STATE_OFF);
    if (phase == HOOK_PRE) {
        u32 op;
        e->pend = 0;
        if ((args[1] & 0xFFFF) != EV_ID) return;
        op = (u32)(args[2] & 0xFFFF);
        e->pend = 1;
        if (op == 0) e->res = ev_left(mainb);
        else if (op == 1) e->res = ev_give(mainb, e);
        else if (op == 2) e->res = e->last_sp;
        else e->res = 0;
        return;
    }
    if (e->pend) { args[9] = e->res; e->pend = 0; }
}
_Static_assert(sizeof(State) + 0x200 <= EV_STATE_OFF, "state overlap");
#endif
