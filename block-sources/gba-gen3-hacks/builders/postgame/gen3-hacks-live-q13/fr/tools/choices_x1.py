#!/usr/bin/env python3
"""X1 (v1.0.4 Quantization): block CHOICES for the FireRed-family hacks: the hack-specific starter and either/or
gift events, optional and quiet (owner answers 5 and 18): the unpicked ones stay and can be taken with A, nothing is
forced, the rival's team is unchanged.

Two shapes, both read from the hack's own map scripts (never a retail address alone):
  BALLS  the hack's starter balls stay on the table after the choice (the rival's too: its removeobject is nopped);
         talking to one after the choice offers that ball's Pokemon (Yes/No). Species = what the hack's own
         selection logic would give for that ball (evaluated from its script, or the ball's own species var).
  OFFER  a gift given by menu or by a step trigger (no ball to leave behind): right after the hack's own gift, each
         other option is offered once (Yes/No), same level and held item as the hack's own givemon.
A taken Pokemon goes to the party, or to the PC when the party is full (the game's givemon); when both are full the
offer says so and nothing is given.
"""
import struct
import h2lib as L

GBA = L.GBA
MARKER = b"IS2L-X1-CHOICES\0"


class X1Error(Exception):
    pass


# ---------------------------------------------------------------- tiny script assembler (two passes, labels)
class Asm:
    def __init__(self):
        self.items = []

    def raw(self, *bs):
        self.items.append(bytes(bs))
        return self

    def by(self, b):
        self.items.append(bytes(b))
        return self

    def lab(self, n):
        self.items.append(("L", n))
        return self

    def ptr(self, t):
        self.items.append(("P", t))
        return self

    def h(self, v):
        return self.by(struct.pack("<H", v))

    # commands
    def setvar(self, v, x): return self.raw(0x16).h(v).h(x)
    def copyvar(self, d, s): return self.raw(0x19).h(d).h(s)
    def compare(self, v, x): return self.raw(0x21).h(v).h(x)
    def goto(self, t): return self.raw(0x05).ptr(t)
    def call(self, t): return self.raw(0x04).ptr(t)
    def goto_if(self, c, t): return self.raw(0x06, c).ptr(t)
    def ret(self): return self.raw(0x03)
    def end(self): return self.raw(0x02)
    def lock(self): return self.raw(0x6A)
    def faceplayer(self): return self.raw(0x5A)
    def release(self): return self.raw(0x6C)
    def releaseall(self): return self.raw(0x6B)
    def closemessage(self): return self.raw(0x68)
    def checkflag(self, f): return self.raw(0x2B).h(f)
    def msgbox(self, t, std): return self.raw(0x0F, 0x00).ptr(t).raw(0x09, std)
    def removeobject(self, l): return self.raw(0x53).h(l)
    def bufferspecies(self, sv, sp): return self.raw(0x7D, sv).h(sp)
    def showmonpic(self, sp): return self.raw(0x75).h(sp).raw(10, 3)
    def hidemonpic(self): return self.raw(0x76)

    def size(self):
        return sum(4 if isinstance(i, tuple) and i[0] == "P" else (0 if isinstance(i, tuple) else len(i))
                   for i in self.items)

    def assemble(self, base):
        labs, o = {}, 0
        for i in self.items:
            if isinstance(i, tuple):
                if i[0] == "L":
                    if i[1] in labs:
                        raise X1Error("label %s twice" % i[1])
                    labs[i[1]] = base + o
                else:
                    o += 4
            else:
                o += len(i)
        out = bytearray()
        for i in self.items:
            if isinstance(i, tuple):
                if i[0] == "P":
                    t = i[1]
                    out += struct.pack("<I", labs[t] if isinstance(t, str) else t)
            else:
                out += i
        return bytes(out), labs


def text(s):
    """FireRed text: {P} = player, {S1} = STR_VAR_1, \n = new line, \f = new box."""
    out = bytearray()
    parts = s.replace("{P}", "\x01").replace("{S1}", "\x02").replace("\f", "\x03")
    for ch in parts:
        if ch == "\x01":
            out += b"\xfd\x01"
        elif ch == "\x02":
            out += b"\xfd\x02"
        elif ch == "\x03":
            out += b"\xfb"
        else:
            out += L.gencode(ch)[:-1]
    return bytes(out) + b"\xff"


TXT = {"take": "Will you take {S1}\ntoo?", "got": "{P} received {S1}!", "pc": "{S1} was sent to the PC.",
       "full": "There's no more room for\nPokémon!"}


# ---------------------------------------------------------------- reading the hack's scripts
def reach(rom, entry, limit=3000):
    return sorted((o, op, b) for o, op, b in L.disasm_script(rom, entry, limit=limit) if b)


def linear(rom, start, n=60):
    """commands in address order from start (no jumps followed)."""
    out, o = [], start
    for _ in range(n):
        ln = L.cmd_len(rom, o)
        if ln is None:
            break
        out.append((o, rom[o], bytes(rom[o:o + ln])))
        if rom[o] in (0x02, 0x03, 0x05):
            break
        o += ln
    return out


COND = {0: lambda a, b: a < b, 1: lambda a, b: a == b, 2: lambda a, b: a > b, 3: lambda a, b: a <= b,
        4: lambda a, b: a >= b, 5: lambda a, b: a != b}


def evaluate(rom, entry, vars_, stop_op, steps=400):
    """run the hack's own script statically (setvar/copyvar/compare/goto/call and branches; everything else is
    skipped) until command stop_op; returns (offset, bytes, vars) or None when it ends first."""
    v, o, stack, cmp = dict(vars_), entry, [], (0, 0)
    for _ in range(steps):
        op = rom[o]
        ln = L.cmd_len(rom, o)
        if ln is None:
            return None
        b = bytes(rom[o:o + ln])
        if op == stop_op:
            return o, b, v
        if op == 0x16:
            v[struct.unpack_from("<H", b, 1)[0]] = struct.unpack_from("<H", b, 3)[0]
        elif op == 0x19:
            v[struct.unpack_from("<H", b, 1)[0]] = v.get(struct.unpack_from("<H", b, 3)[0], 0)
        elif op == 0x21:
            cmp = (v.get(struct.unpack_from("<H", b, 1)[0], 0), struct.unpack_from("<H", b, 3)[0])
        elif op in (0x06, 0x07):
            if COND[b[1]](*cmp):
                if op == 0x07:
                    stack.append(o + ln)
                o = struct.unpack_from("<I", b, 2)[0] - GBA
                continue
        elif op in (0x04, 0x05):
            if op == 0x04:
                stack.append(o + ln)
            o = struct.unpack_from("<I", b, 1)[0] - GBA
            continue
        elif op == 0x03:
            if not stack:
                return None
            o = stack.pop()
            continue
        elif op in (0x02, 0x2B, 0x2C, 0x2D):     # end, or a flag test the static run cannot decide
            return None
        o += ln
    return None


def objects(rom, maps, g, n):
    idx = {(a, b): h for a, b, h in maps}
    return L.map_events(rom, idx[(g, n)])["objects"]


def givemons(cmds, const=True):
    return [(o, b) for o, op, b in cmds if op == 0x79 and (not const or struct.unpack_from("<H", b, 1)[0] < 0x4000)]


# ---------------------------------------------------------------- the block
class Choices:
    def __init__(self, hk, rom, maps, targets, sv):
        self.hk, self.rom, self.maps, self.targets, self.sv = hk, rom, maps, targets, sv
        self.a = Asm()
        self.sites = []          # (off, pre, post-callable(labs), what)
        self.events = []
        self.offers = {}         # givemon tail -> label of the offer subroutine
        self.n = 0

    def label(self, p):
        self.n += 1
        return "x%s%d" % (p, self.n)

    def offer_sub(self, tail):
        """subroutine: offer the species in self.sv (Yes/No), give it with the hack's own level/item bytes (tail =
        givemon bytes after the species). Returns VAR_RESULT 1 when given, 0 when not."""
        if tail in self.offers:
            return self.offers[tail]
        a, l = Asm(), self.label("o")
        a.lab(l).bufferspecies(0, self.sv).showmonpic(self.sv).msgbox("t_take", 5).hidemonpic()
        a.compare(0x800D, 0).goto_if(1, l + "_no")
        a.raw(0x79).h(self.sv).by(tail)
        a.compare(0x800D, 2).goto_if(1, l + "_full")
        a.compare(0x800D, 1).goto_if(1, l + "_pc")
        a.raw(0x31).h(0x13E).msgbox("t_got", 4).raw(0x32).closemessage().goto(l + "_yes")
        a.lab(l + "_pc").raw(0x31).h(0x13E).msgbox("t_got", 4).raw(0x32).msgbox("t_pc", 4).closemessage()
        a.lab(l + "_yes").setvar(0x800D, 1).ret()
        a.lab(l + "_full").msgbox("t_full", 4).closemessage()
        a.lab(l + "_no").setvar(0x800D, 0).ret()
        self.a.items += a.items
        self.offers[tail] = l
        return l

    def site(self, off, pre, post, what):
        if self.rom[off:off + len(pre)] != pre:
            raise X1Error("%s: bytes at 0x%X are %s, expected %s (%s)" % (self.hk, off, self.rom[off:off + len(pre)].hex(),
                                                                       pre.hex(), what))
        self.sites.append((off, pre, post, what))

    def goto_site(self, off, n, label, what):
        """replace n displaced command bytes at off with goto label (5 bytes + nops)."""
        pre = bytes(self.rom[off:off + n])
        self.site(off, pre, lambda labs, n=n, label=label: b"\x05" + struct.pack("<I", labs[label]) + b"\x00" * (n - 5), what)

    def nop_site(self, off, n, what):
        self.site(off, bytes(self.rom[off:off + n]), lambda labs, n=n: b"\x00" * n, what)

    def displace(self, entry):
        o, n = entry, 0
        while n < 5:
            ln = L.cmd_len(self.rom, o)
            if ln is None or self.rom[o] in (0x02, 0x03, 0x05, 0x08, 0x0C, 0x0D):
                raise X1Error("%s: cannot displace at 0x%X" % (self.hk, entry))
            o += ln
            n += ln
        for t in self.targets:
            if entry < t < entry + n:
                raise X1Error("%s: a script enters 0x%X inside the displaced bytes at 0x%X" % (self.hk, t, entry))
        return n

    def wrap_entry(self, entry, cond, extra_label, what):
        """at a script entry: `cond` true -> extra_label, else the displaced bytes and back."""
        n = self.displace(entry)
        w = self.label("w")
        a = self.a
        a.lab(w)
        cond(a, extra_label)
        a.by(self.rom[entry:entry + n]).goto(GBA + entry + n)
        self.goto_site(entry, n, w, what)

    # ------------------------------------------------------------ shapes
    def ball_extra(self, species_code, tail):
        """talk script of a left-behind ball: offer, and remove the ball when taken."""
        l = self.label("b")
        sub = self.offer_sub(tail)
        a = self.a
        a.lab(l).lock().faceplayer()
        species_code(a, l)
        a.lab(l + "_do").call(sub).compare(0x800D, 1).goto_if(5, l + "_rel").removeobject(0x800F)
        a.lab(l + "_rel").release().end()
        return l

    def offer_after(self, group, what):
        """group: [(givemon_off, givemon_bytes)] of one either/or event. After each branch's own gift (its first
        goto), the other options are offered, then the branch goes on."""
        tails = {b[3:] for o, b in group}
        sps = [struct.unpack_from("<H", b, 1)[0] for o, b in group]
        if len(set(sps)) != len(sps):
            raise X1Error("%s: %s repeats a species" % (self.hk, what))
        nm = L.species_names(self.rom)
        rows = []
        for (o, b), sp in zip(group, sps):
            gt = [c for c in linear(self.rom, o + 15) if c[1] == 0x05]
            if not gt:
                raise X1Error("%s: no goto after the gift at 0x%X" % (self.hk, o))
            go, _, gb = gt[0]
            cont = struct.unpack_from("<I", gb, 1)[0]
            l = self.label("a")
            a = self.a
            a.lab(l)
            for (o2, b2), sp2 in zip(group, sps):
                if sp2 != sp:
                    a.setvar(self.sv, sp2).call(self.offer_sub(b2[3:]))
            a.goto(cont)
            self.goto_site(go, 5, l, "%s: after %s (0x%X) offer the others" % (what, nm(sp), GBA + o))
            rows.append(nm(sp))
        self.events.append({"event": what, "shape": "OFFER", "options": rows, "level": group[0][1][3],
                            "held_items": [struct.unpack_from("<H", b, 4)[0] for o, b in group]})

    # ------------------------------------------------------------ build
    def build(self, base):
        a = Asm()
        a.by(MARKER)
        a.items += self.a.items
        for k, s in TXT.items():
            a.lab("t_" + k).by(text(s))
        code, labs = a.assemble(base)
        sites = [{"off": base - GBA, "pre": b"\xff" * len(code), "post": code, "what": "CHOICES region (scripts, texts)",
                  "func": "region"}]
        for off, pre, post, what in self.sites:
            pb = post(labs)
            sites.append({"off": off, "pre": pre, "post": pb, "what": what, "func": "script"})
        return sites


# ---------------------------------------------------------------- per-hack readers
def balls_on(rom, maps, g, n, gfx=92):
    return [o for o in objects(rom, maps, g, n) if o["gfx"] == gfx and o["script"]]


def nop_rival_ball(C, cmds, what):
    hits = sorted({o for o, op, b in cmds if op == 0x53 and b == b"\x53\x04\x40"})
    if not hits:
        raise X1Error("%s: no removeobject VAR_TEMP_4 in the starter scripts" % C.hk)
    for o in hits:
        C.nop_site(o, 3, what)
    return hits


def ev_retail_like(C, g, n):
    """Ghost Grey, Vega: Oak's lab balls keep the FireRed layout (VAR_TEMP_1/2 per ball, VAR_MAP_SCENE >= 3 -> one
    'last Pokemon' script). That script becomes the left-behind ball's offer (species = the ball's VAR_TEMP_2)."""
    rom = C.rom
    balls = balls_on(rom, C.maps, g, n)
    lasts, cmds = set(), []
    tail = None
    for bo in balls:
        lin = linear(rom, bo["script"], 12)
        for (o1, op1, b1), (o2, op2, b2) in zip(lin, lin[1:]):
            if op1 == 0x21 and b1[1:5] == b"\x55\x40\x03\x00" and op2 == 0x06 and b2[1] == 4:
                lasts.add(struct.unpack_from("<I", b2, 2)[0] - GBA)
        cmds += reach(rom, bo["script"])
    gm = [b for o, b in givemons(cmds, const=False) if b[1:3] == b"\x02\x40"]
    if len(lasts) != 1 or not gm:
        raise X1Error("%s: lab layout not as expected (%s, %d gifts)" % (C.hk, lasts, len(gm)))
    tail = gm[0][3:]
    last = lasts.pop()
    lab = C.ball_extra(lambda a, l: a.copyvar(C.sv, 0x4002), tail)
    n_ = C.displace(last)
    C.goto_site(last, n_, lab, "Oak's lab: 'last Pokemon' script -> left-behind ball offer (species = the ball's VAR_TEMP_2)")
    hits = nop_rival_ball(C, cmds, "Oak's lab: the rival's ball stays on the table (removeobject VAR_TEMP_4 nopped)")
    C.events.append({"event": "starters (map %d.%d, %d balls)" % (g, n, len(balls)), "shape": "BALLS",
                     "last_script": "0x%07X" % (GBA + last), "rival_removeobject": ["0x%07X" % (GBA + h) for h in hits],
                     "level": tail[0], "item": struct.unpack_from("<H", tail, 1)[0]})


def ev_radical_red(C):
    """Radical Red: balls pick their species from the starter set var 0x5123 and the ball var 0x5125; the hack's
    own chain is evaluated for every set value read from the script; VAR_MAP_SCENE (0x4055) >= 3 = chosen."""
    rom = C.rom
    balls = balls_on(rom, C.maps, 4, 3)
    allcmds = []
    rows = []
    for bo in balls:
        e = bo["script"]
        cmds = reach(rom, e)
        allcmds += cmds
        sets = sorted({struct.unpack_from("<H", b, 3)[0] for o, op, b in cmds if op == 0x21 and b[1:3] == b"\x23\x51"} | {0})
        table = {}
        sets = list(range(0, max(sets) + 2))     # every set value up to one past the last compare (fall-through)
        for s in sets:
            r = evaluate(rom, e, {0x4055: 2, 0x5123: s}, 0x75)
            if r is None:
                continue
            o, b, v = r
            table[s] = v.get(struct.unpack_from("<H", b, 1)[0], 0)
        if 0 not in table:
            raise X1Error("radical-red: ball at 0x%X: no Kanto species" % e)
        gm = [b for o, b in givemons(cmds, const=False) if b[1:3] == b"\x24\x51"]
        if not gm:
            raise X1Error("radical-red: no givemon 0x5124")

        fall = table.get(max(sets), table[0])    # any other set value takes the hack's fall-through branch

        def code(a, l, table=table, fall=fall):
            for s, sp in sorted(table.items()):
                if sp != fall:
                    a.compare(0x5123, s).goto_if(1, "%s_s%d" % (l, s))
            a.setvar(C.sv, fall).goto(l + "_do")
            for s, sp in sorted(table.items()):
                if sp != fall:
                    a.lab("%s_s%d" % (l, s)).setvar(C.sv, sp).goto(l + "_do")
        lab = C.ball_extra(code, gm[0][3:])
        C.wrap_entry(e, lambda a, x: a.compare(0x4055, 3).goto_if(4, x), lab,
                     "Oak's lab ball (object %d): after the choice -> left-behind ball offer" % bo["localId"])
        nm = L.species_names(rom)
        rows.append({"object": bo["localId"], "species_by_set": {str(s): nm(sp) for s, sp in sorted(table.items())}})
    hits = nop_rival_ball(C, allcmds, "Oak's lab: the rival's ball stays on the table (removeobject VAR_TEMP_4 nopped)")
    C.events.append({"event": "starters (map 4.3; starter set var 0x5123, every set)", "shape": "BALLS", "balls": rows,
                     "rival_removeobject": ["0x%07X" % (GBA + h) for h in hits]})


def ev_gaia_starters(C):
    """Gaia: three balls (map 4.5), player's pick sets var 0x4015 = 1..3; the rival's take and the closing scene
    remove the other balls and set their hide flags: those removals are nopped (the player's own pick keeps its
    own), and after the choice a ball offers its Pokemon."""
    rom = C.rom
    balls = balls_on(rom, C.maps, 4, 5)
    ids = {b["localId"] for b in balls}
    flags = {b["flag"] for b in balls}
    allc = []
    tail = None
    for bo in balls:
        e = bo["script"]
        lin = linear(rom, e, 3)
        if lin[0][1] != 0x16 or lin[0][2][1:3] != b"\x04\x80":
            raise X1Error("gaia: ball 0x%X does not start with setvar 0x8004" % e)
        sp = struct.unpack_from("<H", lin[0][2], 3)[0]
        cmds = reach(rom, e)
        allc += cmds
        gm = [b for o, b in givemons(cmds, const=False) if b[1:3] == b"\x04\x80"]
        tail = gm[0][3:]
        lab = C.ball_extra(lambda a, l, sp=sp: a.setvar(C.sv, sp), tail)
        C.wrap_entry(e, lambda a, x: a.compare(0x4015, 0).goto_if(5, x), lab,
                     "Prof. Redwood's lab ball (object %d): after the choice -> left-behind ball offer" % bo["localId"])
    seen, nops = set(), []
    allc = sorted(set(allc))
    for i, (o, op, b) in enumerate(allc):
        if o in seen:
            continue
        seen.add(o)
        nxt = allc[i + 1] if i + 1 < len(allc) else (None, None, b"")
        nxt2 = allc[i + 2] if i + 2 < len(allc) else (None, None, b"")
        is_pick = lambda c: c[1] == 0x16 and c[2][1:3] == b"\x15\x40"
        if op == 0x53 and struct.unpack_from("<H", b, 1)[0] in ids:
            if nxt[1] == 0x29 and is_pick(nxt2):
                continue
            C.nop_site(o, 3, "Prof. Redwood's lab: ball %d stays (removeobject nopped)" % struct.unpack_from("<H", b, 1)[0])
            nops.append("0x%07X" % (GBA + o))
        elif op == 0x29 and struct.unpack_from("<H", b, 1)[0] in flags:
            if is_pick(nxt):
                continue
            C.nop_site(o, 3, "Prof. Redwood's lab: ball flag 0x%X stays clear (setflag nopped)" % struct.unpack_from("<H", b, 1)[0])
            nops.append("0x%07X" % (GBA + o))
    C.events.append({"event": "starters (map 4.5, Prof. Redwood)", "shape": "BALLS", "removals_nopped": nops,
                     "level": tail[0], "item": struct.unpack_from("<H", tail, 1)[0]})


def ev_offer_group(C, entries, level_groups, what):
    cmds = []
    for e in entries:
        cmds += reach(C.rom, e)
    gm = sorted(set(givemons(cmds)))
    groups = {}
    for o, b in gm:
        groups.setdefault(b[3], []).append((o, b))
    if sorted(len(v) for v in groups.values()) != sorted(level_groups):
        raise X1Error("%s: %s: gifts %s" % (C.hk, what, {k: len(v) for k, v in groups.items()}))
    for lv, g in sorted(groups.items()):
        C.offer_after(g, "%s (level %d)" % (what, lv))


def ev_unbound(C):
    """Unbound (map 4.10): three Pokemon leave the cage; the player takes one by facing it, the rival another, the
    third 'leaves, disheartened'. That branch first offers it (Yes: it joins and the scene goes on without it
    leaving; No: the hack's own scene). The rival's species is the hack's own later gift (Melony's house ball)."""
    rom = C.rom
    objs = [o for o in objects(rom, C.maps, 4, 10) if o["script"]]
    ent = {}
    for o in objs:
        gm = [b for x, b in givemons(reach(rom, o["script"]), const=False) if b[1:3] == b"\x00\x80"]
        if gm:
            ent[o["script"]] = gm[0][3:]
    if len(ent) != 1:
        raise X1Error("unbound: starter script not found (%d)" % len(ent))
    e, tail = list(ent.items())[0]
    cmds = reach(rom, e)
    done = []
    nm = L.species_names(rom)
    for i, (o, op, b) in enumerate(cmds):
        if op != 0x7D or b[1] != 0 or struct.unpack_from("<H", b, 2)[0] >= 0x4000:
            continue
        lin = linear(rom, o, 12)
        sp = struct.unpack_from("<H", b, 2)[0]
        if len(lin) < 9 or lin[1][1] != 0xA1 or struct.unpack_from("<H", lin[1][2], 1)[0] != sp:
            continue
        rm = [k for k, c in enumerate(lin) if c[1] == 0x53 and struct.unpack_from("<H", c[2], 1)[0] < 0x4000]
        if not rm or lin[rm[0] + 1][1] != 0x0F or lin[rm[0] + 2][1] != 0x09:
            continue
        k = rm[0]
        lid = struct.unpack_from("<H", lin[k][2], 1)[0]
        after = lin[k + 2][0] + len(lin[k + 2][2])
        l = C.label("u")
        a = C.a
        a.lab(l).setvar(C.sv, sp).call(C.offer_sub(tail)).compare(0x800D, 1).goto_if(5, l + "_orig")
        a.removeobject(lid).goto(GBA + after)
        n = C.displace(o)
        a.lab(l + "_orig").by(rom[o:o + n]).goto(GBA + o + n)
        C.goto_site(o, n, l, "cage scene: the third Pokemon (%s, object %d) is offered before it leaves" % (nm(sp), lid))
        done.append({"species": nm(sp), "object": lid, "branch": "0x%07X" % (GBA + o)})
    if len(done) != 3:
        raise X1Error("unbound: %d leave branches" % len(done))
    C.events.append({"event": "starters (map 4.10, cage scene)", "shape": "OFFER (the leaving one)", "branches": done,
                     "level": tail[0], "item": struct.unpack_from("<H", tail, 1)[0],
                     "note": "the rival's species is the hack's own later gift: the ball in Melony's house (map 4.2, "
                             "hide flag 0x160A, cleared by map 1.80's script), species by var 0x5012"})


def ev_odyssey(C):
    """Odyssey: Saya (map 4.2, object 1) gives one of three trios (Kanto 5, Johto 15, Hoenn 25) by menu."""
    saya = [o for o in objects(C.rom, C.maps, 4, 2) if o["localId"] == 1][0]
    ev_offer_group(C, [saya["script"]], [3, 3, 3], "Saya's starter trio")


def ev_gaia_trio(C):
    """Gaia: Belle (map 3.6, step trigger) gives the evolved Kanto starter matching the player's starter."""
    idx = {(a, b): h for a, b, h in C.maps}
    ev = L.map_events(C.rom, idx[(3, 6)])
    entries = sorted({c["script"] for c in ev["coords"] if c["script"]})
    ev_offer_group(C, entries, [3], "Belle's evolved Kanto starter")


EVENTS = {
    "unbound": [ev_unbound], "unbound-za": [ev_unbound],
    "radical-red": [ev_radical_red],
    "gaia": [ev_gaia_starters, ev_gaia_trio],
    "odyssey": [ev_odyssey],
    "vega": [lambda C: ev_retail_like(C, 4, 3)],
    "ghost-grey": [lambda C: ev_retail_like(C, 4, 3)],
}
NONE = {
    "radical-red": ["fossils (map 9.3): no either/or left. The scientist's shard exchange gives any fossil Pokemon "
                    "again and again for shards, and the Mt. Moon pair plus the Cinnabar revive are H2's PIECES "
                    "(retail F19 scripts, both fossils, both revived)"],
    "vega": ["fossils (map 12.4): no either/or. The five fossils are separate gifts (Root 1.38, Fang 15.3, Old Amber "
             "1.1, Wing 3.6, Dark 6.0) and Prof. Larch revives each one"],
}


def build(hk, rom, maps, targets, sv, base, limit):
    C = Choices(hk, rom, maps, targets, sv)
    for f in EVENTS[hk]:
        f(C)
    sites = C.build(base)
    if len(sites[0]["post"]) > limit:
        raise X1Error("%s: CHOICES %d bytes, region holds %d" % (hk, len(sites[0]["post"]), limit))
    return sites, {"events": C.events, "not_applicable": NONE.get(hk, []), "species_var": "0x%04X" % sv,
                   "bytes": len(sites[0]["post"])}
