/* hooks_lgpe.h - Let's Go Pikachu / Eevee 1.0.2 handlers (retail and the Polished/Enhanced hack: same main).
 * trainer_poke_<id>.bin record, 0x28 bytes (lgpe-q8 lgpe_blocks.mon_bytes): 1 nature, 8..13 AVs, 0x10 IVs packed,
 * 0x16 level, 0x18 species, 0x1A form, 0x1C item, 0x20 moves x4. */

static void lgpe_rec(u8 *b, const u8 *m) {
    u32 k;
    u16 av = le16(m + LG_M_EV);
    b[1] = m[LG_M_NATURE] == 0xFF ? 0 : m[LG_M_NATURE];
    for (k = 0; k < 6; k++) b[8 + k] = (u8)(av > 200 ? 200 : av);
    w32(b + 0x10, 31u | 31u << 5 | 31u << 10 | 31u << 15 | 31u << 20 | 31u << 25);
    w16(b + 0x18, le16(m + LG_M_SPECIES));
    w16(b + 0x1A, 0);
    w16(b + 0x1C, le16(m + LG_M_ITEM));
    for (k = 0; k < 4; k++) w16(b + 0x20 + 2 * k, le16(m + LG_M_MOVES + 2 * k));
}

__attribute__((used)) static void is2l_hook(u32 i, u32 phase, u8 *mainb, u64 *args, u8 *self, u64 ret) {
    State *s = (State *)(self + DATA_OFF + 0x200);
    (void)ret;
    s->calls++; s->last_hook = (u8)i;
    if (i == H_REMATCH && phase == HOOK_POST) {
        u8 *buf = (u8 *)args[0];
        u32 id = (u32)args[2], k, n;
        if (id < RM_FIRST || id > RM_LAST || !buf) return;
        k = (id - RM_FIRST) / RM_PER_LEADER;
        req_init(s->req, 0, rm_theme[k], 6, 0);
        n = (u32)run(s, mainb);
        if ((int)n <= 0) return;
        for (k = 0; k < n && k < 6; k++) lgpe_rec(buf + 0x28 * k, s->out + LG_MEMBER_SIZE * k);
        return;
    }
}
