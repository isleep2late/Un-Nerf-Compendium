/* livegen.c - in-game hackmons team generator, portable core (SPEC.md).
 * Freestanding C99: no libc, no heap, no globals or static data, no recursion, no division,
 * every loop bounded by a table count or a small constant. Same seed -> same bytes on every target. */
#include "livegen.h"

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;

#define SP_REC 28
#define MV_REC 6
#define NONE 0xFF
#define MAX_USED 18
#ifndef LG_VCACHE
#define LG_VCACHE 1
#endif
#define LG_VC_MAX 200

/* table header offsets */
#define H_GEN 4
#define H_FLAGS 5
#define H_NTYPES 6
#define H_IV 7
#define H_EV 8
#define H_NSP 10
#define H_NMV 12
#define H_NDMG 14
#define H_OSP 16
#define H_OMV 18
#define H_OCHART 20
#define H_OSE 22
#define H_OTYPEID 24
#define H_OITEMS 26
#define H_OABIL 28
#define H_OEXTRA 30

#define F_ITEMS 1
#define F_ABIL 2
#define F_FREEAB 4
#define F_NATURE 8
#define F_TERA 16
#define F_GEN1 128

/* species record */
#define S_ID 0
#define S_T1 2
#define S_T2 3
#define S_HP 4
#define S_ATK 5
#define S_DEF 6
#define S_SPA 7
#define S_SPD 8
#define S_SPE 9
#define S_ROLE 12
#define S_FORM 13
#define S_NATP_ID 14
#define S_NATP_SLOT 16
#define S_NATS_SLOT 17
#define S_NATS_ID 18
#define S_OWN 20

/* pool kinds */
#define PK_THEME 0     /* has type t */
#define PK_NOTTHEME 1  /* lacks type t */
#define PK_ALL 2       /* every fully evolved species */

typedef struct {
    const u8 *t, *sp, *mv, *chart, *se, *typeid, *items, *abil, *extra;
    const u8 *req;
    u8 *out;
    u32 s;
    u16 nsp, nmv, ndmg;
    u8 gen, flags, ntypes;
    u8 nmem;
    u16 used[MAX_USED];
    u8 nused;
    u16 titems[LG_MAX_MEMBERS];
    u8 ntitems;
    u8 prim[32];
    /* selection descriptor */
    u8 pk, pt, nomew, strong, role, primcap;
    u16 win;
    u16 mewtwo, mew;
} St;

static u16 rd16(const u8 *p) { return (u16)(p[0] | (p[1] << 8)); }
static u32 rd32(const u8 *p) { return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24); }
static void wr16(u8 *p, u16 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); }

static u32 next32(St *st) {
    u32 x = st->s;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    st->s = x;
    return x;
}

static u16 rand_below(St *st, u16 n) { return (u16)(((next32(st) >> 16) * (u32)n) >> 16); }

static u8 jitter(u16 key, u16 i) {
    u16 h = (u16)(key ^ i);
    h ^= (u16)(h << 7);
    h ^= (u16)(h >> 9);
    h ^= (u16)(h << 8);
    return (u8)((((u8)(h ^ (h >> 8))) * 41u) >> 8);
}

static u8 popcnt(u32 x) {
    u8 n = 0;
    u8 i;
    for (i = 0; i < 32; i++) { n = (u8)(n + (x & 1u)); x >>= 1; }
    return n;
}

static const u8 *sprec(const St *st, u16 i) { return st->sp + (u32)i * SP_REC; }
static const u8 *mvrec(const St *st, u16 i) { return st->mv + (u32)i * MV_REC; }
static u8 eff(const St *st, u8 a, u8 d) { return st->chart[(u16)a * st->ntypes + d]; }
static u8 has_type(const u8 *r, u8 t) { return (u8)(t != NONE && (r[S_T1] == t || r[S_T2] == t)); }

static u8 type_index(const St *st, u8 gid) {
    u8 i;
    if (gid == NONE) return NONE;
    for (i = 0; i < st->ntypes; i++)
        if (st->typeid[i] == gid) return i;
    return 0xFE;
}

static u8 is_used(const St *st, u16 idx) {
    u8 i;
    const u8 *r = sprec(st, idx);
    u16 id = rd16(r + S_ID);
    for (i = 0; i < st->nused; i++)   /* by species id: two forms of one species (Legends: Arceus) never share a team */
        if (st->used[i] == idx || rd16(sprec(st, st->used[i]) + S_ID) == id) return 1;
    for (i = 0; i < st->req[LG_RQ_NEXSP] && i < 6; i++)
        if (rd16(st->req + LG_RQ_EXSP + 2 * i) == id) return 1;
    return 0;
}

static void mark_used(St *st, u16 idx) {
    if (st->nused < MAX_USED) st->used[st->nused++] = idx;
}

/* pool membership (before the strong filter) */
static u8 in_pool(const St *st, u16 idx) {
    const u8 *r = sprec(st, idx);
    if (st->nomew && (idx == st->mewtwo || idx == st->mew)) return 0;
    if (st->pk == PK_THEME) return has_type(r, st->pt);
    if (st->pk == PK_NOTTHEME) return (u8)!has_type(r, st->pt);
    return 1;
}

/* sets st->strong when the pool holds 12 or more species with an attacking base stat of 70+ (PsyMew MIN_OFFENSE) */
static u16 setup_pool(St *st) {
    u16 i, n = 0, s = 0;
    for (i = 0; i < st->nsp; i++) {
        if (!in_pool(st, i)) continue;
        n++;
        if (sprec(st, i)[S_ROLE] & 0x80) s++;
    }
    st->strong = (u8)(s >= 12);
    return n;
}

/* count (want == 0xFFFF) or find the want-th eligible species inside the window (the first st->win pool members) */
static u16 scan(const St *st, u16 want) {
    u16 i, pos = 0, k = 0;
    for (i = 0; i < st->nsp && pos < st->win; i++) {
        const u8 *r = sprec(st, i);
        if (!in_pool(st, i)) continue;
        if (st->strong && !(r[S_ROLE] & 0x80)) continue;
        pos++;
        if (is_used(st, i)) continue;
        if (st->role != NONE && (r[S_ROLE] & 3) != st->role) continue;
        if (st->primcap && st->prim[r[S_T1]] >= 2) continue;
        if (k == want) return i;
        k++;
    }
    return want == 0xFFFF ? k : 0xFFFF;
}

static u16 pick(St *st) {
    u16 k = scan(st, 0xFFFF);
    if (!k) return 0xFFFF;
    return scan(st, rand_below(st, k));
}

/* ---- one member ---- */
typedef struct {
    u16 sp;        /* species table index whose stats and role are used */
    u16 shown;     /* table index of the species shown (sprite) */
    u8 ty[2];      /* battle types (type indices), ty[1] NONE when single */
    u8 stab[3];    /* STAB / first-pick types */
    u8 flags;
} Mem;

static u32 base_value(const St *st, const u8 *r, const Mem *m, u16 mi) {
    const u8 *mv = mvrec(st, mi);
    u32 stat = mv[3] == 0 ? r[S_ATK] : r[S_SPA];
    u32 v = ((u32)mv[4] * stat) >> 1;
    if (mv[2] == m->stab[0] || mv[2] == m->stab[1] || mv[2] == m->stab[2]) v += v >> 1;
    return v;
}

static u8 weak_to(const St *st, u8 a, const u8 *ty) {
    u8 j, up = 0, down = 0;
    for (j = 0; j < 2; j++) {
        u8 c;
        if (ty[j] == NONE) continue;
        c = eff(st, a, ty[j]);
        if (c == 3) return 0;
        if (c == 1) up++;
        if (c == 2) down++;
    }
    return (u8)(up > down);
}

static void build_member(St *st, Mem *m) {
    const u8 *r = sprec(st, m->sp);
    const u8 *shown = sprec(st, m->shown);
    u8 *o = st->out + (u32)st->nmem * LG_MEMBER_SIZE;
    u16 chosen[4];
    u8 nch = 0, natt, i, role = r[S_ROLE] & 3, cls, alt, physical, tera = NONE;
    u16 key, k, mi, status = 0xFFFF;
    u32 usedt = 0, cov = 0, weak = 0, wp = 0, ws = 0;
    u8 bt = NONE;
    u32 bw = 0;
#if LG_VCACHE
    u16 vc[LG_VC_MAX];
    u8 gain[32];
    u8 usevc = (u8)(st->ndmg <= LG_VC_MAX);
#define VAL(x) (usevc ? (u32)vc[(x)] : ((base_value(st, r, m, (x)) * (236u + jitter(key, (x)))) >> 8))
#else
#define VAL(x) ((base_value(st, r, m, (x)) * (236u + jitter(key, (x)))) >> 8)
#endif

    for (i = 0; i < LG_MEMBER_SIZE; i++) o[i] = 0;
    key = (u16)(next32(st) >> 16);
#if LG_VCACHE
    if (usevc)
        for (mi = 0; mi < st->ndmg; mi++) vc[mi] = (u16)((base_value(st, r, m, mi) * (236u + jitter(key, mi))) >> 8);
#endif

    /* status / setup slot by role */
    cls = role == 0 ? 1 : role == 1 ? 2 : role == 2 ? 3 : 4;
    alt = role == 2 ? 4 : role == 3 ? 3 : 0;
    for (i = 0; i < 2; i++) {
        u8 c = i ? alt : cls;
        k = 0;
        if (!c) break;
        for (mi = st->ndmg; mi < st->nmv; mi++)
            if (mvrec(st, mi)[4] == c) k++;
        if (k) {
            u16 n = rand_below(st, k < 2 ? k : 2);
            for (mi = st->ndmg; mi < st->nmv; mi++)
                if (mvrec(st, mi)[4] == c) {
                    if (!n) { status = mi; break; }
                    n--;
                }
            break;
        }
    }
    natt = status != 0xFFFF ? 3 : 4;

    for (i = 0; i < st->ntypes; i++)
        if (weak_to(st, i, m->ty)) weak |= (u32)1 << i;

#define CHOSEN(x) ((nch > 0 && chosen[0] == (x)) || (nch > 1 && chosen[1] == (x)) || (nch > 2 && chosen[2] == (x)) || (nch > 3 && chosen[3] == (x)))
#define TAKE(x) do { u8 tt_ = mvrec(st, (x))[2]; chosen[nch++] = (x); usedt |= (u32)1 << tt_; cov |= rd32(st->se + 4u * tt_); } while (0)

    /* 1: best STAB move per stab type */
    for (i = 0; i < 3 && nch < natt; i++) {
        u8 t = m->stab[i];
        u16 best = 0xFFFF;
        u32 bv = 0;
        if (t == NONE) continue;
        for (mi = 0; mi < st->ndmg; mi++) {
            u32 v;
            if (mvrec(st, mi)[2] != t || CHOSEN(mi)) continue;
            v = VAL(mi);
            if (v > bv) { bv = v; best = mi; }
        }
        if (best != 0xFFFF) TAKE(best);
    }
    /* 2: coverage, weighted toward the types that threaten this member */
    while (nch < natt) {
        u16 best = 0xFFFF;
        u32 bs = 0;
#if LG_VCACHE
        for (i = 0; i < st->ntypes; i++) {
            u32 g = rd32(st->se + 4u * i) & ~cov;
            gain[i] = (u8)(4u + popcnt(g) + popcnt(g & weak));
        }
#endif
        for (mi = 0; mi < st->ndmg; mi++) {
            u8 t = mvrec(st, mi)[2];
            u32 v, s;
            if (CHOSEN(mi) || (usedt >> t) & 1u) continue;
            v = VAL(mi);
#if LG_VCACHE
            s = v * gain[t];
#else
            {
                u32 g = rd32(st->se + 4u * t) & ~cov;
                s = v * (4u + popcnt(g) + popcnt(g & weak));
            }
#endif
            if (s > bs) { bs = s; best = mi; }
        }
        if (best == 0xFFFF) break;
        TAKE(best);
    }
    /* 3: fill by value */
    while (nch < natt) {
        u16 best = 0xFFFF;
        u32 bv = 0;
        for (mi = 0; mi < st->ndmg; mi++) {
            u32 v;
            if (CHOSEN(mi)) continue;
            v = VAL(mi);
            if (v > bv) { bv = v; best = mi; }
        }
        if (best == 0xFFFF) break;
        TAKE(best);
    }
    /* 4: the status slot, 5: status fill if the table ran short */
    if (status != 0xFFFF) chosen[nch++] = status;
    for (mi = st->ndmg; mi < st->nmv && nch < 4; mi++)
        if (!CHOSEN(mi)) chosen[nch++] = mi;

    /* attacking weights (nature, ability, tera) */
    for (i = 0; i < nch; i++) {
        const u8 *mv = mvrec(st, chosen[i]);
        u32 w;
        if (mv[3] == 2) continue;
        w = (u32)mv[4] * (mv[3] == 0 ? r[S_ATK] : r[S_SPA]);
        w *= (mv[2] == m->stab[0] || mv[2] == m->stab[1] || mv[2] == m->stab[2]) ? 3u : 2u;
        if (mv[3] == 0) { if (w > wp) wp = w; } else { if (w > ws) ws = w; }
        if (w > bw) { bw = w; bt = mv[2]; }
    }
    physical = (u8)(wp > ws || (wp == ws && r[S_ATK] >= r[S_SPA]));

#undef VAL
    /* write the fixed fields */
    wr16(o + LG_M_SPECIES, rd16(shown + S_ID));
    wr16(o + LG_M_BASE, rd16(r + S_ID));
    o[LG_M_TYPE1] = st->typeid[m->ty[0]];
    o[LG_M_TYPE2] = st->typeid[m->ty[1] == NONE ? m->ty[0] : m->ty[1]];
    for (i = 0; i < 4; i++) wr16(o + LG_M_MOVES + 2 * i, i < nch ? rd16(mvrec(st, chosen[i])) : 0);
    o[LG_M_ROLE] = role;
    o[LG_M_FLAGS] = m->flags;
    o[LG_M_IV] = st->t[H_IV];
    wr16(o + LG_M_EV, rd16(st->t + H_EV));
    o[LG_M_FORM] = shown[S_FORM];
    o[LG_M_NATURE] = NONE;
    o[LG_M_ABSLOT] = NONE;
    o[LG_M_TERA] = NONE;

    /* item (PsyMew choose_item order: first three general items, type items of its attacking STAB types, the rest) */
    if (st->flags & F_ITEMS) {
        const u8 *it = st->items;
        u8 nh = it[0], nt = it[1], av = it[2];
        u16 avid = av != NONE ? rd16(it + 4 + 2 * av) : 0;
        u16 opts[24];
        u8 no = 0, allatk = 1, lim = (st->req[LG_RQ_FLAGS] & LG_RF_ITEMCLAUSE) ? 1 : 2, pass;
        for (i = 0; i < nch; i++)
            if (mvrec(st, chosen[i])[3] == 2) allatk = 0;
        for (pass = 0; pass < 3; pass++) {
            u8 j, cnt = pass == 0 ? nh : pass == 1 ? 3 : nt;
            for (j = 0; j < cnt; j++) {
                u16 id;
                u8 x, ok = 1, c = 0;
                if (pass == 0) id = rd16(it + 4 + 2 * j);
                else if (pass == 2) id = rd16(it + 4 + 2 * (nh + j));
                else {
                    u8 t = m->stab[j], y, has = 0;
                    if (t == NONE) continue;
                    for (y = 0; y < nch; y++) {
                        const u8 *mv = mvrec(st, chosen[y]);
                        if (mv[3] != 2 && mv[2] == t) has = 1;
                    }
                    if (!has) continue;
                    for (y = 0; y < 2; y++) {
                        u8 z, ok2 = 1, c2 = 0;
                        u16 tid = rd16(it + 4 + 2 * (nh + nt) + 4 * t + 2 * y);
                        if (!tid) continue;
                        for (z = 0; z < no; z++) if (opts[z] == tid) ok2 = 0;
                        for (z = 0; z < st->ntitems; z++) if (st->titems[z] == tid) c2++;
                        for (z = 0; z < st->req[LG_RQ_NEXIT] && z < 6; z++)
                            if (rd16(st->req + LG_RQ_EXIT + 2 * z) == tid) ok2 = 0;
                        if (ok2 && c2 < lim && no < 24) opts[no++] = tid;
                    }
                    continue;
                }
                if (!id) continue;
                for (x = 0; x < no; x++) if (opts[x] == id) ok = 0;
                if (id == avid && !allatk) ok = 0;
                for (x = 0; x < st->ntitems; x++) if (st->titems[x] == id) c++;
                for (x = 0; x < st->req[LG_RQ_NEXIT] && x < 6; x++)
                    if (rd16(st->req + LG_RQ_EXIT + 2 * x) == id) ok = 0;
                if (ok && c < lim && no < 24) opts[no++] = id;
            }
        }
        if (no) {
            u16 id = opts[rand_below(st, no < 4 ? no : 4)];
            wr16(o + LG_M_ITEM, id);
            if (st->ntitems < LG_MAX_MEMBERS) st->titems[st->ntitems++] = id;
        }
    }
    /* ability */
    if (st->flags & F_FREEAB) {
        u8 np = st->abil[0], ns = st->abil[1];
        u8 n = physical ? np : ns;
        if (n) wr16(o + LG_M_ABILITY, rd16(st->abil + 2 + 2 * ((physical ? 0 : np) + rand_below(st, n))));
    } else if (st->flags & F_ABIL) {
        u8 n = 0;
        for (i = 0; i < 3; i++) if (rd16(r + S_OWN + 2 * i)) n++;
        if (n) wr16(o + LG_M_ABILITY, rd16(r + S_OWN + 2 * rand_below(st, n)));
    }
    if (st->flags & F_ABIL) {
        wr16(o + LG_M_ABNAT, rd16(r + (physical ? S_NATP_ID : S_NATS_ID)));
        o[LG_M_ABSLOT] = r[physical ? S_NATP_SLOT : S_NATS_SLOT];
    }
    /* nature: PsyMew choose_spread */
    if (st->flags & F_NATURE) {
        u8 fast = (u8)(r[S_SPE] >= 70);
        u32 hi = wp > ws ? wp : ws, lo = wp > ws ? ws : wp;
        u8 mixed = (u8)(hi > 0 && lo * 5u >= hi * 3u);
        o[LG_M_NATURE] = mixed ? (physical ? (fast ? 11 : 1) : (fast ? 14 : 16))
                               : (physical ? (fast ? 13 : 3) : (fast ? 10 : 15));
    }
    /* tera type (Gen 9) */
    if (st->flags & F_TERA) {
        if (bt != NONE && role < 2 && popcnt(weak) < 4) {
            tera = bt;
        } else {
            int bs = -1000;
            u8 t, a, bestt = 0, near = NONE;
            int nears = -1000;
            for (t = 0; t < st->ntypes; t++) {
                int sc = 0;
                for (a = 0; a < st->ntypes; a++) {
                    u8 c = eff(st, a, t);
                    if (c == 1) sc -= 3;
                    if (c >= 2) { sc += 1; if ((weak >> a) & 1u) sc += 2; }
                }
                if (t == bt) sc += 1;
                if (sc > bs) { bs = sc; bestt = t; }
            }
            for (t = 0; t < st->ntypes; t++) {
                int sc = 0;
                u8 own = 0;
                for (i = 0; i < nch; i++) {
                    const u8 *mv = mvrec(st, chosen[i]);
                    if (mv[3] != 2 && mv[2] == t) own = 1;
                }
                if (!own) continue;
                for (a = 0; a < st->ntypes; a++) {
                    u8 c = eff(st, a, t);
                    if (c == 1) sc -= 3;
                    if (c >= 2) { sc += 1; if ((weak >> a) & 1u) sc += 2; }
                }
                if (t == bt) sc += 1;
                if (sc >= bs - 2 && sc > nears) { nears = sc; near = t; }
            }
            tera = near != NONE ? near : bestt;
        }
        o[LG_M_TERA] = st->typeid[tera];
    }
    /* Gen 1 disguise stats at the requested level: pokered CalcStat, DV 15, Stat Exp 65535, cap 999 */
    if (m->flags & 1) {
        u16 lv = st->req[LG_RQ_LEVEL] ? st->req[LG_RQ_LEVEL] : 100;
        const u8 bs5[5] = {r[S_HP], r[S_ATK], r[S_DEF], r[S_SPE], r[S_SPA]};
        for (i = 0; i < 5; i++) {
            u32 x = ((u32)(bs5[i] + 15) * 2u + 63u) * lv, q = 0;
            int b;
            for (b = 11; b >= 0; b--)
                if (x >= ((u32)100 << b)) { x -= (u32)100 << b; q |= (u32)1 << b; }
            q += i == 0 ? lv + 10u : 5u;
            if (q > 999) q = 999;
            wr16(o + LG_M_STATS + 2 * i, (u16)q);
        }
    }
    st->nmem++;
#undef CHOSEN
#undef TAKE
}

static void own_member(St *st, u16 idx, u8 flags) {
    Mem m;
    const u8 *r = sprec(st, idx);
    m.sp = idx; m.shown = idx; m.flags = flags;
    m.ty[0] = r[S_T1]; m.ty[1] = r[S_T2];
    m.stab[0] = r[S_T1]; m.stab[1] = r[S_T2]; m.stab[2] = NONE;
    mark_used(st, idx);
    build_member(st, &m);
}

static void sel(St *st, u8 pk, u8 pt, u8 nomew, u16 win) {
    st->pk = pk; st->pt = pt; st->nomew = nomew; st->win = win;
    st->role = NONE; st->primcap = 0;
}

int lg_generate(const void *tables, const void *req, void *out, lg_rng_fn rng, void *rng_ctx) {
    St st;
    const u8 *t = (const u8 *)tables;
    const u8 *q = (const u8 *)req;
    u8 size, theme, partner, i, gen1d;
    u16 n;

    if (t[0] != 'L' || t[1] != 'G' || t[2] != 'T' || t[3] != '1') return LG_ERR_TABLE;
    st.t = t; st.req = q; st.out = (u8 *)out;
    st.gen = t[H_GEN]; st.flags = t[H_FLAGS]; st.ntypes = t[H_NTYPES];
    st.nsp = rd16(t + H_NSP); st.nmv = rd16(t + H_NMV); st.ndmg = rd16(t + H_NDMG);
    st.sp = t + rd16(t + H_OSP); st.mv = t + rd16(t + H_OMV); st.chart = t + rd16(t + H_OCHART);
    st.se = t + rd16(t + H_OSE); st.typeid = t + rd16(t + H_OTYPEID); st.items = t + rd16(t + H_OITEMS);
    st.abil = t + rd16(t + H_OABIL); st.extra = t + rd16(t + H_OEXTRA);
    st.nmem = 0; st.nused = 0; st.ntitems = 0;
    for (i = 0; i < 32; i++) st.prim[i] = 0;
    st.mewtwo = 0xFFFF; st.mew = 0xFFFF;
    if (st.flags & F_GEN1) { st.mewtwo = rd16(st.extra); st.mew = rd16(st.extra + 2); }
    st.s = rng ? rng(rng_ctx) : rd32(q + LG_RQ_SEED);
    if (!st.s) st.s = 0x6C8E9CF5u;
    for (i = 0; i < 8; i++) (void)next32(&st);   /* warm-up: spreads nearby seeds apart */

    size = q[LG_RQ_SIZE];
    if (size < 1 || size > LG_MAX_MEMBERS) return LG_ERR_REQ;
    theme = type_index(&st, q[LG_RQ_THEME]);
    partner = type_index(&st, q[LG_RQ_PARTNER]);
    if (theme == 0xFE) return LG_ERR_REQ;
    if (partner == 0xFE) partner = NONE;
    gen1d = (u8)((st.flags & F_GEN1) && (q[LG_RQ_FLAGS] & LG_RF_DISGUISE));

    if (q[LG_RQ_MODE] == 1) {
        /* facility single sets: uniform over the 300 best-rated fully evolved species */
        sel(&st, PK_ALL, NONE, 0, 300);
        setup_pool(&st);
        for (i = 0; i < size; i++) {
            u16 idx = pick(&st);
            if (idx == 0xFFFF) break;
            own_member(&st, idx, 0);
        }
        return st.nmem;
    }
    if (theme != NONE) {
        /* themed team: MultiBot role plan over the best 30 of the theme pool */
        u16 pool;
        sel(&st, PK_THEME, theme, 0, 30);
        pool = setup_pool(&st);
        for (i = 0; i < size; i++) {
            u8 plan = i < 2 ? 0 : i < 4 ? 1 : (u8)(i - 2), a;
            u16 idx;
            st.role = plan;
            if (!scan(&st, 0xFFFF)) {
                for (a = 0; a < 4; a++) { st.role = a; if (scan(&st, 0xFFFF)) break; }
                if (a == 4) break;
            }
            idx = pick(&st);
            own_member(&st, idx, (u8)((st.gen >= 2 && pool < 6 && sprec(&st, idx)[S_T2] != NONE) ? 4 : 0));
        }
        st.role = NONE;
        if (st.nmem < size && gen1d) {
            u8 j;
            for (j = 0; st.nmem < size && j < LG_MAX_MEMBERS; j++) {
                Mem m;
                u16 sprite = 0xFFFF;
                const u8 *sr;
                u8 other = NONE, tier;
                for (tier = 0; tier < 3 && sprite == 0xFFFF; tier++) {
                    if (tier == 0) sel(&st, PK_THEME, theme, 1, 0xFFFF);
                    else if (tier == 1) { if (partner == NONE || partner == theme) continue; sel(&st, PK_THEME, partner, 1, 0xFFFF); }
                    else sel(&st, PK_ALL, NONE, 1, 0xFFFF);
                    st.strong = 0;
                    if (tier == 1) {
                        /* partner tier: species with the partner type but not the theme type */
                        u16 k2 = 0, x, nth;
                        for (x = 0; x < st.nsp; x++)
                            if (in_pool(&st, x) && !has_type(sprec(&st, x), theme) && !is_used(&st, x)) k2++;
                        if (!k2) continue;
                        nth = rand_below(&st, k2);
                        for (x = 0; x < st.nsp; x++)
                            if (in_pool(&st, x) && !has_type(sprec(&st, x), theme) && !is_used(&st, x)) {
                                if (!nth) { sprite = x; break; }
                                nth--;
                            }
                    } else {
                        sprite = pick(&st);
                    }
                }
                m.sp = (j & 1) ? st.mew : st.mewtwo;
                if (sprite == 0xFFFF) sprite = m.sp;
                sr = sprec(&st, sprite);
                if (partner != NONE && partner != theme && has_type(sr, partner)) other = partner;
                else if (sr[S_T1] != theme) other = sr[S_T1];
                else if (sr[S_T2] != NONE && sr[S_T2] != theme) other = sr[S_T2];
                else if (partner != theme) other = partner;
                m.shown = sprite; m.flags = 1;
                m.ty[0] = theme; m.ty[1] = other;
                m.stab[0] = theme; m.stab[1] = other; m.stab[2] = NONE;
                mark_used(&st, sprite);
                build_member(&st, &m);
            }
        } else if (st.nmem < size) {
            /* off-type fill: the strongest species without the theme type, each with its best theme move first */
            u8 need = (u8)(size - st.nmem);
            sel(&st, PK_NOTTHEME, theme, 0, (u16)(need + 4));
            setup_pool(&st);
            for (i = 0; i < need; i++) {
                Mem m;
                const u8 *r;
                u16 idx = pick(&st);
                if (idx == 0xFFFF) break;
                r = sprec(&st, idx);
                m.sp = idx; m.shown = idx; m.flags = 2;
                m.ty[0] = r[S_T1]; m.ty[1] = r[S_T2];
                m.stab[0] = theme; m.stab[1] = r[S_T1]; m.stab[2] = r[S_T2];
                mark_used(&st, idx);
                build_member(&st, &m);
            }
        }
        return st.nmem;
    }
    /* mixed team: PsyMew pick_team (at most two per primary type) over the best 40 */
    n = gen1d ? (u16)(1 + rand_below(&st, 2)) : size;
    if (n > size) n = size;
    sel(&st, PK_ALL, NONE, gen1d, 40);
    setup_pool(&st);
    for (i = 0; i < n; i++) {
        u16 idx;
        st.primcap = 1;
        if (!scan(&st, 0xFFFF)) st.primcap = 0;
        idx = pick(&st);
        if (idx == 0xFFFF) break;
        st.prim[sprec(&st, idx)[S_T1]]++;
        own_member(&st, idx, 0);
    }
    st.primcap = 0;
    if (gen1d) {
        u8 nr = st.extra[4], j;
        u32 usedp = 0;
        for (i = 0; i < st.nmem; i++) usedp |= (u32)1 << sprec(&st, st.used[i])[S_T1];
        for (j = 0; st.nmem < size && j < LG_MAX_MEMBERS; j++) {
            Mem m;
            u8 x, k = 0, a = 0, b = 0, nth;
            u16 sprite;
            for (x = 0; x < nr; x++) if (!is_used(&st, rd16(st.extra + 5 + 2 * x))) k++;
            if (k) {
                nth = (u8)rand_below(&st, k);
                sprite = 0;
                for (x = 0; x < nr; x++)
                    if (!is_used(&st, rd16(st.extra + 5 + 2 * x))) {
                        if (!nth) { sprite = rd16(st.extra + 5 + 2 * x); break; }
                        nth--;
                    }
            } else {
                sprite = rd16(st.extra + 5 + 2 * rand_below(&st, nr));
            }
            k = 0;
            for (x = 0; x < st.ntypes; x++) if (!((usedp >> x) & 1u)) k++;
            if (k) {
                nth = (u8)rand_below(&st, k);
                for (x = 0; x < st.ntypes; x++)
                    if (!((usedp >> x) & 1u)) { if (!nth) { a = x; break; } nth--; }
            } else {
                a = (u8)rand_below(&st, st.ntypes);
            }
            usedp |= (u32)1 << a;
            nth = (u8)rand_below(&st, (u16)(st.ntypes - 1));
            b = nth < a ? nth : (u8)(nth + 1);
            m.sp = (j & 1) ? st.mew : st.mewtwo;
            m.shown = sprite; m.flags = 1;
            m.ty[0] = a; m.ty[1] = b;
            m.stab[0] = a; m.stab[1] = b; m.stab[2] = NONE;
            mark_used(&st, sprite);
            build_member(&st, &m);
        }
    }
    return st.nmem;
}
