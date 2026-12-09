#define PE_SLOT 0x158
#define PE_BODY 0x148
#define PE_NSLOT 960
#define PE_NONE 0xFFFF
#define PE_FULL 0xFFFE
#define PE_ACK 0xFFFD
#define PE_READY 0xFFFC
#define PE_HDR 16
#define PE_ROW 8

typedef struct { u32 tid, sid, gender, lang, ok; u8 name[26]; u8 pad[2]; } PeMe;
typedef struct { u64 box; u32 given[8]; u32 mask[8]; u32 calls, last, scans, src; } PeState;

#ifdef PE_TABLES_EXTERN
extern const u8 pe_bp[] __attribute__((visibility("hidden")));
extern const u8 pe_bpinv[] __attribute__((visibility("hidden")));
#else
static const u8 pe_bp[128] = {
    0, 1, 2, 3, 0, 1, 3, 2, 0, 2, 1, 3, 0, 3, 1, 2, 0, 2, 3, 1, 0, 3, 2, 1, 1, 0, 2, 3, 1, 0, 3, 2,
    2, 0, 1, 3, 3, 0, 1, 2, 2, 0, 3, 1, 3, 0, 2, 1, 1, 2, 0, 3, 1, 3, 0, 2, 2, 1, 0, 3, 3, 1, 0, 2,
    2, 3, 0, 1, 3, 2, 0, 1, 1, 2, 3, 0, 1, 3, 2, 0, 2, 1, 3, 0, 3, 1, 2, 0, 2, 3, 1, 0, 3, 2, 1, 0,
    0, 1, 2, 3, 0, 1, 3, 2, 0, 2, 1, 3, 0, 3, 1, 2, 0, 2, 3, 1, 0, 3, 2, 1, 1, 0, 2, 3, 1, 0, 3, 2 };
static const u8 pe_bpinv[32] = { 0, 1, 2, 4, 3, 5, 6, 7, 12, 18, 13, 19, 8, 10, 14, 20, 16, 22, 9, 11, 15, 21, 17, 23,
    0, 1, 2, 4, 3, 5, 6, 7 };
#endif

static u32 pe_r16(const u8 *p) { return (u32)p[0] | ((u32)p[1] << 8); }
static u32 pe_r32(const u8 *p) { return pe_r16(p) | (pe_r16(p + 2) << 16); }
static void pe_w16(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); }
static void pe_w32(u8 *p, u32 v) { pe_w16(p, v); pe_w16(p + 2, v >> 16); }

static void pe_crypt(u8 *p, u32 n, u32 seed) {
    u32 i;
    for (i = 0; i < n; i += 2) {
        seed = seed * 0x41C64E6Du + 0x6073u;
        p[i] ^= (u8)(seed >> 16);
        p[i + 1] ^= (u8)(seed >> 24);
    }
}
static void pe_shuffle(u8 *d, u32 sv) {
    u8 t[0x140];
    u32 b, i;
    for (i = 0; i < 0x140; i++) t[i] = d[8 + i];
    for (b = 0; b < 4; b++) {
        const u8 *s = t + 0x50 * pe_bp[sv * 4 + b];
        for (i = 0; i < 0x50; i++) d[8 + 0x50 * b + i] = s[i];
    }
}
static void pe_decrypt(u8 *d) {
    u32 pv = pe_r32(d);
    pe_crypt(d + 8, 0x140, pv);
    pe_crypt(d + PE_BODY, PE_SLOT - PE_BODY, pv);
    pe_shuffle(d, (pv >> 13) & 31);
}
static void pe_encrypt(u8 *d) {
    u32 pv = pe_r32(d);
    pe_shuffle(d, pe_bpinv[(pv >> 13) & 31]);
    pe_crypt(d + 8, 0x140, pv);
    pe_crypt(d + PE_BODY, PE_SLOT - PE_BODY, pv);
}
static u32 pe_sum(const u8 *d) {
    u32 i, s = 0;
    for (i = 8; i < PE_BODY; i += 2) s += pe_r16(d + i);
    return s & 0xFFFF;
}
static int pe_open(const u8 *enc, u8 *out) {
    u32 i;
    for (i = 0; i < PE_SLOT; i++) out[i] = enc[i];
    pe_decrypt(out);
    return pe_r16(out + 4) == 0 && pe_sum(out) == pe_r16(out + 6);
}
static int pe_box_ok(const u8 *box) {
    u8 t[PE_SLOT];
    u32 s;
    for (s = 0; s < PE_NSLOT; s++) if (!pe_open(box + PE_SLOT * s, t)) return 0;
    return 1;
}
static u8 *pe_box_from_hit(u8 *hit, u64 lo, u64 hi, u64 *next) {
    u8 t[PE_SLOT];
    u8 *p = hit, *e = hit;
    u32 n = 0;
    while (n < PE_NSLOT && (u64)e + PE_SLOT <= hi && pe_open(e, t)) { e += PE_SLOT; n++; }
    *next = (u64)e;
    while (n < PE_NSLOT && (u64)p >= lo + PE_SLOT && pe_open(p - PE_SLOT, t)) { p -= PE_SLOT; n++; }
    if (n != PE_NSLOT) return 0;
    if ((u64)p >= lo + PE_SLOT && pe_open(p - PE_SLOT, t)) return 0;
    return p;
}
static int pe_me_from_box(const u8 *box, u32 version, PeMe *me) {
    u8 t[PE_SLOT];
    u32 s, i;
    for (s = 0; s < PE_NSLOT; s++) {
        const u8 *e = box + PE_SLOT * s;
        if (pe_r32(e) == 0 && pe_r16(e + 6) == 0) continue;
        if (!pe_open(e, t) || pe_r16(t + 8) == 0) continue;
        if (t[0xC4] != 0 || t[0xA8] != 0 || t[0xA9] != 0 || t[0xCE] != version) continue;
        if (pe_r16(t + 0xF8) == 0) continue;
        me->tid = pe_r16(t + 0xC); me->sid = pe_r16(t + 0xE); me->gender = t[0x125] >> 7; me->lang = t[0xD5];
        for (i = 0; i < 26; i++) me->name[i] = t[0xF8 + i];
        me->ok = 2;
        return 1;
    }
    return 0;
}
static int pe_me_from_status(const u8 *m, u32 version, PeMe *me) {
    u32 i, n = 0;
    if (m[4] != version || m[5] > 1 || m[7] == 0 || m[7] > 10 || m[7] == 6) return 0;
    while (n < 13 && pe_r16(m + 0x10 + 2 * n) != 0) n++;
    if (n == 0 || n > 12) return 0;
    me->tid = pe_r16(m); me->sid = pe_r16(m + 2); me->gender = m[5]; me->lang = m[7];
    for (i = 0; i < 26; i++) me->name[i] = i < 2 * n ? m[0x10 + i] : 0;
    me->ok = 1;
    return 1;
}
static u32 pe_have(const PeState *ps, const u8 *tab, const u8 *box, u32 *have) {
    u32 n = pe_r16(tab + 4), esz = pe_r16(tab + 6), s, c, left = 0;
    for (c = 0; c < 8; c++) have[c] = ps->given[c] | ps->mask[c];
    for (s = 0; s < PE_NSLOT; s++) {
        u32 ec = pe_r32(box + PE_SLOT * s);
        if (ec == 0) continue;
        for (c = 0; c < n; c++)
            if (pe_r32(tab + PE_HDR + esz * c + PE_ROW) == ec) { have[c >> 5] |= 1u << (c & 31); break; }
    }
    for (c = 0; c < n; c++) if (!(have[c >> 5] & (1u << (c & 31)))) left++;
    return left;
}
static u8 *pe_free_slot(u8 *box) {
    u8 t[PE_SLOT];
    u32 s;
    for (s = 0; s < PE_NSLOT; s++) {
        u8 *e = box + PE_SLOT * s;
        if (pe_r32(e) != 0 || pe_r16(e + 6) != 0) continue;
        if (pe_open(e, t) && pe_r16(t + 8) == 0) return e;
    }
    return 0;
}
static u32 pe_query(const PeState *ps, const u8 *tab, u8 *box) {
    u32 have[8];
    if (pe_have(ps, tab, box, have) == 0) return PE_NONE;
    return pe_free_slot(box) ? PE_READY : PE_FULL;
}
static u32 pe_deliver(PeState *ps, const u8 *tab, u8 *box, const PeMe *me, u32 seed) {
    u32 have[8], n = pe_r16(tab + 4), esz = pe_r16(tab + 6), left, k, c, i, fl, pid, x;
    u8 t[PE_SLOT];
    const u8 *row;
    u8 *slot;
    left = pe_have(ps, tab, box, have);
    if (left == 0) return PE_NONE;
    slot = pe_free_slot(box);
    if (!slot) return PE_FULL;
    k = seed % left;
    for (c = 0; c < n; c++) {
        if (have[c >> 5] & (1u << (c & 31))) continue;
        if (k == 0) break;
        k--;
    }
    if (c >= n) return PE_NONE;
    row = tab + PE_HDR + esz * c;
    fl = row[0];
    for (i = 0; i < PE_SLOT; i++) t[i] = row[PE_ROW + i];
    if (fl & 1) {
        pe_w16(t + 0xC, me->tid);
        pe_w16(t + 0xE, me->sid);
        t[0x125] = (u8)((t[0x125] & 0x7F) | (me->gender << 7));
        pid = pe_r32(t + 0x1C);
        if (fl & 8)
            pid = ((me->tid ^ me->sid ^ (pid & 0xFFFF) ^ pe_r16(row + 2)) << 16) | (pid & 0xFFFF);
        else if (fl & 16) {
            x = me->tid ^ me->sid ^ (pid >> 16) ^ (pid & 0xFFFF);
            if (x < 16) pid ^= 0x10000000u;
        }
        pe_w32(t + 0x1C, pid);
    }
    if (fl & 2) for (i = 0; i < 26; i++) t[0xF8 + i] = me->name[i];
    if (fl & 4) {
        for (i = 0; i < 26; i++) t[0xA8 + i] = me->name[i];
        t[0xC2] = (u8)me->gender;
        t[0xC3] = (u8)me->lang;
    }
    pe_w16(t + 4, 0);
    pe_w16(t + 6, pe_sum(t));
    pe_encrypt(t);
    for (i = 0; i < PE_SLOT; i++) slot[i] = t[i];
    ps->given[c >> 5] |= 1u << (c & 31);
    ps->last = c;
    return c;
}
