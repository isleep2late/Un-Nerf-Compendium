/* hooks_swsh.h - Sword / Shield 1.3.1 handlers (included by live_switch.c).
 * cfg_<game>.h gives: RM_FIRST, RM_LAST, RM_PER_LEADER, rm_theme[], H_REMATCH, H_TOWER, H_KUMITE_A, H_KUMITE_B,
 * KUMITE_ROOT, KUMITE_POOL_B, KUMITE_POOL_E, KUMITE_CURSOR (offsets in the Restricted Sparring object). */

/* trainer_poke_<id>.bin record, 0x20 bytes (q7blocks swsh_blocks.mon_bytes) */
static void swsh_rec(u8 *b, const u8 *m) {
    u32 k;
    u8 slot = m[LG_M_ABSLOT];
    u16 ev = le16(m + LG_M_EV);
    if (slot != 0xFF) b[0] = (u8)((b[0] & 0xCF) | (((slot + 1) & 3) << 4));
    b[1] = m[LG_M_NATURE] == 0xFF ? 0 : m[LG_M_NATURE];
    for (k = 0; k < 6; k++) b[2 + k] = (u8)(ev > 252 ? 252 : ev);
    w16(b + 0xC, le16(m + LG_M_SPECIES));
    w16(b + 0xE, 0);
    w16(b + 0x10, le16(m + LG_M_ITEM));
    for (k = 0; k < 4; k++) w16(b + 0x12 + 2 * k, le16(m + LG_M_MOVES + 2 * k));
    w32(b + 0x1C, 31u | 31u << 5 | 31u << 10 | 31u << 15 | 31u << 20 | 31u << 25);
}

/* battle_tower_poke_table.bin entry (BattleTowerPoke): 7 Form, 9 HeldItem, 10 Species, 13 Nature, 15-20 IVs, 22-25 Moves */
static void swsh_tower(u8 *t, const u8 *m) {
    u32 k;
    fb_put32(t, 10, le16(m + LG_M_SPECIES));
    fb_put32(t, 7, 0);
    fb_put32(t, 9, le16(m + LG_M_ITEM));
    if (m[LG_M_NATURE] != 0xFF) fb_put32(t, 13, m[LG_M_NATURE]);
    for (k = 15; k <= 20; k++) fb_put32(t, k, 31);
    for (k = 0; k < 4; k++) fb_put32(t, 22 + k, le16(m + LG_M_MOVES + 2 * k));
}

/* fb_pokemon.bin (Restricted Sparring) pokemon table: 1 form, 4 item, 5 species, 6 nature, 3 -> IVs (6), 9 -> moves (4) */
static u8 *kumite_entry(u8 *root, u32 idx) {
    u8 *v = fb_sub(root, 0), *w;
    if (!v || idx >= le32(v)) return 0;
    w = v + 4 + 4 * idx; w += le32(w);
    return fb_sub(w, 0);
}
static void kumite_put(u8 *t, const u8 *m) {
    u8 *s;
    u32 k;
    fb_put32(t, 5, le16(m + LG_M_SPECIES));
    fb_put32(t, 1, 0);
    fb_put32(t, 4, le16(m + LG_M_ITEM));
    if (m[LG_M_NATURE] != 0xFF) fb_put32(t, 6, m[LG_M_NATURE]);
    if ((s = fb_sub(t, 9)) != 0) for (k = 0; k < 4; k++) fb_put32(s, k, le16(m + LG_M_MOVES + 2 * k));
    if ((s = fb_sub(t, 3)) != 0) for (k = 0; k < 6; k++) fb_put32(s, k, 31);
}

__attribute__((used)) static void is2l_hook(u32 i, u32 phase, u8 *mainb, u64 *args, u8 *self, u64 ret) {
    State *s = (State *)(self + DATA_OFF + 0x200);
    (void)ret;
    s->calls++; s->last_hook = (u8)i;
    if (i == H_REMATCH && phase == HOOK_POST) {
        u8 *buf = (u8 *)args[0];
        u32 id = (u32)args[2], k, n, lvl;
        if (id < RM_FIRST || id > RM_LAST || !buf) return;
        k = (id - RM_FIRST) / RM_PER_LEADER;
        lvl = le16(buf + 0xA);
        req_init(s->req, 0, rm_theme[k], 6, 0);
        n = (u32)run(s, mainb);
        if ((int)n <= 0) return;
        for (k = 0; k < n && k < 6; k++) { swsh_rec(buf + 0x20 * k, s->out + LG_MEMBER_SIZE * k); w16(buf + 0x20 * k + 0xA, lvl); }
        return;
    }
    if (i == H_TOWER && phase == HOOK_PRE) {
        u8 *t = (u8 *)args[1];
        if (!t) return;
        req_init(s->req, 1, 0xFF, 1, LG_RF_ITEMCLAUSE);
        ring_excl(s, s->req);
        if (run(s, mainb) < 1) return;
        swsh_tower(t, s->out);
        ring_add(s, s->out);
        return;
    }
    if ((i == H_KUMITE_A || i == H_KUMITE_B) && phase == HOOK_PRE) {
        u8 *obj = (u8 *)args[0], *root, *t;
        u16 *pb, *pe;
        u32 cnt = (u32)args[1], n, cur, k, mask = 0xFFFFFFFFu, theme = 0xFF;
        if (!obj || !cnt) return;
        if (cnt > 6) cnt = 6;
        root = *(u8 **)(obj + KUMITE_ROOT);
        pb = *(u16 **)(obj + KUMITE_POOL_B); pe = *(u16 **)(obj + KUMITE_POOL_E);
        cur = *(u32 *)(obj + KUMITE_CURSOR);
        if (!root || !pb || pe <= pb) return;
        n = (u32)(pe - pb);
        if (n > 1024) return;
        /* the chosen type = the type every entry of the drawing pool shares */
        for (k = 0; k < n; k++) {
            u8 *e = kumite_entry(root, pb[k]);
            u8 *f = e ? fb_field(e, 5) : 0;
            u32 m = f ? sp_types((u16)le32(f)) : 0;
            if (m) mask &= m;
        }
        if (mask && mask != 0xFFFFFFFFu) for (k = 0; k < 32; k++) if (mask >> k & 1) { theme = k; break; }
        /* every entry of the drawing pool is rebuilt, in draw order from the cursor (the first cnt are this
         * battle's; the rest stay fresh if the facility redraws), at most 64 */
        for (k = 0; k < n && k < 64; k++) {
            u32 idx = pb[(cur + k) % n];
            t = kumite_entry(root, idx);
            if (!t) continue;
            req_init(s->req, theme == 0xFF ? 1 : 0, (u8)theme, 1, LG_RF_ITEMCLAUSE);
            ring_excl(s, s->req);
            if (run(s, mainb) < 1) continue;
            kumite_put(t, s->out);
            ring_add(s, s->out);
        }
        return;
    }
}
