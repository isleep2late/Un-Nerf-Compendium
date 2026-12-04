import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ndscode import *


def load_xmap(path, rom):
    secs = []
    cur = None
    funcs = {}
    for line in open(path, errors='replace'):
        m = re.match(r'^# \.(\S+)$', line.strip())
        if m:
            cur = m.group(1)
            if cur not in secs:
                secs.append(cur)
            continue
        m = re.match(r'^\s+([0-9A-F]{8}) ([0-9A-F]{8}) \.text\s+(\S+)\s+\((\S+)\)', line)
        if m and cur:
            funcs.setdefault(m.group(3), []).append((cur, int(m.group(1), 16), int(m.group(2), 16)))
    mm = []
    inmm = False
    for line in open(path, errors='replace'):
        if line.startswith('# Memory map'):
            inmm = True
            continue
        if inmm:
            m = re.match(r'^\s+([0-9A-F]{8}) [0-9A-F]{8} ([0-9A-F]{8}) (\S+)$', line.rstrip())
            if m:
                mm.append((m.group(3), int(m.group(1), 16), int(m.group(2), 16)))
            elif mm and not line.strip():
                break
    seen = set()
    order = []
    for name, va, sz in mm:
        if name not in seen and name not in ('main', 'ITCM', 'DTCM') and not name.startswith('binary.') and not name.startswith('dummy') and not name.startswith('main_'):
            seen.add(name)
            order.append((name, va, sz))
    table = overlays(rom)
    ovs = {}
    used = set()
    for name, va, sz in order:
        for o in table:
            if o[0] not in used and o[1] == va and o[2] == sz:
                ovs[name] = o[0]
                used.add(o[0])
                break
    return ovs, funcs


def func_bytes(rom, xmap, name, cache={}):
    ovs, funcs = xmap
    sec, addr, size = funcs[name][0]
    if sec == 'main':
        reg = 'arm9'
    else:
        reg = 'ov%d' % ovs[sec]
    if reg not in cache:
        cache[reg] = load_arm9(rom) if reg == 'arm9' else load_overlay(rom, int(reg[2:]))
    m = cache[reg]
    o = addr - m['ram']
    return reg, addr, bytes(m['data'][o:o + size])
