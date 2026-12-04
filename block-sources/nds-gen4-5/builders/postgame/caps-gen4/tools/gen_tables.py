import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ndscode import *
from asm_growth import build

P = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/'
GAMES = {
    'DP': (P + 'dp/build-q4/Diamond_UnNerf_Postgame.nds', 0x0206876C, 0x02068824, [
        ('exp-cap-1', 'arm9', 0x020682B6, 'experience gain stops at the level-cap experience'),
        ('exp-cap-2', 'arm9', 0x020682C6, 'experience gain stops at the level-cap experience'),
        ('levelup-max', 'arm9', 0x0206911E, 'level-up check: experience cap'),
        ('levelup-next', 'arm9', 0x0206913C, 'level-up check: next level'),
        ('candy-check', 'arm9', 0x0208442A, 'Rare Candy usable below the cap'),
        ('candy-apply', 'arm9', 0x02084976, 'Rare Candy applies below the cap'),
        ('summary-info', 'arm9', 0x0207E028, 'summary: experience to next level'),
        ('summary-data', 'arm9', 0x0207ACA2, 'summary: next-level experience'),
        ('summary-bar', 'arm9', 0x0207B372, 'summary: experience bar'),
        ('battle-exp', 'ov11', 0x0223A932, 'battle: experience given below the cap'),
        ('healthbox-bar', 'ov11', 0x02257D6A, 'battle: experience bar'),
        ('bparty-init', 'ov9', 0x0221334E, 'battle party screen: next-level experience'),
        ('bparty-bar', 'ov9', 0x0221372A, 'battle party screen: experience bar'),
        ('bparty-text', 'ov9', 0x022145C2, 'battle party screen: experience to next level'),
        ('daycare', 'ov5', 0x021EC6B4, 'Day Care: experience below the cap'),
        ('poketch-daycare', 'ov35', 0x02254FE0, 'Poketch Day-Care Checker level display'),
    ], [
        ('vitamin-check', 'arm9', 0x020847F4, 'vitamins: total check'),
        ('vitamin-apply', 'arm9', 0x02084FFC, 'vitamins: total clamp'),
        ('battle-evs', 'ov11', 0x0223B498, 'battle EV gain: total'),
    ], 'poketool/personal/growtbl.narc'),
    'PT': (P + 'platinum/base/unnerf-full-q4c.nds', 0x02075AE4, 0x02075B9C, [
        ('exp-cap-1', 'arm9', 0x0207560C, 'experience gain stops at the level-cap experience'),
        ('exp-cap-2', 'arm9', 0x0207561C, 'experience gain stops at the level-cap experience'),
        ('levelup-max', 'arm9', 0x02076B4A, 'level-up check: experience cap'),
        ('levelup-next', 'arm9', 0x02076B68, 'level-up check: next level'),
        ('candy-check', 'arm9', 0x02096346, 'Rare Candy usable below the cap'),
        ('candy-apply', 'arm9', 0x02096892, 'Rare Candy applies below the cap'),
        ('summary-info', 'arm9', 0x0209053C, 'summary: experience to next level'),
        ('summary-data', 'arm9', 0x0208D17A, 'summary: next-level experience'),
        ('summary-bar', 'arm9', 0x0208D86A, 'summary: experience bar'),
        ('battle-exp', 'ov16', 0x02248DE8, 'battle: experience given below the cap'),
        ('healthbox-bar', 'ov16', 0x02267E42, 'battle: experience bar'),
        ('bparty-init', 'ov13', 0x02220EFE, 'battle party screen: next-level experience'),
        ('bparty-bar', 'ov13', 0x022212DA, 'battle party screen: experience bar'),
        ('bparty-text', 'ov13', 0x02222172, 'battle party screen: experience to next level'),
        ('daycare', 'ov5', 0x021E6270, 'Day Care: experience below the cap'),
        ('poketch-daycare', 'ov40', 0x02256740, 'Poketch Day-Care Checker level display'),
    ], [
        ('vitamin-check', 'arm9', 0x02096710, 'vitamins: total check'),
        ('vitamin-apply', 'arm9', 0x02096F18, 'vitamins: total clamp'),
        ('battle-evs', 'ov16', 0x0224995C, 'battle EV gain: total'),
    ], 'poketool/personal/pl_growtbl.narc'),
    'HGSS': (P + 'hgss/out-q4/heartgold-unnerf-postgame-UNTESTED.nds', 0x0206FD14, 0x0206FDCC, [
        ('exp-cap-1', 'arm9', 0x0206F806, 'experience gain stops at the level-cap experience'),
        ('exp-cap-2', 'arm9', 0x0206F816, 'experience gain stops at the level-cap experience'),
        ('levelup-max', 'arm9', 0x02070DEA, 'level-up check: experience cap'),
        ('levelup-next', 'arm9', 0x02070E08, 'level-up check: next level'),
        ('candy-check', 'arm9', 0x0208FEEA, 'Rare Candy usable below the cap'),
        ('candy-apply', 'arm9', 0x02090438, 'Rare Candy applies below the cap'),
        ('summary-info', 'arm9', 0x0208CF1C, 'summary: experience to next level'),
        ('summary-data', 'arm9', 0x020899B8, 'summary: next-level experience'),
        ('summary-bar', 'arm9', 0x0208A1AE, 'summary: experience bar'),
        ('battle-exp', 'ov12', 0x02245A2C, 'battle: experience given below the cap'),
        ('healthbox-bar', 'ov12', 0x02265962, 'battle: experience bar'),
        ('bparty-init', 'ov8', 0x0221D30A, 'battle party screen: next-level experience'),
        ('bparty-bar', 'ov8', 0x0221D6E6, 'battle party screen: experience bar'),
        ('bparty-text', 'ov8', 0x0221E50A, 'battle party screen: experience to next level'),
        ('daycare', 'arm9', 0x0206C010, 'Day Care: experience below the cap'),
        ('pokewalker', 'ov112', 0x021EE8CE, 'Pokewalker return: experience below the cap'),
    ], [
        ('vitamin-check', 'arm9', 0x020902B4, 'vitamins: total check'),
        ('vitamin-apply', 'arm9', 0x02090AD8, 'vitamins: total clamp'),
        ('battle-evs', 'ov12', 0x022465A4, 'battle EV gain: total'),
    ], 'a/0/0/3'),
}


def patch_for(sid, b):
    h = b.hex()
    if sid == 'levelup-next':
        assert b[0] == 0x64 and b[1] in (0x29,) and b[3] == 0xD9, h
        return bytes([0x00, b[1], b[2], 0xD1]).hex()
    if sid.startswith('poketch'):
        assert len(b) == 6 and b[0] == 0x64 and b[4] == 0x64 and 0x28 <= b[1] <= 0x2F and 0x20 <= b[5] <= 0x27, h
        return bytes([0xFF, b[1], b[2], b[3], 0xFF, b[5]]).hex()
    if len(b) == 4:
        assert h == 'fe010000', h
        return 'fa050000'
    assert len(b) == 2 and b[0] == 0x64 and 0x20 <= b[1] <= 0x2F, h
    return bytes([0xFF, b[1]]).hex()


def main():
    out = []
    for g, (rom, A, B, lv, ev, narc) in GAMES.items():
        d = open(rom, 'rb').read()
        regs = {}

        def get(reg):
            if reg not in regs:
                regs[reg] = load_arm9(d) if reg == 'arm9' else load_overlay(d, int(reg[2:]))
            return regs[reg]
        rows = []
        for block, sites in (('LEVEL255', lv), ('EVTOTAL', ev)):
            for sid, reg, addr, what in sites:
                m = get(reg)
                n = 6 if sid.startswith('poketch') else 4 if (block == 'EVTOTAL' or sid == 'levelup-next') else 2
                b = bytes(m['data'][addr - m['ram']:addr - m['ram'] + n])
                rows.append((block, sid, reg, addr, b.hex(), patch_for(sid, b), what))
        a = get('arm9')
        ra, na, rb, nb, info = build(a['data'], a['ram'], A, B)
        rows.append(('LEVEL255', 'growth-exp', 'arm9', A + 0x1C, ra.hex(), na.hex(), 'experience lookup reads a 256-level table'))
        rows.append(('LEVEL255', 'growth-level', 'arm9', B, rb.hex(), nb.hex(), 'level from experience scans 255 levels'))
        out.append((g, narc, rows))
    print('SITES = {')
    for g, narc, rows in out:
        print('    %r: {' % g)
        print('        "narc": %r,' % narc)
        print('        "sites": [')
        for r in rows:
            print('            (%r, %r, %r, 0x%08X, %r, %r, %r),' % r)
        print('        ],')
        print('    },')
    print('}')


main()
