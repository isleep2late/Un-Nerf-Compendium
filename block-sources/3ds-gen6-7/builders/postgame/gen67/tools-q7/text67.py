import struct

from amx3ds import u16, u32

KEY_BASE = 0x7C89
KEY_ADVANCE = 0x2983
KEY_VARIABLE = 0x0010
KEY_TERMINATOR = 0x0000


def decode_text(data):
    if len(data) < 0x10:
        return []
    sections, lines, total, init, sdo = struct.unpack_from("<HHIII", data, 0)
    if sections != 1 or init != 0 or sdo + 4 > len(data):
        return []
    out = []
    key = KEY_BASE
    for i in range(lines):
        off = u32(data, sdo + 4 + i * 8) + sdo
        ln = u16(data, sdo + 8 + i * 8)
        k = key
        chars = []
        for j in range(ln):
            c = u16(data, off + j * 2) ^ k
            k = ((k << 3) | (k >> 13)) & 0xFFFF
            chars.append(c)
        key = (key + KEY_ADVANCE) & 0xFFFF
        s = []
        j = 0
        while j < len(chars):
            c = chars[j]
            j += 1
            if c == KEY_TERMINATOR:
                break
            if c == KEY_VARIABLE:
                n = chars[j]
                code = chars[j + 1]
                args = chars[j + 2:j + 1 + n]
                j += 1 + n
                if code == 0xBE00:
                    s.append("\\r")
                elif code == 0xBE01:
                    s.append("\\c")
                else:
                    s.append("[%04X%s]" % (code, "".join(",%d" % a for a in args)))
            elif c == 0x0A:
                s.append("\\n")
            else:
                s.append(chr(c))
        out.append("".join(s))
    return out
