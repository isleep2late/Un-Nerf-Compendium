"""UNTESTED DRAFT (2026-12-02, lane K1). Block CHOICES for Heart & Soul 2.0.6, SoulGold GBA 1.1.4 and Elite Redux 2.65b2:
all three starters and both of every either/or gift or fossil, OPTIONAL and quiet (owner answers 5, 18 and 18b): nothing
is forced, the rival's team is unchanged, a declined offer costs nothing.

Every site is read from the hack's own scripts (map tables walked with lane H2's walker on the Emerald layout, command
lengths from each hack's own event.inc, k1lib.py); the bytes each site expects are checked before it is changed.

Shapes (lane X1's names):
  BALLS  the starter balls stay on the table. Talking to a ball after the choice runs its offer (Yes/No); taken, the
         ball is removed (removeobject sets its own hide flag). Heart & Soul: Elm's lab (each ball's
         'goto_if_set FLAG_SYS_POKEMON_GET' now leads to the offer; the police episode no longer hides the stolen
         ball). Elite Redux: Birch's postgame Johto balls (each ball's 'goto_if_ge ..JOHTO_STARTER_STATE, 6' leads to
         the offer).
  OFFER  no ball is left to talk to: right after the hack's own gift each other option is offered once (Yes/No).
         SoulGold: Elm's lab (a native starter screen: the other two Johto starters after it); Heart & Soul and
         SoulGold: Steven's Hoenn starters in Saffron's Silph Co (Kanto); Elite Redux: Birch's bag (the other two of
         the chosen region or type, from the hack's own GetStarterPokemon at run time) and the Mirage Tower fossils
         on Route 111 (the other fossil before the tower falls).
Gifts use the hack's own give command bytes (createmon / givemon) with only the species changed; VAR_RESULT 2 (no
room) shows the game's own "no more room" text; an item uses the game's own obtain-item std and, when the bag is
full, the game's own bag-full text."""
import struct

import k1lib as K
import g3text

GBA = K.GBA


class ChError(Exception):
    pass


def b_(*xs):
    return "\t.byte " + ", ".join("0x%02X" % (x & 0xFF) for x in xs)


def h_(v):
    return [v & 0xFF, (v >> 8) & 0xFF]


def p_(t):
    return "\t.4byte %s" % (t if isinstance(t, str) else "0x%08X" % t)


def text(s):
    out = b""
    for i, part in enumerate(s.split("{V1}")):
        if i:
            out += b"\xfd\x02"
        out += g3text.enc(part, term=False)
    return out + b"\xff"


TXT = {"take": "Will you take {V1}\ntoo?", "got": "{V1} joined the team!", "pc": "{V1} was sent to the PC.",
       "item": "Will you take the {V1}\ntoo?"}


def find_text_loadword(rom, needle):
    """the address a 'loadword 0, <text>; callstd 4' loads, where the text holds needle (the game's own text)."""
    import re
    n = g3text.enc(needle, term=False)
    for m in re.finditer(rb"\x0f\x00(....)\x09\x04", rom[:0x1000000], re.S):
        p = struct.unpack("<I", m.group(1))[0] - GBA
        if 0 <= p < len(rom) - 80 and n in rom[p:p + 80].split(b"\xff")[0]:
            return GBA + p
    return None


class Choices:
    def __init__(self, hk):
        self.hk, self.rom, self.key = hk, hk.rom, hk.key
        self.lines, self.sites, self.events, self.n = [], [], [], 0
        self.subs = {}
        K.setup(self.key, self.rom)
        self.maps = K.maps(self.rom, int(hk.d.rs["gMapGroups"]["addr"], 16))
        self.idx = {(g, n): h for g, n, h in self.maps}
        self.noroom = find_text_loadword(self.rom, "no more room for")
        if not self.noroom:
            raise ChError("%s: the game's 'no more room for' text not found" % self.key)
        self.spn = {v: k for k, v in hk.d.c["species"].items()}

    def lab(self, p):
        self.n += 1
        return "ch_%s%d" % (p, self.n)

    def name(self, sp):
        return self.spn.get(sp, str(sp)).replace("SPECIES_", "")

    # --------------------------------------------------------- site helpers (checked against the ROM)
    def expect(self, off, pre, what):
        if self.rom[off:off + len(pre)] != pre:
            raise ChError("%s: %s: bytes at 0x%X are %s, expected %s" % (self.key, what, off,
                                                                       self.rom[off:off + len(pre)].hex(), pre.hex()))

    def goto_site(self, off, n, label, what):
        self.sites.append({"kind": "script", "off": off, "len": n, "label": label, "pre": bytes(self.rom[off:off + n]),
                           "what": what})

    def ptr_site(self, off, label, what):
        self.sites.append({"kind": "ptr", "off": off, "label": label, "pre": bytes(self.rom[off:off + 4]), "what": what})

    def raw_site(self, off, post, what):
        self.sites.append({"kind": "raw", "off": off, "pre": bytes(self.rom[off:off + len(post)]), "post": post,
                           "what": what})

    def objects(self, g, n):
        return K.map_events(self.rom, self.idx[(g, n)])["objects"]

    def find_map(self, test):
        out = []
        for g, n, h in self.maps:
            try:
                ev = K.map_events(self.rom, h)
            except struct.error:
                continue
            r = test(g, n, ev)
            if r:
                out.append(r)
        return out

    def reach(self, s, limit=600):
        return [(o, op, b) for o, op, b in K.disasm(self.rom, s, limit) if b]

    def linear(self, s, n=40):
        out, o = [], s
        for _ in range(n):
            ln = K.L.cmd_len(self.rom, o)
            if not ln:
                break
            out.append((o, self.rom[o], bytes(self.rom[o:o + ln])))
            if self.rom[o] in (0x02, 0x03, 0x05):
                break
            o += ln
        return out

    # --------------------------------------------------------- the offer subroutine (returns VAR_RESULT 1 = given)
    def give_bytes(self, tmpl, sp):
        """the hack's own give command with the species replaced (createmon: +7; legacy givemon: +1)."""
        b = bytearray(tmpl)
        if b[0] == 0x23:
            struct.pack_into("<H", b, 7, sp)
        elif b[0] == 0x79:
            struct.pack_into("<H", b, 1, sp)
        else:
            raise ChError("not a give command: %s" % tmpl.hex())
        return bytes(b)

    def offer_mon(self, sp, tmpl):
        """subroutine: offer species sp (a constant, or a var >= 0x4000) with the hack's own give bytes."""
        k = (sp, tmpl)
        if k in self.subs:
            return self.subs[k]
        L = self.lab("o")
        self.lines += ["%s:" % L, b_(0x7D, 0, *h_(sp)), b_(0x0F, 0), p_("ch_t_take"), b_(0x09, 5),
                       b_(0x21, *h_(0x800D), 0, 0), b_(0x06, 1), p_(L + "_x"),
                       b_(*self.give_bytes(tmpl, sp)),
                       b_(0x21, *h_(0x800D), 2, 0), b_(0x06, 1), p_(L + "_f"),
                       b_(0x21, *h_(0x800D), 1, 0), b_(0x06, 1), p_(L + "_p"),
                       b_(0x0F, 0), p_("ch_t_got"), b_(0x09, 4), b_(0x05), p_(L + "_y"),
                       "%s_p:" % L, b_(0x0F, 0), p_("ch_t_pc"), b_(0x09, 4),
                       "%s_y:" % L, b_(0x68), b_(0x16, *h_(0x800D), 1, 0), b_(0x03),
                       "%s_f:" % L, b_(0x0F, 0), p_(self.noroom), b_(0x09, 4),
                       "%s_x:" % L, b_(0x68), b_(0x16, *h_(0x800D), 0, 0), b_(0x03)]
        self.subs[k] = L
        return L

    def ball_script(self, sp, tmpl):
        """a left-behind ball: offer; taken -> removeobject VAR_LAST_TALKED (sets the ball's own hide flag)."""
        L = self.lab("b")
        sub = self.offer_mon(sp, tmpl)
        self.lines += ["%s:" % L, b_(0x6A), b_(0x04), p_(sub), b_(0x21, *h_(0x800D), 1, 0), b_(0x06, 5), p_(L + "_r"),
                       b_(0x53, *h_(0x800F)), "%s_r:" % L, b_(0x6C), b_(0x02)]
        return L

    # --------------------------------------------------------- shared readers
    def createmon_groups(self, s, level=None):
        """[(give_off, give_bytes, species)] of constant-species gives reached from s."""
        out = []
        for o, op, b in self.reach(s):
            g = K.givemon_of(self.rom, o, op, b)
            if g and g[0] < 0x4000 and (level is None or g[1] == level):
                out.append((o, b, g[0]))
        return sorted(set(out))

    def offer_after_gives(self, s, what):
        """OFFER: each branch 'give; call <gift std>; goto <after>' -> after its own gift, the others are offered."""
        gs = self.createmon_groups(s)
        lv = {}
        for o, b, sp in gs:
            lv.setdefault(K.givemon_of(self.rom, o, self.rom[o], b)[1], []).append((o, b, sp))
        grp = max(lv.values(), key=len)
        if len(grp) < 2 or len({x[2] for x in grp}) != len(grp):
            raise ChError("%s: %s: no either/or group (%s)" % (self.key, what, gs))
        rows = []
        for o, b, sp in grp:
            lin = self.linear(o, 4)
            gt = [c for c in lin[1:4] if c[1] == 0x05]
            if not gt:
                raise ChError("%s: %s: no goto after the gift at 0x%X" % (self.key, what, o))
            go, _, gb = gt[0]
            cont = struct.unpack_from("<I", gb, 1)[0]
            L = self.lab("a")
            self.lines += ["%s:" % L]
            for o2, b2, sp2 in grp:
                if sp2 != sp:
                    self.lines += [b_(0x04), p_(self.offer_mon(sp2, b2))]
            self.lines += [b_(0x05), p_(cont)]
            self.goto_site(go, 5, L, "%s: after the hack's own %s gift (0x%07X) the others are offered" % (
                what, self.name(sp), GBA + o))
            rows.append(self.name(sp))
        self.events.append({"event": what, "shape": "OFFER", "options": rows,
                            "level": K.givemon_of(self.rom, grp[0][0], self.rom[grp[0][0]], grp[0][1])[1],
                            "script": "0x%07X" % (GBA + s)})

    def silph_hoenn(self):
        """Heart & Soul / SoulGold: Steven's Hoenn starter choice in Saffron's Silph Co (multichoice, three gives)."""
        def test(g, n, ev):
            for e in ev["objects"]:
                if e["script"] is None:
                    continue
                gs = self.createmon_groups(e["script"], 5)
                names = {self.name(x[2]) for x in gs}
                if {"TREECKO", "TORCHIC", "MUDKIP"} <= names:
                    return (g, n, e)
        hits = self.find_map(test)
        if len(hits) != 1:
            raise ChError("%s: Silph Co Hoenn starter event: %d candidates" % (self.key, len(hits)))
        g, n, e = hits[0]
        self.offer_after_gives(e["script"], "Kanto: Steven's Hoenn starters, Silph Co (map %d.%d, object %d)" % (
            g, n, e["localId"]))

    # --------------------------------------------------------- Heart & Soul
    def hns_elm(self):
        fl = self.hk.d.c["flags"]
        got = fl["FLAG_SYS_POKEMON_GET"]

        def test(g, n, ev):
            balls = []
            for e in ev["objects"]:
                s = e["script"]
                if s is not None and self.rom[s] == 0x6A and self.rom[s + 1] == 0x2B and \
                        struct.unpack_from("<H", self.rom, s + 2)[0] == got and self.rom[s + 4:s + 6] == b"\x06\x01":
                    sp = [struct.unpack_from("<H", b, 3)[0] for o, op, b in self.reach(s, 120)
                          if op == 0x16 and struct.unpack_from("<H", b, 1)[0] == 0x4002]
                    if sp:
                        balls.append((e, sp[0]))
            return (g, n, ev, balls) if len(balls) == 3 else None
        hits = self.find_map(test)
        if len(hits) != 1:
            raise ChError("heart-and-soul: Elm's lab: %d candidate maps" % len(hits))
        g, n, ev, balls = hits[0]
        # the hack's own starter give (createmon with species = PLAYER_STARTER_SPECIES / VAR_TEMP_2), first one
        tm = []
        for e, sp in balls:
            for o, op, b in self.reach(e["script"]):
                gm = K.givemon_of(self.rom, o, op, b)
                if gm and gm[0] == 0x4002 and gm[1] == 5:
                    tm.append((o, b))
        if not tm:
            raise ChError("heart-and-soul: Elm's lab: the starter give not found")
        tmpl = sorted(set(tm))[0][1]
        rows = []
        for e, sp in balls:
            L = self.ball_script(sp, tmpl)
            self.ptr_site(e["script"] + 6, L, "Elm's lab ball %s: after the choice ('goto_if_set FLAG_SYS_POKEMON_GET') "
                                              "-> its offer" % self.name(sp))
            rows.append(self.name(sp))
        # the police episode hides the ball the rival stole: those setflags are nopped (the ball stays)
        ball_flags = {e["flag"] for e, sp in balls}
        hidden = set()
        for ms in ev["mapscripts"]:
            for o, op, b in self.reach(ms["script"], 400):
                if op == 0x29 and struct.unpack_from("<H", b, 1)[0] in ball_flags and o not in hidden:
                    hidden.add(o)
        if len(hidden) != 3:
            raise ChError("heart-and-soul: Elm's lab: %d ball hide setflags in the map scripts (expected 3)" % len(hidden))
        for o in sorted(hidden):
            self.raw_site(o, b"\x00\x00\x00", "Elm's lab police episode: setflag 0x%X (the stolen ball's hide flag) -> "
                                              "nop, the ball stays" % struct.unpack_from("<H", self.rom, o + 1)[0])
        self.events.append({"event": "Elm's lab starters (map %d.%d)" % (g, n), "shape": "BALLS", "options": rows,
                            "level": 5, "give": "the hack's own starter createmon (0x%07X) with the ball's species" %
                                                (GBA + sorted(set(tm))[0][0]),
                            "balls": ["0x%07X" % (GBA + e["script"]) for e, sp in balls],
                            "police_nops": ["0x%07X" % (GBA + o) for o in sorted(hidden)]})

    # --------------------------------------------------------- SoulGold
    def sg_elm(self):
        """SoulGold's lab has one object at the table; its script runs a native starter screen (callnative + waitstate)
        and shows the chosen species from a var (showmonpic VAR). After the native sequence's last callnative, the
        other two Johto starters are offered, with SoulGold's own level-5 createmon bytes for each species."""
        johto = [self.hk.d.c["species"]["SPECIES_" + x] for x in ("CHIKORITA", "CYNDAQUIL", "TOTODILE")]

        def test(g, n, ev):
            for e in ev["objects"]:
                s = e["script"]
                if s is None:
                    continue
                cmds = self.reach(s, 200)
                pics = [(o, struct.unpack_from("<H", b, 1)[0]) for o, op, b in cmds if op == 0x75
                        and struct.unpack_from("<H", b, 1)[0] >= 0x4000]
                waits = [o for o, op, b in cmds if op == 0x27]
                if pics and waits and any(op == 0x23 for o, op, b in cmds):
                    return (g, n, e, pics[0], cmds)
        hits = [h for h in self.find_map(test) if h[0] == 1 and h[1] == 0]
        if len(hits) != 1:
            raise ChError("soulgold-gba: Elm's lab (map 1.0, as in Heart & Soul): %d candidates" % len(hits))
        g, n, e, (po, var), cmds = hits[0]
        # the end of the first-time sequence: 'callnative X; release; end' after the showmonpic
        tail = [o for o, op, b in cmds if op == 0x23 and o > po and self.rom[o + 5:o + 7] == b"\x6c\x02"]
        if len(tail) != 1:
            raise ChError("soulgold-gba: Elm's lab: %d 'callnative; release; end' tails" % len(tail))
        t = tail[0]
        # SoulGold's own level-5 gives of each Johto starter (createmon, constant species)
        tm = {}
        import re
        cm = struct.pack("<I", K.ST["createmon"])
        for m in re.finditer(re.escape(b"\x23" + cm), self.rom[:0x1000000]):
            o = m.start()
            sp, lv = struct.unpack_from("<HH", self.rom, o + 7)
            if sp in johto and lv == 5 and sp not in tm:
                tm[sp] = bytes(self.rom[o:o + K.cmd_len(self.rom, o)])
        if set(tm) != set(johto):
            raise ChError("soulgold-gba: SoulGold's own level-5 gives of the Johto starters: %s" % sorted(tm))
        L = self.lab("w")
        self.lines += ["%s:" % L, b_(*self.rom[t:t + 5])]
        for sp in johto:
            self.lines += [b_(0x21, *h_(var), *h_(sp)), b_(0x06, 1), p_("%s_%d" % (L, sp)),
                           b_(0x04), p_(self.offer_mon(sp, tm[sp])), "%s_%d:" % (L, sp)]
        self.lines += [b_(0x05), p_(GBA + t + 5)]
        self.goto_site(t, 5, L, "Elm's lab: after the native starter screen's sequence (callnative 0x%08X), the other "
                                "Johto starters are offered" % struct.unpack_from("<I", self.rom, t + 1)[0])
        self.events.append({"event": "Elm's lab starters (map %d.%d, native starter screen)" % (g, n), "shape": "OFFER",
                            "options": [self.name(x) for x in johto], "chosen_var": "0x%04X" % var, "level": 5,
                            "site": "0x%07X" % (GBA + t)})

    # --------------------------------------------------------- Elite Redux
    def er_bag(self, gsp_addr):
        v = self.hk.d.c["vars"]
        gen, smon = v["VAR_STARTER_GEN"], v["VAR_STARTER_MON"]

        def test(g, n, ev):
            for e in ev["objects"]:
                s = e["script"]
                if s is None:
                    continue
                lin = self.linear(s, 30)
                for i, (o, op, b) in enumerate(lin[:-2]):
                    if op == 0x19 and b[1:5] == struct.pack("<HH", 0x800A, gen) and lin[i + 1][1] == 0x25 and \
                            lin[i + 2][1] == 0x27 and lin[i + 3][1] == 0x4F:
                        return (g, n, e, lin[i + 3][0], len(lin[i + 3][2]))
        hits = self.find_map(test)
        if len(hits) != 1:
            raise ChError("elite-redux: Birch's bag: %d candidates" % len(hits))
        g, n, e, at, ln = hits[0]
        tmpl = b"\x79" + struct.pack("<HHH", 0x8004, 5, 0) + b"\x00" * 9   # givemon VAR_0x8004, 5, ITEM_NONE
        L = self.lab("w")
        self.lines += ["%s:" % L, b_(0x19, *h_(0x800A), *h_(gen))]
        for i in range(3):
            self.lines += [b_(0x21, *h_(smon), i, 0), b_(0x06, 1), p_("%s_%d" % (L, i)),
                           b_(0x16, *h_(0x8005), i, 0), b_(0x23), p_("ch_er_starter"),
                           b_(0x04), p_(self.offer_mon(0x8004, tmpl)), "%s_%d:" % (L, i)]
        self.lines += [b_(*self.rom[at:at + ln]), b_(0x05), p_(GBA + at + ln)]
        self.goto_site(at, ln, L, "Birch's bag: after ChooseStarter and the first battle, the other two starters of the "
                                  "chosen region/type are offered (species from the hack's own GetStarterPokemon)")
        self.events.append({"event": "Birch's bag (map %d.%d, Route 101)" % (g, n), "shape": "OFFER",
                            "options": "the other two of GetStarterPokemon(0..2) for VAR_STARTER_GEN 0x%04X" % gen,
                            "level": 5, "GetStarterPokemon": "0x%08X" % gsp_addr, "site": "0x%07X" % (GBA + at)})

    def er_johto_balls(self):
        v = self.hk.d.c["vars"]
        st = v["VAR_DEX_UPGRADE_JOHTO_STARTER_STATE"]

        def test(g, n, ev):
            balls = []
            for e in ev["objects"]:
                s = e["script"]
                if s is None:
                    continue
                if self.rom[s] == 0x6C and self.rom[s + 1:s + 6] == b"\x21" + struct.pack("<HH", st, 6) and \
                        self.rom[s + 6:s + 8] == b"\x06\x04":
                    pics = [struct.unpack_from("<H", b, 1)[0] for o, op, b in self.linear(s, 12) if op == 0x75]
                    if pics:
                        balls.append((e, pics[0]))
            return (g, n, balls) if len(balls) == 3 else None
        hits = self.find_map(test)
        if len(hits) != 1:
            raise ChError("elite-redux: Birch's Johto balls: %d candidate maps" % len(hits))
        g, n, balls = hits[0]
        rows = []
        for e, sp in balls:
            gives = self.createmon_groups(e["script"], 5)
            own = [b for o, b, s2 in gives if s2 == sp]
            if not own:
                raise ChError("elite-redux: Johto ball %s: its own givemon not found" % self.name(sp))
            L = self.ball_script(sp, own[0])
            self.ptr_site(e["script"] + 8, L, "Birch's lab Johto ball %s: after the choice ('goto_if_ge "
                                              "VAR_DEX_UPGRADE_JOHTO_STARTER_STATE, 6') -> its offer" % self.name(sp))
            rows.append(self.name(sp))
        self.events.append({"event": "Birch's lab postgame Johto starters (map %d.%d)" % (g, n), "shape": "BALLS",
                            "options": rows, "level": 5})

    def er_mirage(self):
        import x3data
        it = x3data.proto_enum("ItemEnum.proto", "ITEM_")      # Elite Redux: item ids from its er-config protos
        root, claw = it["ITEM_ROOT_FOSSIL"], it["ITEM_CLAW_FOSSIL"]
        bagfull = find_text_loadword(self.rom, "BAG is full") or find_text_loadword(self.rom, "Bag is full")
        if not bagfull:
            raise ChError("elite-redux: the game's bag-full text not found")

        def test(g, n, ev):
            out = []
            for e in ev["objects"]:
                s = e["script"]
                if s is None:
                    continue
                lin = self.linear(s, 16)
                for i, (o, op, b) in enumerate(lin[:-4]):
                    if op == 0x1A and b[1:3] == b"\x00\x80" and struct.unpack_from("<H", b, 3)[0] in (root, claw) and \
                            lin[i + 1][1] == 0x1A and lin[i + 2][2] == b"\x09\x00" and lin[i + 3][1] == 0x68 and \
                            lin[i + 4][1] == 0x29 and lin[i + 5][1] == 0x29:
                        out.append((e, struct.unpack_from("<H", b, 3)[0], lin[i + 4][0]))
            return (g, n, out) if len(out) == 2 and {x[1] for x in out} == {root, claw} else None
        hits = self.find_map(test)
        if len(hits) != 1:
            raise ChError("elite-redux: Mirage Tower fossils: %d candidate maps" % len(hits))
        g, n, out = hits[0]
        for e, item, at in out:
            other = claw if item == root else root
            L = self.lab("m")
            self.lines += ["%s:" % L, b_(0x80, 0, *h_(other)), b_(0x0F, 0), p_("ch_t_item"), b_(0x09, 5),
                           b_(0x21, *h_(0x800D), 0, 0), b_(0x06, 1), p_(L + "_x"),
                           b_(0x1A, *h_(0x8000), *h_(other)), b_(0x1A, *h_(0x8001), 1, 0), b_(0x09, 0),
                           b_(0x21, *h_(0x800D), 0, 0), b_(0x06, 5), p_(L + "_x"),
                           b_(0x0F, 0), p_(bagfull), b_(0x09, 4),
                           "%s_x:" % L, b_(0x68), b_(*self.rom[at:at + 6]), b_(0x05), p_(GBA + at + 6)]
            self.goto_site(at, 6, L, "Mirage Tower 4F: after taking item %d, the other fossil (%d) is offered before the "
                                     "tower falls" % (item, other))
        self.events.append({"event": "Route 111 Mirage Tower fossils (map %d.%d)" % (g, n), "shape": "OFFER",
                            "options": ["ROOT_FOSSIL", "CLAW_FOSSIL"], "bag_full": "the game's own text 0x%08X" % bagfull,
                            "note": "the Desert Underpass still gives its fossil later (the hack's own rule)"})

    # --------------------------------------------------------- build
    def build(self, gsp_addr=None):
        if self.key == "heart-and-soul":
            self.hns_elm()
            self.silph_hoenn()
        elif self.key == "soulgold-gba":
            self.sg_elm()
            self.silph_hoenn()
        else:
            self.er_bag(gsp_addr)
            self.er_johto_balls()
            self.er_mirage()
        lines = ["\t.align 2"] + self.lines
        for k, s in TXT.items():
            lines += ["ch_t_%s:" % k, b_(*text(s))]
        return lines
