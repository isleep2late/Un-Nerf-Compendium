#!/usr/bin/env python3
import argparse
import hashlib
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ndsfs

ap = argparse.ArgumentParser()
ap.add_argument('--src', required=True)
ap.add_argument('--gen', required=True)
ap.add_argument('--enumproc', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--rom')
ap.add_argument('--only', nargs='*')
ap.add_argument('--define', action='append', default=[])
args = ap.parse_args()

src = os.path.abspath(args.src)
order = [l.strip() for l in open(os.path.join(src, 'res/field/scripts.order')) if l.strip()]
os.makedirs(args.out, exist_ok=True)

ranges = open(os.path.join(src, 'include/constants/field/script_ranges.h')).read()


def source_for(entry):
    if entry.startswith('scripts_init_'):
        stem = entry[len('scripts_init_'):]
        p = os.path.join(src, 'res/field/maps', stem, 'init.s')
        if os.path.exists(p):
            return p
    if entry.startswith('scripts_'):
        stem = entry[len('scripts_'):]
        p = os.path.join(src, 'res/field/maps', stem, 'scripts.s')
        if os.path.exists(p):
            return p
        p = os.path.join(src, 'res/field/scripts', stem + '.s')
        if os.path.exists(p):
            return p
    return None


incs = [os.path.join(src, 'include'), os.path.join(src, 'asm'), src, os.path.abspath(args.gen)]
defs = ['-D' + d for d in args.define]


def assemble(path, outbin):
    cpp = ['arm-none-eabi-gcc', '-E', '-x', 'assembler-with-cpp'] + defs + ['-I' + i for i in incs] + [path]
    p1 = subprocess.run(cpp, capture_output=True)
    if p1.returncode:
        return p1.stderr.decode(errors='replace')
    p2 = subprocess.run([args.enumproc], input=p1.stdout, capture_output=True)
    if p2.returncode:
        return p2.stderr.decode(errors='replace')
    obj = outbin + '.o'
    p3 = subprocess.run(['arm-none-eabi-gcc', '-x', 'assembler-with-cpp'] + defs + ['-o', obj, '-c', '-'], input=p2.stdout, capture_output=True)
    if p3.returncode:
        return p3.stderr.decode(errors='replace')
    p4 = subprocess.run(['arm-none-eabi-objcopy', '-O', 'binary', '--file-alignment', '4', obj, outbin], capture_output=True)
    if p4.returncode:
        return p4.stderr.decode(errors='replace')
    p5 = subprocess.run(['arm-none-eabi-ld', obj, '-o', obj + '.dummy'], capture_output=True)
    for f in (obj, obj + '.dummy'):
        if os.path.exists(f):
            os.remove(f)
    if p5.returncode:
        return p5.stderr.decode(errors='replace')
    return None


members = None
if args.rom:
    rom = ndsfs.Rom(open(args.rom, 'rb').read())
    members = ndsfs.Narc(rom.read(rom.file_id('fielddata/script/scr_seq.narc'))).files

ok = same = diff = fail = skip = 0
for idx, entry in enumerate(order):
    if args.only and entry not in args.only:
        continue
    path = source_for(entry)
    if path is None:
        skip += 1
        print('SKIP %d %s (no source)' % (idx, entry))
        continue
    outbin = os.path.join(args.out, '%04d_%s.bin' % (idx, entry))
    err = assemble(path, outbin)
    if err:
        fail += 1
        print('FAIL %d %s\n%s' % (idx, entry, err.strip()[-1500:]))
        continue
    ok += 1
    if members is not None:
        b = open(outbin, 'rb').read()
        if b == members[idx]:
            same += 1
            print('SAME %d %s' % (idx, entry))
        else:
            diff += 1
            print('DIFF %d %s new=%d old=%d sha1=%s' % (idx, entry, len(b), len(members[idx]), hashlib.sha1(b).hexdigest()[:12]))
print('SUMMARY assembled=%d same=%d diff=%d fail=%d skip=%d' % (ok, same, diff, fail, skip))
