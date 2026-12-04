import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ahtb

def lines(path):
    b = open(path, 'rb').read()
    sections, count, total, key0, sdo = struct.unpack_from('<HHIII', b, 0)
    out = []
    for i in range(count):
        off, ln, _ = struct.unpack_from('<IHH', b, sdo + 4 + 8 * i)
        key = (0x7C89 + i * 0x2983) & 0xFFFF
        chars = []
        p = sdo + off
        for k in range(ln):
            c = struct.unpack_from('<H', b, p + 2 * k)[0] ^ key
            key = ((key << 3) | (key >> 13)) & 0xFFFF
            chars.append(c)
        s = ''
        j = 0
        while j < len(chars):
            c = chars[j]
            if c == 0:
                break
            if c == 0x10:
                n = chars[j + 1]
                s += '[VAR %04X %s]' % (chars[j + 2], ' '.join('%X' % x for x in chars[j + 3:j + 2 + n]))
                j += 2 + n
                continue
            if c == 0xE07F:
                s += ' '
            elif c == 0xE08D:
                s += '…'
            elif c == 0xE08E:
                s += '♂'
            elif c == 0xE08F:
                s += '♀'
            else:
                s += chr(c) if c >= 0x20 or c == 10 else '\\x%02x' % c
            j += 1
        out.append(s.replace('\n', '\\n'))
    return out

def labeled(dat):
    tbl = dat[:-4] + '.tbl'
    names = ahtb.read(tbl)
    ls = lines(dat)
    return [(ahtb.signed(h), n, ls[i] if i < len(ls) else None) for i, (h, n) in enumerate(names)]

if __name__ == '__main__':
    for h, n, s in labeled(sys.argv[1]):
        print('%d\t%s\t%s' % (h, n, s))
