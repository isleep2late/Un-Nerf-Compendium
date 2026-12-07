import struct

ORDERS = ['ABCD', 'ABDC', 'ACBD', 'ACDB', 'ADBC', 'ADCB', 'BACD', 'BADC', 'BCAD', 'BCDA', 'BDAC', 'BDCA',
          'CABD', 'CADB', 'CBAD', 'CBDA', 'CDAB', 'CDBA', 'DABC', 'DACB', 'DBAC', 'DBCA', 'DCAB', 'DCBA']


def _crypt(b, seed, start, end):
    for i in range(start, end, 2):
        seed = (seed * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
        v = struct.unpack_from('<H', b, i)[0] ^ (seed >> 16)
        struct.pack_into('<H', b, i, v)


def checksum(b):
    return sum(struct.unpack_from('<64H', b, 8)) & 0xFFFF


def is_plain(b):
    return struct.unpack_from('<H', b, 6)[0] == checksum(b) and 0 < struct.unpack_from('<H', b, 8)[0] <= 493


def encrypt(plain):
    b = bytearray(plain)
    pid = struct.unpack_from('<I', b, 0)[0]
    chk = checksum(b)
    struct.pack_into('<H', b, 6, chk)
    order = ORDERS[((pid & 0x3E000) >> 13) % 24]
    blocks = [bytes(b[8 + 32 * i:8 + 32 * (i + 1)]) for i in range(4)]
    for j, letter in enumerate(order):
        b[8 + 32 * j:8 + 32 * (j + 1)] = blocks['ABCD'.index(letter)]
    _crypt(b, chk, 8, 0x88)
    _crypt(b, pid, 0x88, len(b))
    return bytes(b)


def decrypt(enc):
    b = bytearray(enc)
    pid, _, chk = struct.unpack_from('<IHH', b, 0)
    _crypt(b, chk, 8, 0x88)
    _crypt(b, pid, 0x88, len(b))
    order = ORDERS[((pid & 0x3E000) >> 13) % 24]
    stored = [bytes(b[8 + 32 * i:8 + 32 * (i + 1)]) for i in range(4)]
    for j, letter in enumerate(order):
        k = 'ABCD'.index(letter)
        b[8 + 32 * k:8 + 32 * (k + 1)] = stored[j]
    return bytes(b)
