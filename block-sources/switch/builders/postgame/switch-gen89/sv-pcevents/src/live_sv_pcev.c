#pragma GCC visibility push(hidden)
#include "livegen.c"
#pragma GCC visibility pop
typedef unsigned long long u64;
typedef long long s64;
#include CFG

#include "pcev_core.h"

#define HOOK_PRE 0
#define HOOK_POST 1

typedef struct {
    u32 magic, calls, last_seed, last_n;
    u32 builds, hits, scans, scan_fail;
    u64 last_key, last_tick;
    u64 win_lo, win_hi;
    u8 req[LG_REQ_SIZE];
    u32 rec_off;
    u8 out[LG_OUT_SIZE];
    u8 fnode[0x40];
    PeState pe;
#if defined(GAME_SV)
    u64 car[SV_NCAR];
#else
    u8 rec[REC_SIZE];
#endif
} State;

__asm__(
    ".text\n"
    ".balign 16\n"
    ".globl is2l_dispatch\n"
    ".hidden is2l_dispatch\n"
    "is2l_dispatch:\n"
    "  sub sp, sp, #0x90\n"
    "  stp x29, x30, [sp]\n"
    "  mov x29, sp\n"
    "  stp x19, x20, [sp, #0x10]\n"
    "  stp x21, x22, [sp, #0x20]\n"
    "  ldp x9, x10, [sp, #0x90]\n"
    "  stp x9, x10, [sp, #0x30]\n"
    "  stp x2, x3, [sp, #0x40]\n"
    "  stp x4, x5, [sp, #0x50]\n"
    "  stp x6, x7, [sp, #0x60]\n"
    "  str x8, [sp, #0x70]\n"
    "  mov x19, x0\n"
    "  mov w20, w17\n"
    "  adr x21, is2l_dispatch\n"
    "  sub x21, x21, #" DISPATCH_OFF_S "\n"
    "  mov w0, w20\n"
    "  mov w1, #0\n"
    "  mov x2, x19\n"
    "  add x3, sp, #0x30\n"
    "  mov x4, x21\n"
    "  mov x5, #0\n"
    "  bl is2l_hook\n"
    "  adr x9, is2l_ftab\n"
    "  ldr w9, [x9, w20, uxtw #2]\n"
    "  add x16, x19, x9\n"
    "  ldp x0, x1, [sp, #0x30]\n"
    "  ldp x2, x3, [sp, #0x40]\n"
    "  ldp x4, x5, [sp, #0x50]\n"
    "  ldp x6, x7, [sp, #0x60]\n"
    "  ldr x8, [sp, #0x70]\n"
    "  blr x16\n"
    "  stp x0, x1, [sp, #0x78]\n"
    "  mov x5, x0\n"
    "  mov w0, w20\n"
    "  mov w1, #1\n"
    "  mov x2, x19\n"
    "  add x3, sp, #0x30\n"
    "  mov x4, x21\n"
    "  bl is2l_hook\n"
    "  ldr x1, [sp, #0x80]\n"
    "  ldp x19, x20, [sp, #0x10]\n"
    "  ldp x21, x22, [sp, #0x20]\n"
    "  ldp x29, x30, [sp]\n"
    "  add sp, sp, #0xa0\n"
    "  ret\n"
    ".balign 4\n"
    "is2l_ftab:\n"
    FTAB_ASM
    GAME_ASM
    ".balign 4\n"
    "pe_bp:\n"
    PE_BP_ASM
    "pe_bpinv:\n"
    PE_BPINV_ASM
    ".balign 16\n"
    "pe_tab:\n"
    "  .incbin \"" PE_TABLE_PATH "\"\n"
    ".balign 16\n"
    "lg_tab:\n"
    "  .incbin \"" TABLE_PATH "\"\n"
    ".balign 4\n");

extern const u8 lg_tab[] __attribute__((visibility("hidden")));
extern const u8 pe_tab[] __attribute__((visibility("hidden")));

static u16 le16(const u8 *p) { return (u16)(p[0] | (p[1] << 8)); }
static u32 le32(const u8 *p) { return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24); }
static u64 le64(const u8 *p) { return (u64)le32(p) | ((u64)le32(p + 4) << 32); }
static void w16(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); }
static void w32(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); p[2] = (u8)(v >> 16); p[3] = (u8)(v >> 24); }
static void cpy(u8 *d, const u8 *s, u32 n) { u32 i; for (i = 0; i < n; i++) d[i] = s[i]; }
static u64 tick(void) { u64 c; __asm__ volatile("mrs %0, cntvct_el0" : "=r"(c)); return c; }

static void req_init(u8 *q, u8 mode, u8 theme, u8 size, u8 flags) {
    u32 i;
    for (i = 0; i < LG_REQ_SIZE; i++) q[i] = 0;
    q[LG_RQ_MODE] = mode; q[LG_RQ_THEME] = theme; q[LG_RQ_PARTNER] = 0xFF; q[LG_RQ_SIZE] = size; q[LG_RQ_FLAGS] = flags;
}
static int run(State *s, u32 seed) {
    int n;
    if (!seed) seed = (u32)(tick() ^ (tick() >> 32));
    w32(s->req + LG_RQ_SEED, seed);
    s->last_seed = seed;
    n = lg_generate(lg_tab, s->req, s->out, 0, 0);
    s->last_n = (u32)n;
    return n;
}

static u8 *fb_field(u8 *t, u32 idx) {
    u8 *vt = t - (s64)(int)le32(t);
    u32 vl = le16(vt), vo = 4 + 2 * idx;
    if (vo + 2 > vl) return 0;
    vo = le16(vt + vo);
    return vo ? t + vo : 0;
}
static u8 *fb_deref(u8 *p) { return p ? p + le32(p) : 0; }
static u8 *fb_sub(u8 *t, u32 idx) { return fb_deref(fb_field(t, idx)); }

#if defined(GAME_PLA)

extern const u8 rv_hash[] __attribute__((visibility("hidden")));

static int rv_find(u64 k) {
    int lo = 0, hi = RV_N - 1;
    while (lo <= hi) {
        int mid = (lo + hi) >> 1;
        u64 v = le64(rv_hash + 8 * mid);
        if (v == k) return mid;
        if (v < k) lo = mid + 1; else hi = mid - 1;
    }
    return -1;
}

#define EP_N 39
__asm__(".text\nep_kind:\n  .byte 0,0,0,0,0,0,0,0,0,1,1,1,0,2,2,2,0,1,0,1,0,1,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0\n.balign 4\n");
extern const u8 ep_kind[] __attribute__((visibility("hidden")));
enum { EP_SPECIES = 0, EP_FORM = 1, EP_GENDER = 2, EP_LEVEL = 4, EP_NATURE = 6, EP_MOVE1 = 18, EP_IV = 26, EP_NPIV = 32, EP_GV = 33 };

typedef struct { u8 *b; u32 n, cap; } Fb;
static u32 fb_al(Fb *f) { while (f->n & 3) f->b[f->n++] = 0; return f->n; }
static u32 fb_str(Fb *f, u8 *src) {
    u32 len = src ? le32(src) : 0, at;
    if (len > 255) len = 255;
    at = fb_al(f);
    if (at + 4 + len + 1 > f->cap) return 0;
    w32(f->b + at, len);
    if (len) cpy(f->b + at + 4, src + 4, len);
    f->b[at + 4 + len] = 0;
    f->n = at + 4 + len + 1;
    return at;
}
static void fb_link(Fb *f, u32 slot, u32 target) { w32(f->b + slot, target - slot); }

static int pla_build(State *s, u8 *src, u32 seed) {
    Fb F = {s->rec, 0, REC_SIZE}, *f = &F;
    u8 *vec = fb_sub(src, 3), *p;
    u32 cnt, i, k, vt_ee, vt_ep, ee, slot_vec, vecpos, eps[6], slot_s[6][3];
    int n;
    if (!vec) return 0;
    cnt = le32(vec);
    if (cnt < 1) return 0;
    if (cnt > 6) cnt = 6;
    req_init(s->req, 0, 0xFF, (u8)cnt, 0);
    n = run(s, seed);
    if (n < (int)cnt) return 0;

    vt_ee = 0;
    w16(f->b + 0, 4 + 2 * 4); w16(f->b + 2, 20);
    for (k = 0; k < 4; k++) w16(f->b + 4 + 2 * k, 4 + 4 * k);
    vt_ep = 12;
    w16(f->b + vt_ep, 4 + 2 * EP_N); w16(f->b + vt_ep + 2, 4 + 4 * EP_N);
    for (k = 0; k < EP_N; k++) w16(f->b + vt_ep + 4 + 2 * k, 4 + 4 * k);
    f->n = vt_ep + 4 + 2 * EP_N;
    ee = fb_al(f);
    w32(f->b + ee, ee - vt_ee);
    f->n = ee + 20;
    p = fb_field(src, 2); w32(f->b + ee + 12, p ? le32(p) : 0);
    { u32 a = fb_str(f, fb_sub(src, 0)); if (!a) return 0; fb_link(f, ee + 4, a); }
    { u32 a = fb_str(f, fb_sub(src, 1)); if (!a) return 0; fb_link(f, ee + 8, a); }
    vecpos = fb_al(f);
    if (vecpos + 4 + 4 * cnt > f->cap) return 0;
    w32(f->b + vecpos, cnt);
    f->n = vecpos + 4 + 4 * cnt;
    fb_link(f, ee + 16, vecpos);
    slot_vec = vecpos + 4;
    for (i = 0; i < cnt; i++) {
        u8 *op = fb_deref(vec + 4 + 4 * i), *m = s->out + LG_MEMBER_SIZE * i;
        u32 t = fb_al(f), si = 0;
        if (t + 4 + 4 * EP_N > f->cap) return 0;
        w32(f->b + t, t - vt_ep);
        for (k = 0; k < EP_N; k++) {
            u8 *q = fb_field(op, k);
            u32 v = 0;
            if (ep_kind[k] == 0) v = q ? le32(q) : 0;
            else if (ep_kind[k] == 1) v = q ? q[0] : 0;
            else { slot_s[i][si++] = t + 4 + 4 * k; v = 0; }
            w32(f->b + t + 4 + 4 * k, v);
        }

        w32(f->b + t + 4 + 4 * EP_SPECIES, le16(m + LG_M_SPECIES));
        w32(f->b + t + 4 + 4 * EP_FORM, m[LG_M_FORM]);
        w32(f->b + t + 4 + 4 * EP_GENDER, 0xFFFFFFFFu);
        w32(f->b + t + 4 + 4 * EP_NATURE, m[LG_M_NATURE] == 0xFF ? 0 : m[LG_M_NATURE]);
        for (k = 0; k < 4; k++) {
            w32(f->b + t + 4 + 4 * (EP_MOVE1 + 2 * k), le16(m + LG_M_MOVES + 2 * k));
            w32(f->b + t + 4 + 4 * (EP_MOVE1 + 2 * k + 1), 1);
        }
        for (k = 0; k < 6; k++) {
            w32(f->b + t + 4 + 4 * (EP_IV + k), m[LG_M_IV]);
            w32(f->b + t + 4 + 4 * (EP_GV + k), le16(m + LG_M_EV));
        }
        w32(f->b + t + 4 + 4 * EP_NPIV, 0);
        f->n = t + 4 + 4 * EP_N;
        eps[i] = t;
        for (k = 0; k < 3; k++) {
            u32 a = fb_str(f, fb_sub(op, 13 + k));
            if (!a) return 0;
            fb_link(f, slot_s[i][k], a);
        }
    }
    for (i = 0; i < cnt; i++) fb_link(f, slot_vec + 4 * i, eps[i]);
    return (int)ee;
}


__attribute__((used)) static u64 is2l_hook(u32 i, u32 phase, u8 *mainb, u64 *args, u8 *self, u64 ret) {
    State *s = (State *)(self + DATA_OFF + 0x200);
    u8 *node = (u8 *)ret;
    u64 key, now;
    (void)i; (void)args;
    s->calls++;
    if (phase != HOOK_POST || !node) return ret;
    key = le64(node + 0x10);
    if (rv_find(key) < 0) return ret;
    now = tick();
    if (!(s->builds && key == s->last_key && now - s->last_tick < CACHE_TICKS)) {
        u32 seed = ((u32 (*)(int))(mainb + RNG_CALL))(-1);
        int at = pla_build(s, *(u8 **)(node + 0x18), seed);
        if (at <= 0) return ret;
        s->rec_off = (u32)at;
        s->builds++;
        s->last_key = key;
    } else s->hits++;
    s->last_tick = now;
    cpy(s->fnode, node, 0x20);
    *(u8 **)(s->fnode + 0x18) = s->rec + s->rec_off;
    return (u64)s->fnode;
}

#elif defined(GAME_SV)

extern const u8 sv_car[] __attribute__((visibility("hidden")));

typedef struct { u64 addr, size; u32 type, attr, perm, ipc, dev, pad; } MemInfo;
static u32 query(MemInfo *mi, u64 addr) {
    register u64 x0 __asm__("x0") = (u64)mi;
    register u64 x1 __asm__("x1");
    register u64 x2 __asm__("x2") = addr;
    __asm__ volatile("svc #0x6" : "+r"(x0), "=r"(x1), "+r"(x2) : : "x3", "x4", "x5", "x6", "x7", "x8", "memory");
    (void)x1;
    return (u32)x0;
}

static int pe_mem(u64 a, u64 n, int wr) {
    MemInfo mi;
    if (a < 0x10000 || a >= (1ull << 39)) return 0;
    if (query(&mi, a) != 0 || mi.type == 0) return 0;
    if (!(mi.perm & 1) || (wr && !(mi.perm & 2))) return 0;
    return a + n <= mi.addr + mi.size;
}
static u64 pe_ptr(u64 a) {
    if (!a || (a & 7) || !pe_mem(a, 8, 0)) return 0;
    return *(const volatile u64 *)a;
}
static u8 *pe_scan(PeState *ps) {
    MemInfo mi;
    u8 b[PE_SLOT];
    u64 a = 0, k1, k2, p, nx;
    u32 i, bad = 0;
    u8 *r;
    if (ps->scans >= 3) return 0;
    ps->scans++;
    for (i = 0; i < PE_SLOT; i++) b[i] = 0;
    pe_encrypt(b);
    k1 = le64(b + 8); k2 = le64(b + 16);
    while (a < (1ull << 39)) {
        if (query(&mi, a) != 0 || mi.size == 0) break;
        if ((mi.perm & 3) == 3 && (mi.type == 4 || mi.type == 5 || mi.type == 7)) {
            u64 lo = (mi.addr + 7) & ~7ull, hi = mi.addr + mi.size;
            for (p = lo; p + PE_SLOT <= hi; p += 8) {
                if (*(const volatile u64 *)(p + 8) != k1) continue;
                if (*(const volatile u64 *)p != 0 || *(const volatile u64 *)(p + 16) != k2) continue;
                if ((r = pe_box_from_hit((u8 *)p, mi.addr, hi, &nx)) != 0) { ps->scans = 0; return r; }
                if (++bad >= 64) return 0;
                if (nx > p + 8) p = ((nx + 7) & ~7ull) - 8;
            }
        }
        a = mi.addr + mi.size;
    }
    return 0;
}
static u64 pe_base(u8 *mainb) {
    u64 p = pe_ptr((u64)mainb + PE_STATIC);
    p = pe_ptr(p ? p + 0xD8 : 0);
    p = pe_ptr(p ? p + 0x8 : 0);
    return pe_ptr(p ? p + 0xB8 : 0);
}
static u8 *pe_find_box(PeState *ps, u8 *mainb) {
    u64 n = (u64)PE_SLOT * PE_NSLOT, p;
    u8 *r;
    if (ps->box && pe_mem(ps->box, n, 1) && pe_box_ok((const u8 *)ps->box)) return (u8 *)ps->box;
    ps->box = 0;
    p = pe_base(mainb);
    p = pe_ptr(p ? p + 0x30 : 0);
    p = pe_ptr(p ? p + 0x9D0 : 0);
    if (p && pe_mem(p, n, 1) && pe_box_ok((const u8 *)p)) { ps->box = p; ps->src = 1; return (u8 *)p; }
    r = pe_scan(ps);
    if (r) { ps->box = (u64)r; ps->src = 2; }
    return r;
}
static int pe_find_me(u8 *mainb, const u8 *box, PeMe *me) {
    u64 p = pe_base(mainb);
    p = pe_ptr(p);
    me->ok = 0;
    if (p && pe_mem(p + 0x40, 0x60, 0) && pe_me_from_status((const u8 *)(p + 0x40), PE_VERSION, me)) return 1;
    return pe_me_from_box(box, PE_VERSION, me);
}
static void pe_call(State *s, u8 *mainb, u64 *args) {
    PeState *ps = &s->pe;
    u64 a = args[3];
    u32 op = (u32)(a >> 48) & 0xF, w = (u32)(a >> 32) & 0xFF, v = (u32)a, code = PE_NONE;
    PeMe me;
    u8 *box;
    ps->calls++;
    if (op == 1) {
        if (w < 8) ps->mask[w] = v;
        code = PE_ACK;
    } else if ((op == 2 || op == 3) && (box = pe_find_box(ps, mainb)) != 0 && pe_find_me(mainb, box, &me)) {
        if (op == 3) code = pe_query(ps, pe_tab, box);
        else code = pe_deliver(ps, pe_tab, box, &me, v ^ (u32)tick());
    }
    args[2] = PE_REPLY_N1 + code;
    args[3] = PE_REPLY_N2;
}

typedef char pe_state_fits[(sizeof(State) <= 0x1E00) ? 1 : -1];


static u8 *str_scan(u64 lo, u64 hi, const u8 *name, u32 len) {
    u32 w0 = len, w1 = le32(name), k;
    u64 a;
    lo = (lo + 3) & ~3ull;
    if (hi < lo + 8 + len) return 0;
    for (a = lo; a + 5 + len <= hi; a += 4) {
        const u8 *p = (const u8 *)a;
        if (*(const volatile u32 *)p != w0 || *(const volatile u32 *)(p + 4) != w1) continue;
        for (k = 4; k < len; k++) if (p[4 + k] != name[k]) break;
        if (k == len && p[4 + len] == 0) return (u8 *)a;
    }
    return 0;
}

static u8 *rec_of(u8 *str, u64 lo) {
    u8 *f, *t;
    for (f = str - 4; f >= str - 4096 && (u64)f >= lo; f -= 4) {
        if (f + le32(f) != str) continue;
        for (t = f; t >= f - 128 && (u64)t >= lo; t -= 4) {
            s64 so = (int)le32(t);
            u8 *vt = t - so;
            u32 vl;
            if ((u64)vt < lo || vt + 4 > str + 0x100000) continue;
            vl = le16(vt);
            if (vl < 4 + 2 * 14 || vl > 4 + 2 * 40 || (vl & 1)) continue;
            if (le16(vt + 4) != (u32)(f - t)) continue;
            if (le16(vt + 2) < (u32)(f - t) + 4) continue;
            return t;
        }
    }
    return 0;
}

static u8 *find_carrier_scan(State *s, const u8 *name, u32 len);

static u8 *scan_rec(u64 lo, u64 hi, const u8 *name, u32 len, u8 **str) {
    u8 *p, *t;
    while ((p = str_scan(lo, hi, name, len)) != 0) {
        if ((t = rec_of(p, lo)) != 0) { *str = p; return t; }
        lo = (u64)p + 4;
    }
    return 0;
}

static int rec_is(State *s, u8 *t, const u8 *name, u32 len) {
    u8 *q;
    u32 k;
    if (!t || (u64)t < s->win_lo || (u64)t + 8 > s->win_hi) return 0;
    q = fb_sub(t, 0);
    if (!q || (u64)q < s->win_lo || (u64)q + 5 + len > s->win_hi || le32(q) != len) return 0;
    for (k = 0; k < len; k++) if (q[4 + k] != name[k]) return 0;
    return q[4 + len] == 0;
}

static u8 *find_carrier(State *s, u32 ord, const u8 *name, u32 len) {
    u8 *p;
    if (s->win_hi && rec_is(s, (u8 *)s->car[ord], name, len)) { s->hits++; return (u8 *)s->car[ord]; }
    s->car[ord] = (u64)(p = find_carrier_scan(s, name, len));
    return p;
}

static u8 *find_carrier_scan(State *s, const u8 *name, u32 len) {
    MemInfo mi;
    u64 a = 0;
    u8 *p, *t;
    if (s->win_hi && (t = scan_rec(s->win_lo, s->win_hi, name, len, &p)) != 0) return t;
    s->scans++;
    while (a < (1ull << 39)) {
        if (query(&mi, a) != 0 || mi.size == 0) break;
        if ((mi.perm & 3) == 3 && (mi.type == 4 || mi.type == 5 || mi.type == 7)) {
            if ((t = scan_rec(mi.addr, mi.addr + mi.size, name, len, &p)) != 0) {
                s->win_lo = (u64)p > mi.addr + SV_WINDOW ? (u64)p - SV_WINDOW : mi.addr;
                s->win_hi = (u64)p + SV_WINDOW < mi.addr + mi.size ? (u64)p + SV_WINDOW : mi.addr + mi.size;
                return t;
            }
        }
        a = mi.addr + mi.size;
    }
    s->scan_fail++;
    s->win_hi = 0;
    return 0;
}

static void put(u8 *t, u32 idx, u32 v, u32 size) {
    u8 *p = fb_field(t, idx);
    if (!p) return;
    if (size == 2) w16(p, v); else w32(p, v);
}

static void sv_poke(u8 *pk, const u8 *m) {
    u32 k;
    u8 *ps;
    put(pk, 0, le16(m + LG_M_SPECIES), 2);
    put(pk, 1, 0, 2);
    put(pk, 3, le16(m + LG_M_ITEM), 4);
    for (k = 0; k < 4; k++) { u8 *w = fb_sub(pk, 7 + k); if (w) put(w, 0, le16(m + LG_M_MOVES + 2 * k), 2); }
    put(pk, 11, m[LG_M_TERA] == 0xFF ? 0 : m[LG_M_TERA] + 2u, 4);
    put(pk, 12, m[LG_M_NATURE] == 0xFF ? 0 : m[LG_M_NATURE] + 1u, 4);
    put(pk, 13, m[LG_M_ABSLOT] == 0xFF ? 2 : 2u + m[LG_M_ABSLOT], 4);
    if ((ps = fb_sub(pk, 15)) != 0) for (k = 0; k < 6; k++) put(ps, k, m[LG_M_IV], 4);
    if ((ps = fb_sub(pk, 17)) != 0) for (k = 0; k < 6; k++) put(ps, k, le16(m + LG_M_EV), 4);
}

__attribute__((used)) static u64 is2l_hook(u32 i, u32 phase, u8 *mainb, u64 *args, u8 *self, u64 ret) {
    State *s = (State *)(self + DATA_OFF + 0x200);
    u32 ord, seed, k;
    int n;
    const u8 *c;
    u8 *t;
    (void)i;
    s->calls++;
    if (phase == HOOK_PRE && args[2] == PE_MAGIC) { pe_call(s, mainb, args); return ret; }
    if (phase != HOOK_PRE || args[2] != IS2L_MAGIC) return ret;
    seed = (u32)args[3]; ord = (u32)(args[3] >> 32);
    args[2] = tick(); args[3] = tick() ^ ((u64)seed << 17);
    if (ord >= SV_NCAR) return ret;
    c = sv_car + 32 * ord;
    t = find_carrier(s, ord, c + 2, c[1]);
    if (!t) return ret;
    req_init(s->req, 0, c[0], 6, 0);
    n = run(s, seed);
    if (n < 1) return ret;
    for (k = 0; k < 6; k++) {
        u8 *pk = fb_sub(t, 8 + k);
        if (!pk) continue;
        if ((int)k < n) sv_poke(pk, s->out + LG_MEMBER_SIZE * k);
        else put(pk, 0, 0, 2);
    }
    s->builds++;
    s->last_key = ord;
    return ret;
}
#endif
