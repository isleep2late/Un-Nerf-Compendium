"""Gen 3 text codec (subset used by the H3 tools)."""
ENC = {" ": 0x00, "!": 0xAB, "?": 0xAC, ".": 0xAD, "-": 0xAE, ",": 0xB8, "'": 0xB4, "\n": 0xFE, "&": 0x2D, "+": 0x2E,
       "/": 0xBA, ":": 0xF0, "é": 0x1B, "♂": 0xB5, "♀": 0xB6, "(": 0x5C, ")": 0x5D}
for i, c in enumerate("0123456789"):
    ENC[c] = 0xA1 + i
for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    ENC[c] = 0xBB + i
for i, c in enumerate("abcdefghijklmnopqrstuvwxyz"):
    ENC[c] = 0xD5 + i
DEC = {v: k for k, v in ENC.items()}


def enc(s, term=True):
    return bytes(ENC[c] for c in s) + (b"\xff" if term else b"")


def dec(b, o, n=40):
    out = []
    for k in range(n):
        c = b[o + k]
        if c == 0xFF:
            break
        out.append(DEC.get(c, "{%02X}" % c))
    return "".join(out)
