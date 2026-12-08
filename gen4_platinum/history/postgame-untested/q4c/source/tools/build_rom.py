#!/usr/bin/env python3
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ndsfs

base, bindir, entries_file, out = sys.argv[1:5]
want = set(l.strip() for l in open(entries_file) if l.strip())
rom = ndsfs.Rom(open(base, 'rb').read())
fid = rom.file_id('fielddata/script/scr_seq.narc')
narc = ndsfs.Narc(rom.read(fid))
done = []
for fn in sorted(os.listdir(bindir)):
    m = re.match(r'^(\d{4})_(\w+)\.bin$', fn)
    if not m or m.group(2) not in want:
        continue
    idx = int(m.group(1))
    narc.files[idx] = open(os.path.join(bindir, fn), 'rb').read()
    done.append(m.group(2))
missing = want - set(done)
if missing:
    raise SystemExit('build_rom: no assembled binary for: ' + ', '.join(sorted(missing)))
how, at = rom.replace(fid, narc.build())
open(out, 'wb').write(rom.data)
print('scr_seq.narc file %d: %d members replaced, placed %s at 0x%X' % (fid, len(done), how, at))
print('sha1 %s %s' % (hashlib.sha1(rom.data).hexdigest(), out))
