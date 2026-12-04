/* live_switch.c - is2l UNC LIVE sub-switch for the Switch native games (lane W5-switch-native, 2026-12-02).
 * UNTESTED DRAFT: built and run on the host (unicorn) only.
 *
 * One position-independent AArch64 blob, the text of a tiny subsdk9 module (tools/mknso.py), holding:
 *   - is2l_dispatch: entered from main's "common" routine (tools/mainpatch.py) with
 *       x0 = main base, x16 = is2l_dispatch, w17 = hook index, [sp] = caller x0, [sp+8] = caller x1,
 *       x30 = return address in main (the instruction after the hooked BL), x2..x8 = the caller's x2..x8.
 *     It calls is2l_hook(i, PRE), then the original BL target (main + ftab[i]) with the caller's x0..x8,
 *     then is2l_hook(i, POST) and returns the original call's x0/x1 to main.
 *   - is2l_hook: the per-game handlers (cfg_<game>.h), which build the hackmons team or set with
 *     lg_generate (the shared generator, livegen.c, included unchanged) from a seed drawn from the
 *     game's own RNG, and write it into the structure the block already fills.
 *   - the generator table (tables/<game>.lgt), included by .incbin.
 * Everything lives in one .text section; the object must carry 0 relocations (checked by build_live.py). */
#pragma GCC visibility push(hidden)
#include "livegen.c"
#pragma GCC visibility pop
typedef unsigned long long u64;
#define TXT __attribute__((section(".text"), aligned(4), used))
#include CFG

#define HOOK_PRE 0
#define HOOK_POST 1

/* RW state at self + DATA_OFF + 0x200 (the first 0x200 bytes of the data page are rtld's ModuleObject) */
typedef struct {
    u32 magic, calls, last_seed, last_n;
    u16 ring_sp[5], ring_it[5];
    u8 ring_pos, ring_n, last_hook, pad;
    u8 req[LG_REQ_SIZE];
    u8 out[LG_OUT_SIZE];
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
    "  ldp x0, x1, [sp, #0x78]\n"
    "  ldp x19, x20, [sp, #0x10]\n"
    "  ldp x21, x22, [sp, #0x20]\n"
    "  ldp x29, x30, [sp]\n"
    "  add sp, sp, #0xa0\n"
    "  ret\n"
    ".balign 4\n"
    "is2l_ftab:\n"
    FTAB_ASM
    RM_THEME_ASM
    ".balign 16\n"
    "lg_tab:\n"
    "  .incbin \"" TABLE_PATH "\"\n"
    ".balign 4\n");

extern const u8 lg_tab[] __attribute__((visibility("hidden")));

static u16 le16(const u8 *p) { return (u16)(p[0] | (p[1] << 8)); }
static u32 le32(const u8 *p) { return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24); }
static void w16(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); }
static void w32(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); p[2] = (u8)(v >> 16); p[3] = (u8)(v >> 24); }
static u64 ld64(u64 a) { return *(volatile u64 *)a; }

/* xoroshiro128+ step on the game's own public RNG state (SwSh / Let's Go: GetPublicRand's generator) */
static u32 xoro_draw(u64 st) {
    u64 s0 = ld64(st), s1 = ld64(st + 8), r = s0 + s1;
    s1 ^= s0;
    *(volatile u64 *)st = ((s0 << 24) | (s0 >> 40)) ^ s1 ^ (s1 << 16);
    *(volatile u64 *)(st + 8) = (s1 << 37) | (s1 >> 27);
    return (u32)r;
}

static u32 game_seed(u8 *mainb) {
#if defined(RNG_XORO_GOT)
    u64 p = ld64((u64)(mainb + RNG_XORO_GOT));      /* GOT entry: address of the global */
    if (p) p = ld64(p);                              /* the global: the owning object */
    if (p) p = ld64(p + RNG_XORO_OFF);               /* the RNG state */
    if (p) return xoro_draw(p);
#elif defined(RNG_CALL)
    u32 (*f)(void *) = (u32 (*)(void *))(mainb + RNG_CALL);  /* Pml.Local.Random.GetValue() (static, MethodInfo* = null) */
    return f(0);
#endif
    {   /* fallback (state pointer missing): the system counter */
        u64 c;
        __asm__ volatile("mrs %0, cntpct_el0" : "=r"(c));
        return (u32)(c ^ (c >> 32));
    }
}

static void req_init(u8 *q, u8 mode, u8 theme, u8 size, u8 flags) {
    u32 i;
    for (i = 0; i < LG_REQ_SIZE; i++) q[i] = 0;
    q[LG_RQ_MODE] = mode; q[LG_RQ_THEME] = theme; q[LG_RQ_PARTNER] = 0xFF; q[LG_RQ_SIZE] = size; q[LG_RQ_FLAGS] = flags;
}

/* facility sets are built one at a time: the last five species/items are excluded, which covers any party of <= 6 */
static void ring_excl(State *s, u8 *q) {
    u32 i;
    q[LG_RQ_NEXSP] = s->ring_n; q[LG_RQ_NEXIT] = s->ring_n;
    for (i = 0; i < s->ring_n; i++) { w16(q + LG_RQ_EXSP + 2 * i, s->ring_sp[i]); w16(q + LG_RQ_EXIT + 2 * i, s->ring_it[i]); }
}
static void ring_add(State *s, const u8 *m) {
    s->ring_sp[s->ring_pos] = le16(m + LG_M_SPECIES); s->ring_it[s->ring_pos] = le16(m + LG_M_ITEM);
    s->ring_pos = (u8)((s->ring_pos + 1) % 5);
    if (s->ring_n < 5) s->ring_n++;
}

static int run(State *s, u8 *mainb) {
    int n;
    w32(s->req + LG_RQ_SEED, game_seed(mainb));
    s->last_seed = le32(s->req + LG_RQ_SEED);
    n = lg_generate(lg_tab, s->req, s->out, 0, 0);
    s->last_n = (u32)n;
    return n;
}

/* ---------------------------------------------------------------- FlatBuffers in-place field access */
static u8 *fb_field(u8 *t, u32 idx) {          /* address of field idx of table t, 0 when absent */
    u8 *vt = t - (int)le32(t);
    u32 vl = le16(vt), vo = 4 + 2 * idx;
    if (vo + 2 > vl) return 0;
    vo = le16(vt + vo);
    return vo ? t + vo : 0;
}
static void fb_put32(u8 *t, u32 idx, u32 v) { u8 *p = fb_field(t, idx); if (p) w32(p, v); }
static u8 *fb_sub(u8 *t, u32 idx) { u8 *p = fb_field(t, idx); return p ? p + le32(p) : 0; }

/* species -> type bitmask from the generator table (fully evolved species only; 0 when absent) */
static u32 sp_types(u16 sp) {
    const u8 *t = lg_tab, *r;
    u16 nsp = le16(t + 10), i;
    r = t + le16(t + 16);
    for (i = 0; i < nsp; i++, r += SP_REC)
        if (le16(r) == sp) {
            const u8 *tid = t + le16(t + 24);
            u32 m = 1u << tid[r[S_T1]];
            if (r[S_T2] != 0xFF) m |= 1u << tid[r[S_T2]];
            return m;
        }
    return 0;
}

#include HOOKS
