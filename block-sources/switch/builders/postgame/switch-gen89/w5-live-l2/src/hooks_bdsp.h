/* hooks_bdsp.h - Brilliant Diamond / Shining Pearl 1.3.0 handlers (included by live_switch.c).
 * Objects are IL2CPP managed objects (field offsets from Il2CppDumper's dump.cs):
 *   TrainerTable.SheetTrainerPoke: P1..P6 at 0x14 + 0x28*k: +0 MonsNo u16, +2 FormNo u16, +4 IsRare, +5 Level,
 *     +6 Sex, +7 Seikaku, +8 Tokusei u16, +0xA Waza1..4 u16, +0x12 Item u16, +0x14 Ball, +0x18 Seal,
 *     +0x1C Talent x6, +0x22 Effort x6.
 *   TowerTrainerTable.SheetTrainerPoke: 0x14 MonsNo u32, 0x18 FormNo u16, 0x1A IsRare, 0x1B Level, 0x1C Sex u32,
 *     0x20 Seikaku u32, 0x24 Tokusei u32, 0x28..0x34 Waza1..4 u32, 0x38 Item u16, 0x3A Ball, 0x3C Seal,
 *     0x40 Talent x6, 0x46 Effort x6. */

static void bdsp_trainer(u8 *p, const u8 *m) {
    u32 k;
    u16 ev = le16(m + LG_M_EV), ab = le16(m + LG_M_ABILITY);
    w16(p + 0, le16(m + LG_M_SPECIES));
    w16(p + 2, 0);
    p[4] = 0;
    p[7] = m[LG_M_NATURE] == 0xFF ? 0 : m[LG_M_NATURE];
    w16(p + 8, ab ? ab : le16(m + LG_M_ABNAT));
    for (k = 0; k < 4; k++) w16(p + 0xA + 2 * k, le16(m + LG_M_MOVES + 2 * k));
    w16(p + 0x12, le16(m + LG_M_ITEM));
    for (k = 0; k < 6; k++) { p[0x1C + k] = 31; p[0x22 + k] = (u8)(ev > 252 ? 252 : ev); }
}

static void bdsp_tower(u8 *p, const u8 *m) {
    u32 k;
    u16 ev = le16(m + LG_M_EV), ab = le16(m + LG_M_ABILITY);
    w32(p + 0x14, le16(m + LG_M_SPECIES));
    w16(p + 0x18, 0);
    p[0x1A] = 0;
    w32(p + 0x20, m[LG_M_NATURE] == 0xFF ? 0 : m[LG_M_NATURE]);
    w32(p + 0x24, ab ? ab : le16(m + LG_M_ABNAT));
    for (k = 0; k < 4; k++) w32(p + 0x28 + 4 * k, le16(m + LG_M_MOVES + 2 * k));
    w16(p + 0x38, le16(m + LG_M_ITEM));
    for (k = 0; k < 6; k++) { p[0x40 + k] = 31; p[0x46 + k] = (u8)(ev > 252 ? 252 : ev); }
}

__attribute__((used)) static void is2l_hook(u32 i, u32 phase, u8 *mainb, u64 *args, u8 *self, u64 ret) {
    State *s = (State *)(self + DATA_OFF + 0x200);
    s->calls++; s->last_hook = (u8)i;
    if (i == H_REMATCH && phase == HOOK_POST) {
        u8 *o = (u8 *)ret;
        u32 id = (u32)args[0], k, n;
        if (id < RM_FIRST || id > RM_LAST || !o) return;
        k = (id - RM_FIRST) / RM_PER_LEADER;
        req_init(s->req, 0, rm_theme[k], 6, 0);
        n = (u32)run(s, mainb);
        if ((int)n <= 0) return;
        for (k = 0; k < n && k < 6; k++) bdsp_trainer(o + 0x14 + 0x28 * k, s->out + LG_MEMBER_SIZE * k);
        return;
    }
    if (i >= H_TOWER0 && i <= H_TOWER3 && phase == HOOK_PRE) {
        u8 *p = (u8 *)args[1];
        if (!p) return;
        req_init(s->req, 1, 0xFF, 1, LG_RF_ITEMCLAUSE);
        ring_excl(s, s->req);
        if (run(s, mainb) < 1) return;
        bdsp_tower(p, s->out);
        ring_add(s, s->out);
        return;
    }
}
