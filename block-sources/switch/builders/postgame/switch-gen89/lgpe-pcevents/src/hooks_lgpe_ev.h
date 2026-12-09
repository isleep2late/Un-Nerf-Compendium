#ifndef EV_HOST
#define is2l_hook is2l_hook_base
#include HOOKS_BASE
#undef is2l_hook

__asm__(
    ".text\n"
    ".balign 8\n"
    "ev_tab:\n"
    "  .incbin \"" EV_TABLE_PATH "\"\n"
    ".balign 4\n");

extern const u8 ev_tab[] __attribute__((visibility("hidden")));
#endif

#ifndef EV_HOST
__asm__(
    ".text\n"
    "ev_pos:\n"
    "  .byte 0,1,2,3, 0,1,3,2, 0,2,1,3, 0,3,1,2, 0,2,3,1, 0,3,2,1, 1,0,2,3, 1,0,3,2, 2,0,1,3, 3,0,1,2, 2,0,3,1, 3,0,2,1, 1,2,0,3, 1,3,0,2, 2,1,0,3, 3,1,0,2, 2,3,0,1, 3,2,0,1, 1,2,3,0, 1,3,2,0, 2,1,3,0, 3,1,2,0, 2,3,1,0, 3,2,1,0, 0,1,2,3, 0,1,3,2, 0,2,1,3, 0,3,1,2, 0,2,3,1, 0,3,2,1, 1,0,2,3, 1,0,3,2\n"
    "ev_inv:\n"
    "  .byte 0,1,2,4,3,5,6,7,12,18,13,19,8,10,14,20,16,22,9,11,15,21,17,23,0,1,2,4,3,5,6,7\n"
    ".balign 4\n");
extern const u8 ev_pos[] __attribute__((visibility("hidden")));
extern const u8 ev_inv[] __attribute__((visibility("hidden")));
#else
static const u8 ev_pos[] = { 0,1,2,3, 0,1,3,2, 0,2,1,3, 0,3,1,2, 0,2,3,1, 0,3,2,1, 1,0,2,3, 1,0,3,2, 2,0,1,3, 3,0,1,2, 2,0,3,1, 3,0,2,1, 1,2,0,3, 1,3,0,2, 2,1,0,3, 3,1,0,2, 2,3,0,1, 3,2,0,1, 1,2,3,0, 1,3,2,0, 2,1,3,0, 3,1,2,0, 2,3,1,0, 3,2,1,0, 0,1,2,3, 0,1,3,2, 0,2,1,3, 0,3,1,2, 0,2,3,1, 0,3,2,1, 1,0,2,3, 1,0,3,2 };
static const u8 ev_inv[] = { 0,1,2,4,3,5,6,7,12,18,13,19,8,10,14,20,16,22,9,11,15,21,17,23,0,1,2,4,3,5,6,7 };
#endif

#define EV_REC 0x1A0
#define EV_PK 0x104
#define EV_ST 0xE8
#define EV_BITS 24

static void ev_crypt(u8 *d, u32 n, u32 seed) {
    u32 i;
    for (i = 0; i + 1 < n; i += 2) {
        seed = seed * 0x41C64E6Du + 0x6073u;
        d[i] ^= (u8)(seed >> 16);
        d[i + 1] ^= (u8)(seed >> 24);
    }
}

static void ev_shuffle(const u8 *in, u8 *out, u32 sv) {
    u32 b, k;
    for (k = 0; k < 8; k++) out[k] = in[k];
    for (b = 0; b < 4; b++) {
        const u8 *s = in + 8 + 0x38 * ev_pos[sv * 4 + b];
        u8 *t = out + 8 + 0x38 * b;
        for (k = 0; k < 0x38; k++) t[k] = s[k];
    }
    for (k = EV_ST; k < EV_PK; k++) out[k] = in[k];
}

static u32 ev_sum(const u8 *d) {
    u32 k, s = 0;
    for (k = 8; k < EV_ST; k += 2) s += le16(d + k);
    return s & 0xFFFF;
}

static void ev_encrypt(u8 *dec, u8 *enc) {
    u32 ec = le32(dec);
    w16(dec + 6, ev_sum(dec));
    ev_shuffle(dec, enc, ev_inv[(ec >> 13) & 31]);
    ev_crypt(enc + 8, EV_ST - 8, ec);
    ev_crypt(enc + EV_ST, EV_PK - EV_ST, ec);
}

static u32 ev_decrypt(const u8 *enc, u8 *dec) {
    u8 t[EV_PK];
    u32 ec = le32(enc), k;
    for (k = 0; k < EV_PK; k++) t[k] = enc[k];
    ev_crypt(t + 8, EV_ST - 8, ec);
    ev_crypt(t + EV_ST, EV_PK - EV_ST, ec);
    ev_shuffle(t, dec, (ec >> 13) & 31);
    return le16(dec + 8) != 0 && le16(dec + 6) == ev_sum(dec);
}

static void ev_name(u8 *dst, const u8 *src) {
    u32 k;
    for (k = 0; k < 26; k++) dst[k] = 0;
    for (k = 0; k < 12; k++) {
        if (!(src[2 * k] | src[2 * k + 1])) break;
        dst[2 * k] = src[2 * k]; dst[2 * k + 1] = src[2 * k + 1];
    }
}

static void ev_build(const u8 *rec, u8 *pk, const u8 *name, u32 id32, u32 gender) {
    u32 flags = le16(rec), k;
    for (k = 0; k < EV_PK; k++) pk[k] = rec[8 + k];
    if (flags & 1) {
        u32 mode = (flags >> 4) & 7, pid = le32(pk + 0x18), x = (id32 & 0xFFFF) ^ (id32 >> 16);
        ev_name(pk + 0xB0, name);
        w32(pk + 0x0C, id32);
        pk[0xDD] = (u8)((pk[0xDD] & 0x7F) | ((gender & 1) << 7));
        if (mode == 0) {
            if (((pid >> 16) ^ (pid & 0xFFFF) ^ x) < 16) pid ^= 0x10000000u;
        } else if (mode == 2) {
            u32 lo = pid & 0xFFFF;
            pid = ((x ^ lo) << 16) | lo;
        }
        w32(pk + 0x18, pid);
    } else {
        ev_name(pk + 0x78, name);
        pk[0x92] = (u8)(gender & 1);
        pk[0x93] = 1;
    }
}

#ifndef EV_HOST
static u32 ev_count(void) { u32 n = le32(ev_tab + 8); return n > EV_BITS ? EV_BITS : n; }

static u8 *ev_cp(u8 *stor, u32 i) { return (u8 *)ld64((u64)(stor + EV_SLOTS + 8 * i)); }

static void ev_dex(u8 *zd, const u8 *rec) {
    u32 n = le16(rec + 0x110), k, off;
    if (n > 36) return;
    for (k = 0; k < n; k++) {
        off = le16(rec + 0x112 + 4 * k);
        if (off < EV_ZUKAN_SIZE) zd[off] |= rec[0x114 + 4 * k];
    }
}

static u32 ev_give(u8 *mainb) {
    u8 raw[EV_PK], me[EV_PK], pk[EV_PK], enc[EV_PK];
    u8 *gm, *gd, *cont, *work, *stor, *hdr, *cp, *dst, *zk;
    u32 n = ev_count(), got, left = 0, cnt, s, r, i, k, plain;
    u64 g = ld64((u64)(mainb + EV_GOT));
    if (!g) return 0;
    gm = (u8 *)ld64(g);
    if (!gm) return 0;
    gd = (u8 *)ld64((u64)(gm + EV_GD));
    if (!gd) return 0;
    cont = (u8 *)ld64((u64)(gd + EV_CONT));
    if (!cont) return 0;
    work = (u8 *)ld64((u64)(cont + EV_WORKOBJ));
    stor = (u8 *)ld64((u64)(cont + EV_STOROBJ));
    if (!work || !stor) return 0;
    hdr = (u8 *)ld64((u64)(stor + EV_HDR));
    if (!hdr) return 0;
    cnt = le16(hdr + 0x62);
    if (cnt >= 1000) return 3;
    got = ((u32 (*)(u8 *, u64))(mainb + EV_GETWORK))(work, EV_WORKHASH);
    for (i = 0; i < n; i++) if (!((got >> i) & 1)) left++;
    if (!left) return 0;
    s = le16(hdr + 0x60);
    if (s >= cnt) s = le16(hdr + 0x54);
    if (s >= cnt) return 0;
    cp = ev_cp(stor, s);
    if (!cp) return 0;
    for (k = 0; k < EV_PK; k++) raw[k] = 0;
    ((void (*)(u8 *, u8 *))(mainb + EV_SER))(cp, raw);
    plain = 0;
    if (!ev_decrypt(raw, me)) {
        for (k = 0; k < EV_PK; k++) me[k] = raw[k];
        if (!le16(me + 8) || le16(me + 6) != ev_sum(me)) return 0;
        plain = 1;
    }
    dst = ev_cp(stor, cnt);
    if (!dst) return 0;
    r = game_seed(mainb) % left;
    for (i = 0; i < n; i++) {
        if ((got >> i) & 1) continue;
        if (!r) break;
        r--;
    }
    if (i >= n) return 0;
    ev_build(ev_tab + 16 + EV_REC * i, pk, me + 0xB0, le32(me + 0x0C), me[0xDD] >> 7);
    ev_encrypt(pk, enc);
    ((void (*)(u8 *, u8 *))(mainb + EV_DESER))(dst, plain ? pk : enc);
    w16(hdr + 0x62, cnt + 1);
    zk = (u8 *)ld64((u64)(cont + EV_ZUKANOBJ));
    if (zk) ev_dex(zk + EV_ZUKAN_DATA, ev_tab + 16 + EV_REC * i);
    ((void (*)(u8 *, u64, u32))(mainb + EV_SETWORK))(work, EV_WORKHASH, got | (1u << i));
    return 1;
}

__attribute__((used)) static void is2l_hook(u32 i, u32 phase, u8 *mainb, u64 *args, u8 *self, u64 ret) {
    if (i != H_EVENT) { is2l_hook_base(i, phase, mainb, args, self, ret); return; }
    if (phase == HOOK_POST) ev_give(mainb);
}
#endif
