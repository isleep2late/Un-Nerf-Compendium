import sys

W = '/path/to/AI/is2l-cloud/unc-gbjp/work/oak/en-rby/b11/'
LISTS = {
    'red': [(0xCD, 'MAGNEMITE'), (0xCE, 'ARBOK'), (0xF7, 'PIDGEOT'), (0xF8, 'RATTATA'), (0x1F, '$1f')],
    'blue': [(0xCD, 'MAGNEMITE'), (0xCE, 'ARBOK'), (0xF8, 'RATTATA'), (0x1F, '$1f')],
    'yellow': [(0xCB, 'MAGNEMITE'), (0xE8, 'SEAKING'), (0xE9, 'NIDORINO'), (0xEF, 'WIGGLYTUFF'), (0xF0, 'CHARIZARD'), (0xF5, 'SNORLAX'), (0x1F, '$1f')],
}


def text(tree):
    L = ['UnNerfGlitchMons:']
    if tree == 'pokered':
        for i, g in enumerate(('red', 'blue')):
            L.append('IF DEF(_%s)' % g.upper())
            for idx, sp in LISTS[g]:
                L.append('\tdb $%02x, %s' % (idx, sp))
            L.append('ENDC')
    else:
        for idx, sp in LISTS['yellow']:
            L.append('\tdb $%02x, %s' % (idx, sp))
    L.append('\tdb -1')
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    for tree in ('pokered', 'pokeyellow'):
        p = W + tree + '/data/maps/unnerf_glitch.asm'
        if len(sys.argv) > 1 and sys.argv[1] == 'check':
            assert open(p).read() == text(tree), p
            print('same', p)
        else:
            open(p, 'w').write(text(tree))
            print('wrote', p)
