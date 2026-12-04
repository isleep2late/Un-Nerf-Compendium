#!/usr/bin/env python3
"""Base Un-Nerf pieces for the Gen 5 hacks (lane R8c): every starter and both of every either/or gift (optional and
quiet, as in retail q5), and battled legendaries / one-time statics come back after the Champion. UNTESTED DRAFT.

One line per piece below; comment a line out (#) to leave it out:
    python3 r8c_base5.py <hack key> <hack's Un-Nerf ROM> --out <new ROM> [--report r.json]
The code is the retail q5 tool (../gen5/gen5_postgame.py), imported unchanged. What this file adds:
  * every script offset the retail tool hooks is found again in the hack's own script file by a byte signature taken
    from the retail ROM's same script file (exact bytes, window grown until it is unique), never by the retail offset;
  * a static/legendary battle whose level the hack changed is found by species alone (unique in the expected file);
  * an event the hack removed or rewrote so that no signature is found is left out with its reason in the report
    (only that event)."""
import argparse, copy, hashlib, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PG = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(PG, 'gen5'))
import gen5_postgame as G

PIECES = [
    "CHOICES",      # all three starters (Bianca's case), Cover+Plume Fossil (Lenora), the three Battle Company items
    "RECURRING",    # battled legendaries and one-time statics come back after the Champion
]
RETAIL = {'IREO': os.path.join(HERE, 'roms', 'b2.nds'), 'IRDO': os.path.join(HERE, 'roms', 'w2.nds')}


def find_unique(retail_m, hack_m, off, n):
    """Offset in hack_m of the retail bytes [off, off+n): exact bytes, then the window grows left and right."""
    for grow in (0, 4, 8, 12, 16, 24, 32, 48):
        a, b = max(0, off - grow), min(len(retail_m), off + n + grow)
        pat = bytes(retail_m[a:b])
        hits, s = [], 0
        while True:
            p = hack_m.find(pat, s)
            if p < 0:
                break
            hits.append(p + (off - a))
            s = p + 1
        if len(hits) == 1:
            return hits[0]
        if not hits:
            return None
    return None


class Reloc:
    def __init__(self, retail_members, hack_members):
        self.r, self.h, self.log = retail_members, hack_members, []

    def off(self, member, off, n, what):
        p = find_unique(self.r[member], self.h[member], off, n)
        if p is None:
            raise LookupError('%s: no unique signature for member %d 0x%X in the hack' % (what, member, off))
        self.log.append(dict(what=what, member=member, retail_off='0x%X' % off, hack_off='0x%X' % p,
                             signature=bytes(self.r[member][off:off + n]).hex()))
        return p

    def give(self, member, off, item, what):
        """A give step (42, 0x8000, item). Exact bytes first; if the hack gives another item at that menu slot, the
        signature masks the item: the 8 retail bytes before and after must match around (42, 0x8000, any item)."""
        p = find_unique(self.r[member], self.h[member], off, 6)
        if p is not None:
            self.log.append(dict(what=what, member=member, retail_off='0x%X' % off, hack_off='0x%X' % p, item=item))
            return (p, item)
        r, h = self.r[member], self.h[member]
        pre, post = bytes(r[off - 8:off + 4]), bytes(r[off + 6:off + 14])
        hits = [q for q in range(8, len(h) - 14) if h[q - 8:q + 4] == pre and h[q + 6:q + 14] == post]
        if len(hits) > 1:
            # identical give steps that differ only by item: keep the one at the shift the member's other sites have
            ds = {int(x['hack_off'], 16) - int(x['retail_off'], 16) for x in self.log if x['member'] == member}
            if len(ds) == 1:
                d = ds.pop()
                hits = [q for q in hits if q == off + d]
        if len(hits) != 1:
            raise LookupError('%s: no unique signature for member %d 0x%X in the hack' % (what, member, off))
        q = hits[0]
        hit_item = struct.unpack_from('<H', h, q + 4)[0]
        self.log.append(dict(what=what, member=member, retail_off='0x%X' % off, hack_off='0x%X' % q, item=hit_item,
                             note='the hack gives item %d here (retail %d)' % (hit_item, item)))
        return (q, hit_item)

    def starter_give(self, member, s, what):
        """The hack's own add-Pokemon step: the retail bytes up to the add command (signature), then the hack's add
        command (any command naming 0x8010 and the species var) up to the game's set-flag 0x961."""
        a, b = s['give']
        r, h = self.r[member], self.h[member]
        head = bytes(r[a:b - 10])
        p = find_unique(r, h, a, len(head))
        if p is None:
            raise LookupError('%s: no unique signature for member %d 0x%X in the hack' % (what, member, a))
        q = h.find(struct.pack('<HH', 35, 0x961), p + len(head))
        if q < 0 or q - (p + len(head)) > 40 or bytes(h[p + len(head) + 2:p + len(head) + 6]) != struct.pack('<HH', 0x8010, s['species_var']):
            raise LookupError('%s: the hack\'s add-Pokemon step is not recognised' % what)
        cmd = struct.unpack_from('<H', h, p + len(head))[0]
        self.log.append(dict(what=what, member=member, retail_off='0x%X' % a, hack_off='0x%X' % p, hack_add_cmd=cmd,
                             hack_add_step=bytes(h[p + len(head):q]).hex(),
                             note='the hack adds the starter with command %d (retail %d)' % (cmd, s['add_cmd'])))
        return (p, q), cmd

    def rng(self, member, ab, what):
        a, b = ab
        p = self.off(member, a, b - a, what)
        return (p, p + b - a)


def relocate_choices(cfg, rl):
    cfg = copy.deepcopy(cfg)
    out_menus, skipped = [], []
    for c in cfg['menus']:
        try:
            m = c['member']
            c['check'] = rl.off(m, c['check'], 8, c['name'] + ' given-flag check')
            c['menu'] = [(rl.off(m, o, 8, c['name'] + ' menu entry'), lab, idx, opt) for o, lab, idx, opt in c['menu']]
            c['give'] = [rl.give(m, o, it, c['name'] + ' give') + (opt,) for o, it, opt in c['give']]
            c['record'] = [(rm, rl.off(rm, o, 6, c['name'] + ' record'), it, opt) for rm, o, it, opt in c.get('record', [])]
            out_menus.append(c)
        except LookupError as e:
            skipped.append(dict(name=c['name'], reason=str(e)))
    cfg['menus'] = out_menus
    s = cfg['starters']
    try:
        m = s['member']
        s['msg'] = rl.rng(m, s['msg'], 'starters message')
        s['ui'] = [rl.rng(m, x, 'starters selection screen') for x in s['ui']]
        s['word'] = [rl.rng(m, x, 'starters species word') for x in s['word']]
        try:
            s['give'] = rl.rng(m, s['give'], 'starters give step')
        except LookupError:
            s['give'], s['add_cmd'] = rl.starter_give(m, s, 'starters give step')
        if s['prelude']:
            s['prelude'] = rl.rng(m, s['prelude'], 'starters prelude')
    except LookupError as e:
        skipped.append(dict(name=s['name'], reason=str(e)))
        cfg['starters'] = None
    return cfg, skipped


def _tolerant_starters():
    """Retail choice_starters with one check widened: the add-Pokemon command may sit anywhere in the copied give
    step (Redux adds the starter with a longer command), and the step must still end right before set-flag 0x961."""
    import inspect, textwrap
    src = textwrap.dedent(inspect.getsource(G.Patcher.choice_starters))
    a = 'if give[-10:-4] != struct.pack("<HHH", s["add_cmd"], 0x8010, s["species_var"]) or'
    if src.count(a) != 1:
        raise SystemExit('gen5_postgame.choice_starters changed; re-check this wrapper')
    src = src.replace(a, 'if struct.pack("<HHH", s["add_cmd"], 0x8010, s["species_var"]) not in give or')
    ns = dict(G.__dict__)
    exec(compile(src, G.__file__ + ':choice_starters(r8c)', 'exec'), ns)
    return ns['choice_starters']


class HackPatcher(G.Patcher):
    choice_starters = _tolerant_starters()

    def resolve(self, item):
        try:
            return super().resolve(item)
        except G.PatchError:
            if not item.get('battle'):
                raise
            sp, lv = item['battle']
            cid = self.cmds['CallWildBattle'][0]
            want = item.get('member')
            m = self.members[want] if want is not None and want < len(self.members) else b''
            lvls = [l for l in range(1, 101) if struct.pack('<HHH', cid, sp, l) in m]
            if len(lvls) == 1:
                self.report.setdefault('hack_notes', []).append('%s: the hack sets level %d (retail %d); found by species in file %d'
                                                                % (item['name'], lvls[0], lv, want))
                return want
            raise

    def run_hack(self, pieces, choices_cfg):
        skipped = []
        if 'RECURRING' in pieces:
            for it in (G.BW2_RECURRING if self.game == 'bw2' else G.BW1_RECURRING):
                try:
                    self.recurring(it)
                except G.PatchError as e:
                    skipped.append(dict(name=it['name'], reason=str(e)))
        if 'CHOICES' in pieces:
            self.ch_gates(choices_cfg)
            for c in choices_cfg['menus']:
                self.choice_menu(c, choices_cfg['var'])
            if choices_cfg['starters']:
                self.choice_starters(choices_cfg['starters'], choices_cfg['var'], choices_cfg['no_room'])
        self.finish_onload()
        self.commit()
        return skipped


def build(src, pieces):
    rom = G.Rom(bytearray(src))
    retail = G.Rom(bytearray(open(RETAIL[rom.code], 'rb').read()))
    p = HackPatcher(rom)
    p.gifts, p.city, p.scenes, p.choices, p.only_choices = False, False, False, 'CHOICES' in pieces, False
    rm = G.narc_parse(retail.file(p.arc))[0]
    rl = Reloc(rm, p.members)
    cfg, skipped = relocate_choices(G.CHOICES[p.game], rl)
    skipped += p.run_hack(pieces, cfg)
    p.report['pieces'] = pieces
    p.report['relocated_sites'] = rl.log
    p.report['skipped'] = skipped
    out = bytes(rom.d)
    G.validate(out)
    return out, p.report


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('rom')
    ap.add_argument('--out')
    ap.add_argument('--report')
    ap.add_argument('--pieces')
    a = ap.parse_args()
    pieces = [x.strip() for x in a.pieces.split(',') if x.strip()] if a.pieces is not None else list(PIECES)
    src = open(a.rom, 'rb').read()
    out, rep = build(src, pieces)
    rep['input_sha1'], rep['output_sha1'] = hashlib.sha1(src).hexdigest(), hashlib.sha1(out).hexdigest()
    if a.report:
        json.dump(rep, open(a.report, 'w'), indent=1, default=str)
    if a.out:
        if os.path.abspath(a.out) == os.path.abspath(a.rom):
            raise SystemExit('refusing to overwrite the input')
        open(a.out, 'wb').write(out)
    print('ok', rep['output_sha1'], 'skipped', [s['name'] for s in rep['skipped']], 'notes', rep.get('hack_notes'))


if __name__ == '__main__':
    try:
        main()
    except G.PatchError as e:
        raise SystemExit('refused: %s' % e)
