import dpscript as D, scan, sys, struct
M = D.maps()
by = {m['name']: m for m in M}
for name in sys.argv[1:]:
    m = by[name]
    b = open(D.scr_path(m['scr']), 'rb').read()
    offs, _ = D.script_offsets(b)
    ini = open(D.scr_path(m['ini']), 'rb').read()
    print('=====', name, m)
    print('init', [(t, hex(v)) for t, v, p in D.init_entries(ini)[0]], ini.hex())
    if m['evt']:
        for o in D.objects(open(D.evt_path(m['evt']), 'rb').read()):
            print('  obj', o)
    for i, o in enumerate(offs):
        print('--- script %d @%X' % (i + 1, o))
    print(D.fmt(scan.full(b, offs)))
