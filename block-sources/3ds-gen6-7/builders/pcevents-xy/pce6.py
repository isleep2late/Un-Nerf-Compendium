#!/usr/bin/env python3
import os
import struct
import subprocess
import tempfile

import cards6

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = 0x100000
COUNT_SIG = bytes.fromhex(
    "0020a0e10000a0e30010a0e1180051e381c281300030a0238c318230413f8332011081e2b230d3e1000053e3"
    "01008012180051e3f4ffff3a1eff2fe1")
SETCARD_HEAD = bytes.fromhex("0130a0e1180053e30210a0e110402de90800002a000051e30600000a832283e0820180e0410f80e2422fa0e3")
RAND_HEAD = bytes.fromhex("70402de90040a0e1")
SITE_SIG = bytes.fromhex("656b80e2586086e2")


class Refused(Exception):
    pass


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def one(code, sig, what, end=None):
    hits = []
    i = code.find(sig, 0, end)
    while i >= 0:
        if i % 4 == 0:
            hits.append(i)
        i = code.find(sig, i + 1, end)
    if len(hits) != 1:
        raise Refused("%s: %d hits" % (what, len(hits)))
    return hits[0]


def bl_target(code, a):
    w = u32(code, a - BASE)
    if (w >> 24) != 0xEB:
        raise Refused("no bl at %X" % a)
    return a + 8 + ((((w & 0xFFFFFF) ^ 0x800000) - 0x800000) << 2)


def locate(clean, rng):
    count = one(clean, COUNT_SIG, "GetCardCount") + BASE
    setcard = one(clean, SETCARD_HEAD, "SetCard") + BASE
    memcpy = bl_target(clean, setcard + len(SETCARD_HEAD))
    if u32(clean, memcpy - BASE) != 0xE92D47F0:
        raise Refused("memcpy prologue")
    if clean[rng - BASE:rng - BASE + 8] != RAND_HEAD:
        raise Refused("GlobalRand prologue")
    return dict(count=count, setcard=setcard, memcpy=memcpy, rand=rng)


def assemble():
    with tempfile.TemporaryDirectory() as t:
        o, b = os.path.join(t, "a.o"), os.path.join(t, "a.bin")
        subprocess.run(["arm-none-eabi-as", "-march=armv6k", "-o", o, os.path.join(HERE, "pcevents6.s")], check=True)
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", o, b], check=True)
        return open(b, "rb").read()


def blob(game, address, S):
    stub = bytearray(assemble())
    if u32(stub, len(stub) - 24) != 0xE2806B65:
        raise Refused("stub literal layout")
    while len(stub) % 16:
        stub += b"\0"
    tab, rows = cards6.table(game)
    lits = len(assemble()) - 16
    struct.pack_into("<4I", stub, lits, address + len(stub), S["rand"], S["memcpy"], S["count"] + 4)
    return bytes(stub) + tab, rows, address + len(stub)


def size_needed(game):
    return len(blob(game, 0, dict(rand=0, memcpy=0, count=0))[0])


def check_site(cro):
    n = cro.count(SITE_SIG)
    if n != 1:
        raise Refused("DllField.cro: the _PostmanGetParameter scan is found %d times" % n)


def apply(game, clean, cur, address, file_offset, room, rng):
    S = locate(clean, rng)
    data, rows, tab = blob(game, address, S)
    if len(data) > room:
        raise Refused("PCEVENTS needs %d bytes, %d reserved" % (len(data), room))
    out = bytearray(cur)
    if any(out[file_offset:file_offset + len(data)]):
        raise Refused("PCEVENTS space is not empty")
    out[file_offset:file_offset + len(data)] = data
    o = S["count"] - BASE
    if cur[o:o + 4] != clean[o:o + 4] or u32(clean, o) != 0xE1A02000:
        raise Refused("GetCardCount entry is already patched")
    off = address - S["count"] - 8
    struct.pack_into("<I", out, o, 0xEA000000 | ((off >> 2) & 0xFFFFFF))
    info = dict(hook="0x%X" % S["count"], cave="0x%X" % address, table="0x%X" % tab, cards=len(rows), bytes=len(data),
                file_offset="0x%X" % file_offset, memcpy="0x%X" % S["memcpy"], rand="0x%X" % S["rand"])
    return bytes(out), info, rows
