#!/usr/bin/env python3
import argparse, hashlib, os, struct, sys

try:
    import ndspy.codeCompression as cc
    import ndspy.fnt
except ImportError:
    cc = None

NDSPY = "4.2.0"
FEATURES = ["banlist", "clauses", "souldew", "arceus", "formes", "exclusives", "takeall"]

GAMES = {
    'IPKE': {
        "name": 'heartgold',
        "clean_sha1": '4fcded0e2713dc03929845de631d0932ea2b5a37',
        "out_sha1": 'bed05fd1647163451378c2695d9607afc4878c56',
        "clean_name": 'Pokemon - HeartGold Version (USA).nds',
    },
    'IPGE': {
        "name": 'soulsilver',
        "clean_sha1": 'f8dc38ea20c17541a43b58c5e6d18c1732c7e582',
        "out_sha1": '76f8e0e899f71d45d1e420ef07a4006649546e75',
        "clean_name": 'Pokemon - SoulSilver Version (USA).nds',
    },
}

NARC = ('a/0/0/1', 293, '57f7ba4d5d06172a044576d5648c20909f139fff')

SITES = [
    ('ban-1', 'banlist', 'arm9', 0x0204A62E, '0488fc5555724e248c9de079da1f1efb3681c9c3', '0020c046', 'PartyIsValidForFrontier'),
    ('ban-2', 'banlist', 'arm9', 0x0204F0F6, '99b83dc82644c3a5cf740ed3e85e318b6a83cb9b', '0020c046', 'BattleHall_DoesPartyContainEligibleMons'),
    ('ban-3', 'banlist', 'arm9', 0x0207B3AC, 'ea08005de040b131e13be16d5df93d5af5014ab9', '0020c046', 'sub_0207B364'),
    ('ban-4', 'banlist', 'arm9', 0x0207B438, '415ee706a7bd6177a5bf4e13ae1dbab20aa25797', '0020c046', 'sub_0207B418'),
    ('ban-5', 'banlist', 'arm9', 0x0207B4C0, '0776e518140dbc3e9346ee5ee3d2327a67bb0220', '0020c046', 'sub_0207B4A0'),
    ('clause-1', 'clauses', 'arm9', 0x0204A63A, 'b1516ffc1f685933d1d5bf8130fc7e5a8a8dd5c1', '07e0', 'PartyIsValidForFrontier'),
    ('clause-2', 'clauses', 'arm9', 0x0204A684, '0a7c5218b7a0897b51f9f7f28e25c48c38390f42', '0120c046', 'PartyIsValidForFrontier'),
    ('clause-3', 'clauses', 'arm9', 0x0204AB10, '9a025fc03a116b9781a903eed5492eab897e543b', '00207047', 'FrontierFieldSystem_PartyHasDuplicateSpeciesOrItems'),
    ('clause-4', 'clauses', 'arm9', 0x0207BA78, 'b5501a053606407b7fb7fafba194250c5245076c', '00207047', 'sub_0207BA78'),
    ('clause-5', 'clauses', 'arm9', 0x0207BB88, 'f83d1fc9ab70df706d8361e3198f5b39ac36fb3e', '00207047', 'sub_0207BB88'),
    ('souldew-1', 'souldew', 'ov12', 0x0225736C, '70dc1ff617c85adda9ed030fad3e9cef4ea2c7ff', 'c046', 'CalcMoveDamage'),
    ('souldew-2', 'souldew', 'ov12', 0x0225739A, '70dc1ff617c85adda9ed030fad3e9cef4ea2c7ff', 'c046', 'CalcMoveDamage'),
    ('arceus-1', 'arceus', 'arm9', 0x02071C28, '9beab5b858d60cf7b18815ac82d87c4631a8471d', '00227e380f2804d8944603a2105c6246704710007047c0460a0b0d0c0f010304020e060507101108' + '00' * 78, 'GetArceusTypeByHeldItemEffect'),
    ('arceus-2', 'arceus', 'arm9', 0x02071C00, '33fe0c0eb72d00c0b2da25a0e6d533e92e1121e7', '0121002206f0c0f8ff2200f00ef8ff2806d00090281c702100aafdf7a9f8c046', 'BoxMon_UpdateArceusForm'),
    ('arceus-3', 'arceus', 'arm9', 0x0206EBF0, 'eccaa11b774d3077694ab0390317b61455f9b104', '327ed20803f019f8', 'GetBoxMonDataInternal'),
    ('arceus-4', 'arceus', 'ov12', 0x02256CE2, 'e33b39528f0c485f2f5b13f9a5ca237f3a2949e5', '462189006958c0234b43f15cca06d20e1af69aff904210d0c046c046c046', 'Battler_CheckWeatherFormChange'),
    ('arceus-5', 'arceus', 'ov12', 0x02258570, 'c11d5ebec1b9a1c9c3327aa72fa8a90b6bcaac28', 'c046', 'Battler_GetType'),
    ('forme-1', 'formes', 'arm9', 0x02071CDC, 'f712bbd514484e7f71d3b19dbcd25bc8c48fd589', '0dd1', 'BoxMon_UpdateGiratinaForm'),
    ('forme-2', 'formes', 'arm9', 0x02071D92, '72eb4550881842fe15cc0caa852eb5b16c3e3e09', '0398002809d0c046c046', 'BoxMon_UpdateShayminForm'),
    ('forme-3', 'formes', 'ov12', 0x02256D76, '0a493543ed2c9330548e26865cbd5029a954b928', 'c046', 'Battler_CheckWeatherFormChange'),
    ('forme-4', 'formes', 'arm9', 0x0204D040, '1f7806ba3775ae35d38748686ebf7738c5c5321c', '1de0', 'ScrCmd_DaycareSanitizeMon'),
    ('forme-5', 'formes', 'ov1', 0x022013D4, '1f7806ba3775ae35d38748686ebf7738c5c5321c', '1de0', 'ScrCmd_CommSanitizeParty'),
    ('forme-6', 'formes', 'narc', 0x00000000, '163d4250c6bd6d162a7aedcd4eb4a4d378ed0d3a', 'e0000000', 'battle subscript CheckShayminForm'),
]

X4 = {
    'IPKE': {
        "narc": 'a/0/3/7',
        "cave": 0x01FF8620, "arena_literal": 0x020D2C68,
        "blob": '37b50c00050000220521200075f088ff094b1a88002a08d082420bd108237a21200001aa019376f0fbfa280021007bf069ff3ebd0233ece78086ff0170b50d0016007a210022040075f06aff0738052804d932002900200076f07afb70bdc046250034003500a500a600d800d900e100e3003c012f017f0100000000',
        "sites": [('x-1', 'ov2', 0x022485AA, '2bf6bbff', 'b0f539f8', 'addGeneratedMonToBattleSetupParty'), ('x-2', 'arm9', 0x02072154, 'fcf70cfe', '86f782fa', 'InitializeBoxPokemonAfterCapture')],
        "enc": '25,20,3a00,2500;25,38,3a00,2500;25,3A,3a00,2500;25,3E,3a00,2500;25,50,3a00,2500;26,14,1000,a500;26,18,1000,a500;26,20,3a00,2500;26,24,1000,a500;26,26,1000,a500;26,28,1000,a500;26,2A,1000,a500;26,38,3a00,2500;26,3A,3a00,2500;26,3E,3a00,2500;26,50,3a00,2500;38,14,1300,3400;38,20,5300,3400;38,2C,1300,3400;38,44,1300,3400;38,48,1300,3400;38,50,1300,3400;39,14,1300,3400;39,20,5300,3400;39,2C,1300,3400;39,44,1300,3400;39,48,1300,3400;39,50,1300,3400;60,1C,2900,e100;60,1E,2900,e100;60,34,2900,e100;60,4C,2900,e100;60,4E,2900,e100;61,1C,2900,e100;61,1E,2900,e100;61,34,2900,e100;61,4C,2900,e100;61,4E,2900,e100;62,1C,2900,e100;62,1E,2900,e100;62,34,2900,e100;62,4C,2900,e100;62,4E,2900,e100;63,1C,2900,e100;63,1E,2900,e100;63,34,2900,e100;63,4C,2900,e100;63,4E,2900,e100;67,20,e700,d800;67,26,4b00,e300;67,2A,4b00,e300;67,38,e700,d800;67,3E,4b00,e300;67,42,4b00,e300;67,50,e700,d800;67,56,4b00,e300;67,5A,4b00,e300;79,1C,e800,d900;79,34,e800,d900;79,4C,e800,d900;80,1C,e800,d900;80,34,e800,d900;80,4C,e800,d900;81,1C,e800,d900;81,34,e800,d900;81,4C,e800,d900;85,1C,e800,d900;85,34,e800,d900;85,4C,e800,d900;86,16,e800,d900;86,2E,e800,d900;86,46,e800,d900;87,20,e800,d900;87,38,e800,d900;87,50,e800,d900;88,1C,e800,d900;88,34,e800,d900;88,4C,e800,d900;89,1C,e800,d900;89,34,e800,d900;89,4C,e800,d900;102,20,3a00,2500;102,38,3a00,2500;102,50,3a00,2500;102,56,3a00,2500;105,1C,e800,d900;105,34,e800,d900;105,4C,e800,d900;110,1C,e800,d900;110,34,e800,d900;110,4C,e800,d900;112,14,0a00,a500;112,1A,1000,a500;112,24,1100,a600;112,3E,1100,a500;115,1C,1000,3400;115,1E,1000,3400;115,34,1000,3400;115,36,1000,3400;115,46,2b00,3400;115,4A,2b00,3400;116,1C,1000,3400;116,1E,1000,3400;116,34,1000,3400;116,36,1000,3400;116,46,2b00,3400;116,4A,2b00,3400;117,14,1300,3400;117,18,1300,3400;117,1C,3a00,2500;117,24,1300,3500;117,28,1300,3500;117,2C,1300,3400;117,30,1300,3400;117,34,3a00,2500;117,36,3a00,2500;117,3C,1300,3500;117,3E,3a00,2500;117,44,1300,3400;117,4C,3a00,2500;117,54,c600,3500;117,58,c600,3500;118,14,1100,3400;118,18,1100,3400;118,20,3a00,2500;118,2C,1100,3400;118,30,1100,3400;118,38,3a00,2500;118,44,a400,3400;118,48,a400,3400;118,54,3a00,2500;134,1C,e800,d900;134,34,e800,d900;134,4C,e800,d900;135,1C,e800,d900;135,34,e800,d900;135,4C,e800,d900;136,14,0a00,a500;136,1A,1000,a500;136,24,1100,a600;136,3E,1100,a500;139,1A,3900,3500;139,32,3900,3500;113,16,1300,3c01;113,2E,1300,3c01;113,46,2900,3c01;119,16,1300,2f01;119,2E,1300,2f01;119,46,1300,2f01',
        "species": [37, 52, 53, 165, 166, 216, 217, 225, 227, 303, 316, 383],
    },
    'IPGE': {
        "narc": 'a/1/3/6',
        "cave": 0x01FF8620, "arena_literal": 0x020D2C68,
        "blob": '37b50c00050000220521200075f088ff094b1a88002a08d082420bd107237a21200001aa019376f0fbfa280021007bf069ff3ebd0233ece78086ff0170b50d0016007a210022040075f06aff0738052804d932002900200076f07afb70bdc046380039003a00a700a800cf00e200e700e80057012e017e0100000000',
        "sites": [('x-1', 'ov2', 0x022485AA, '2bf6bbff', 'b0f539f8', 'addGeneratedMonToBattleSetupParty'), ('x-2', 'arm9', 0x02072154, 'fcf70cfe', '86f782fa', 'InitializeBoxPokemonAfterCapture')],
        "enc": '25,20,2500,3a00;25,38,2500,3a00;25,3A,2500,3a00;25,3E,2500,3a00;25,50,2500,3a00;26,20,2500,3a00;26,38,2500,3a00;26,3A,2500,3a00;26,3E,2500,3a00;26,44,a300,a700;26,48,a300,a700;26,50,2500,3a00;26,54,a300,a700;26,56,a300,a700;26,58,a300,a700;26,5A,a300,a700;42,6E,4900,e200;42,72,4900,e200;67,1C,4b00,cf00;67,1E,4b00,cf00;67,20,d800,e700;67,34,4b00,cf00;67,36,4b00,cf00;67,38,d800,e700;67,4C,4b00,cf00;67,4E,4b00,cf00;67,50,d800,e700;79,1C,d900,e800;79,34,d900,e800;79,4C,d900,e800;80,1C,d900,e800;80,34,d900,e800;80,4C,d900,e800;81,1C,d900,e800;81,34,d900,e800;81,4C,d900,e800;85,1C,d900,e800;85,34,d900,e800;85,4C,d900,e800;86,16,d900,e800;86,2E,d900,e800;86,46,d900,e800;87,20,d900,e800;87,38,d900,e800;87,50,d900,e800;88,1C,d900,e800;88,34,d900,e800;88,4C,d900,e800;89,1C,d900,e800;89,34,d900,e800;89,4C,d900,e800;102,20,2500,3a00;102,38,2500,3a00;102,50,2500,3a00;102,56,2500,3a00;105,1C,d900,e800;105,34,d900,e800;105,4C,d900,e800;110,1C,d900,e800;110,34,d900,e800;110,4C,d900,e800;112,26,a600,a700;112,46,a300,a700;112,4A,a300,a700;112,54,a400,a800;112,58,0e00,a800;112,5A,0d00,a700;117,1C,2500,3a00;117,34,2500,3a00;117,36,2500,3a00;117,3E,2500,3a00;117,4C,2500,3a00;118,20,2500,3a00;118,38,2500,3a00;118,54,2500,3a00;119,14,1300,3800;119,26,1400,3900;119,2A,1400,3900;119,2C,1300,3800;119,3E,1400,3900;119,42,1400,3900;119,44,1300,3800;119,48,1300,3800;119,56,1400,3900;119,5A,1400,3900;134,1C,d900,e800;134,34,d900,e800;134,4C,d900,e800;135,1C,d900,e800;135,34,d900,e800;135,4C,d900,e800;136,26,a600,a700;136,46,a300,a700;136,4A,a300,a700;136,54,a400,a800;136,58,0e00,a800;136,5A,0d00,a700;139,1A,3500,3900;139,32,3500,3900;113,16,1300,5701;113,2E,1300,5701;113,46,2900,5701;119,16,1500,2e01;119,2E,1500,2e01;119,46,1300,2e01',
        "species": [56, 57, 58, 167, 168, 207, 226, 231, 232, 302, 343, 382],
    },
}

TAKEALL = {
    "scr": 'a/0/1/2', "msg": 'a/0/2/7',
    "cave": 0x01FF86A0, "arena_literal": 0x020D2C68,
    "task_literal": 0x02067A5C, "task_old": '0206795d', "task_new": '01ff86a1',
    "blob": 'f0b591b0050057f0d3ff8368040028001b0602d46ff052f91ae057f0c7ff7f23a768c6681f4063680893002b12d12300a26a0c330192626a009221683a0061f253faa16a606a79f0d1f801236360002011b0f0bd089b042b46d130007cf002f9390000277bf09eff3a00062109900f9775f016ff0faa030400923800012209991b0c78f087fb0a90b8423dd0c0221a219202032022f0ecf8300030f0b5fb0b9030008ff0a1fd0c90300031f073ff0d90300080f023f80500300034f0fbfb1a230693089b039005930f9b380004930d9b0a9a01930c9b0999009302950b9b7df07df94023e060b1e7089b402b0cd1e0687df0d4fa0028aad0e0687df0d7fa1a2022f010f904236360280083e7',
    "scripts": [
        (740, '08593ab8fd67f2aea46acac153d12c1637f7da61', [(46, '02'), (1578, 'ff7f'), (1591, 'ff7f'), (1752, 'ff7f'), (1765, 'ff7f'), (1926, 'ff7f'), (1939, 'ff7f')], ''),
        (837, '0f948669ac6f0362e8d403fc5f1d708a620b6ac2', [(566, '1a000803000016000c0000'), (717, '1a00ac020000160002'), (729, '0000'), (755, '1600cf020000')], '200030021c000108000000ef021100ff000000200031021c000108000000ef021200ff000100200032021c000108000000ef021300ff0002001b008900048005000000000000000c8011000480fc001d00011c00000011000480ff001d0001150000001100048002011d00010e0000001b001e0030021b001e0031021b001e0032021b00200030021c000025000000200031021c00001a000000200032021c00000f0000002d0016350082010c80160004fdffff2d001f3200350029003041030061000200'),
        (843, 'f6b402c841d48ce9d2219ecdd118c97f6b8b1c3a', [(563, '210f')], 'ce0001401100014098001d000141000000110001409b001d00013a000000110001409e001d00013300000020008c011c00002e00000020008d011c00002300000020008e011c000018000000160087f1ffff1e008c011b001e008d011b001e008e011b002d006aea02ee0201010001048020008c011c000108000000ef026b00ff00000020008d011c000108000000ef026c00ff00010020008e011c000108000000ef026d00ff000200ef026e00ff000300f002eb021100048002001c0002a30000004c010c8011000c8006001c0001870000001100048000001c0001200000001100048001001c0001230000001100048002001c0001260000001600650000001e008c012900048098001600200000001e008d01290004809b001600100000001e008e01290004809e00160000000000be0000ca000104800000002d006f4e00a3044f008900048005000000000000000c8032003500610002002d00703200350061000200350061000200'),
        (864, '4aff4c901e4152eda0d706091ef8899f03da9873', [(31, 'b9')], '2d0006ea02ec020c80eb0211000c8000001c0005c9ffffff3500ae000600010000000000af0036025f010c809600ae000600010001000000af0011000c80ff001c0001390000002a0004800c806201048005801100058000001c00012000000011000580ee011c000113000000d60100270004808000d9010480da016100020061000200'),
    ],
    "messages": [
        (537, 'c533e12c9fddd1299283c941fea7a4526cd3ab87', ['012d01530151014901de014601450147014f01de014d014a01de015d0153015901de015b015301590150014801de0150014d014f0149e0000145015201530158014c0149015601de01530152014901aeffff']),
        (543, 'ac7e06ebf8c08a0936bdd0be4c9f574f9412ce83', ['013a01560153014a0149015701570153015601de012f0150015101de01570145014d014801de015d0153015901de01510145015d01de01580145014f0149e0000145015201530158014c0149015601de013a0153014f018801510153015201ae01de0141014c014d0147014c01de01530152014901acfffe020000010000ffff', '012d0132013301350139013c0133013e012bffff', '012d01430138012e012b013b013f01330136ffff', '013e0139013e0139012e01330136012fffff', '013b013f0133013effff', 'fffe010300020000000001de0156014901470149014d015a0149014801de0158014c0149e000fffe010000020001000001de014a01560153015101de013a01560153014a0149015701570153015601de012f0150015101abffff', '01430153015901de01470145015201b3015801de0147014501560156015d01de01450152015d01de015101530156014901de013a0153014f0188015101530152e000015b014d0158014c01de015d0153015901de0156014d014b014c015801de01520153015b01aeffff']),
        (562, 'ccae817f05cf1396f7d3833731cba24451c7e505', ['014101450152015801de0158015301de0158015601450148014901de015b014d0158014c01de015d015301590156015701490150014a01ace000014301530159015601de013a0153014f018801510153015201de0147015301510149015701de0156014d014b014c015801de014601450147014f01abfffe020000010000ffff']),
    ],
}


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def overlay_entry(d, oid):
    ovt, ovn = u32(d, 0x50), u32(d, 0x54) // 32
    if oid >= ovn:
        raise SystemExit("overlay %d not found" % oid)
    e = ovt + 32 * oid
    if u32(d, e) != oid:
        raise SystemExit("overlay table entry %d is not overlay %d" % (oid, u32(d, e)))
    return e


def file_range(d, fid):
    return struct.unpack_from("<2I", d, u32(d, 0x48) + 8 * fid)


def unblz(packed):
    n = len(packed)
    a, extra = struct.unpack_from("<II", packed, n - 8)
    buf = bytearray(packed) + bytearray(extra)
    top = n - (a & 0xFFFFFF)
    src = n - (a >> 24)
    dst = n + extra
    while src > top:
        src -= 1
        flags = buf[src]
        for _ in range(8):
            if flags & 0x80:
                b1, b2 = buf[src - 1], buf[src - 2]
                src -= 2
                disp = (((b1 << 8) | b2) & 0xFFF) + 2
                for _ in range((b1 >> 4) + 3):
                    dst -= 1
                    buf[dst] = buf[dst + 1 + disp]
            else:
                src -= 1
                dst -= 1
                buf[dst] = buf[src]
            flags = (flags << 1) & 0xFF
            if src <= top:
                break
    if dst != top:
        return None
    return bytes(buf)


def pad_to(comp, size):
    k = size - len(comp)
    if k < 0:
        return None
    if k == 0:
        return comp
    a, extra = struct.unpack_from("<II", comp, len(comp) - 8)
    hl, rl = a >> 24, a & 0xFFFFFF
    if hl + k > 0xFF or extra < k:
        return None
    return comp[:-8] + b"\xff" * k + struct.pack("<II", ((hl + k) << 24) | (rl + k), extra - k)


def unpack(packed, what):
    data = cc.decompress(packed)
    if unblz(packed) != data:
        raise SystemExit("%s: ndspy and in-place decompression disagree; this is not a retail dump" % what)
    return bytearray(data)


def check_packed(packed, data, what):
    if cc.decompress(packed) != data:
        raise SystemExit("%s: recompressed code does not decompress to the edited code; nothing written" % what)
    if unblz(packed) != data:
        raise SystemExit("%s: recompressed code does not survive in-place decompression; nothing written" % what)


def load(d, reg):
    if reg == 'arm9':
        off, size = u32(d, 0x20), u32(d, 0x2C)
        packed = bytes(d[off:off + size])
        return {"ram": u32(d, 0x28), "off": off, "packed": packed, "data": unpack(packed, 'arm9')}
    oid = int(reg[2:])
    e = overlay_entry(d, oid)
    ram, rsz, fid, cw = u32(d, e + 4), u32(d, e + 8), u32(d, e + 0x18), u32(d, e + 0x1C)
    if not cw & 0x01000000:
        raise SystemExit("overlay %d is not compressed; this is not a retail dump" % oid)
    s, en = file_range(d, fid)
    if (cw & 0xFFFFFF) != en - s:
        raise SystemExit("overlay %d: table size %X, FAT size %X" % (oid, cw & 0xFFFFFF, en - s))
    packed = bytes(d[s:en])
    data = unpack(packed, 'overlay %d' % oid)
    if len(data) != rsz:
        raise SystemExit("overlay %d decompresses to %X bytes, table says %X" % (oid, len(data), rsz))
    return {"ram": ram, "oid": oid, "entry": e, "fid": fid, "cw": cw, "off": s, "end": en, "packed": packed, "data": data}


def narc_member(d):
    path, idx = NARC[0], NARC[1]
    fnt, fntsz = u32(d, 0x40), u32(d, 0x44)
    fid = ndspy.fnt.load(bytes(d[fnt:fnt + fntsz])).idOf(path)
    if fid is None:
        raise SystemExit("%s not found" % path)
    s, e = file_range(d, fid)
    n = bytes(d[s:e])
    if n[:4] != b"NARC":
        raise SystemExit("%s is not a NARC" % path)
    hl = struct.unpack_from("<H", n, 0x0C)[0]
    if n[hl:hl + 4] != b"BTAF" or struct.unpack_from("<H", n, hl + 8)[0] <= idx:
        raise SystemExit("%s has no member %d" % (path, idx))
    ms, me = struct.unpack_from("<2I", n, hl + 12 + 8 * idx)
    bt = hl + u32(n, hl + 4)
    gm = bt + u32(n, bt + 4)
    if n[bt:bt + 4] != b"BTNF" or n[gm:gm + 4] != b"GMIF":
        raise SystemExit("%s: unexpected NARC layout" % path)
    return s + gm + 8 + ms, me - ms


def repack(d, reg, m, starts):
    data = bytes(m["data"])
    old = m["packed"]
    if reg == 'arm9':
        comp = cc.compress(data, True)
        new = pad_to(comp, len(old))
        if new is None:
            room = min(x for x in starts + [u32(d, 0x50)] if x > m["off"]) - m["off"]
            oend = m["off"] + len(old)
            footer = bytes(d[oend:oend + 12]) if d[oend:oend + 4] == bytes.fromhex("2106c0de") else b""
            moved = ""
            if len(comp) + len(footer) > room:
                need = m["off"] + len(comp) + len(footer)
                moved = make_room(d, need)
                room = need - m["off"]
            mp = data.find(MP_MAGIC) - 0x1C
            edited = bytearray(data)
            struct.pack_into("<I", edited, mp + 0x14, m["ram"] + len(comp))
            data = bytes(edited)
            m["data"] = edited
            new = bytearray(comp)
            struct.pack_into("<I", new, mp + 0x14, m["ram"] + len(comp))
            new = bytes(new)
            if new[:0x4000] != data[:0x4000] or data[:0x4000] != unblz(old)[:0x4000] and False:
                raise SystemExit("arm9: head mismatch; nothing written")
            if new[:0x800] != old[:0x800]:
                raise SystemExit("arm9: secure area changed; nothing written")
            check_packed(new, data, 'arm9')
            d[m["off"]:m["off"] + room] = b"\xff" * room
            d[m["off"]:m["off"] + len(new)] = new
            d[m["off"] + len(new):m["off"] + len(new) + len(footer)] = footer
            struct.pack_into("<I", d, 0x2C, len(new))
            return "arm9: recompressed %X bytes (retail %X), grown into the free space before the next file%s" % (len(new), len(old), moved)
        if new[:0x4000] != old[:0x4000]:
            raise SystemExit("arm9: first 0x4000 bytes changed; nothing written")
        check_packed(new, data, 'arm9')
        d[m["off"]:m["off"] + len(new)] = new
        return "arm9: recompressed %X bytes, padded to the retail %X" % (len(comp), len(old))
    oid, s, en = m["oid"], m["off"], m["end"]
    comp = cc.compress(data, False)
    new = pad_to(comp, len(old))
    if new is not None:
        check_packed(new, data, 'overlay %d' % oid)
        d[s:en] = new
        return "overlay %d: recompressed %X bytes, padded to the retail %X" % (oid, len(comp), len(old))
    nxt = min(x for x in starts if x > s)
    if s + len(comp) > nxt:
        raise SystemExit("overlay %d recompressed to %X bytes and does not fit before the next file at %X; nothing written" % (oid, len(comp), nxt))
    if d[en:s + len(comp)] != b"\xff" * max(0, s + len(comp) - en):
        raise SystemExit("overlay %d: the space after it is not free padding; nothing written" % oid)
    check_packed(comp, data, 'overlay %d' % oid)
    d[s:s + len(comp)] = comp
    if s + len(comp) < en:
        d[s + len(comp):en] = b"\xff" * (en - s - len(comp))
    struct.pack_into("<I", d, overlay_entry(d, oid) + 0x1C, (m["cw"] & 0xFF000000) | len(comp))
    struct.pack_into("<I", d, u32(d, 0x48) + 8 * m["fid"] + 4, s + len(comp))
    return "overlay %d: recompressed %X bytes (retail %X) at the same offset %X, FAT end and overlay table size updated" % (oid, len(comp), len(old), s)


def make_room(d, need):
    ovt, ovtsz = u32(d, 0x50), u32(d, 0x54)
    fat, fatsz = u32(d, 0x48), u32(d, 0x4C)
    if any(ovt <= x < need for x in (u32(d, 0x40), fat, u32(d, 0x30), u32(d, 0x68))):
        raise SystemExit("a fixed ROM item sits where ARM9 must grow; nothing written")
    items = [("ovt", None, ovt, ovt + ovtsz)]
    for i in range(fatsz // 8):
        st, en = struct.unpack_from("<2I", d, fat + 8 * i)
        if en > st and ovt <= st < need:
            items.append(("file", i, st, en))
    cur = (u32(d, 0x80) + 0x1FF) & ~0x1FF
    out = []
    for kind, i, st, en in sorted(items, key=lambda t: t[2]):
        blob = bytes(d[st:en])
        if cur + len(blob) > len(d) or set(d[cur:cur + len(blob)]) - {0xFF, 0x00}:
            raise SystemExit("no free room at the ROM end; nothing written")
        d[cur:cur + len(blob)] = blob
        d[st:en] = b"\xff" * (en - st)
        if kind == "ovt":
            struct.pack_into("<I", d, 0x50, cur)
        else:
            struct.pack_into("<2I", d, fat + 8 * i, cur, cur + len(blob))
        out.append("%s %s %X -> %X" % (kind, "" if i is None else i, st, cur))
        cur = (cur + len(blob) + 0x1FF) & ~0x1FF
    struct.pack_into("<I", d, 0x80, max(u32(d, 0x80), cur))
    return "; moved " + ", ".join(out)


MP_MAGIC = bytes.fromhex("2106c0dedec00621")
ITCM = 0x01FF8000


def itcm_insert(m, cave, lit_addr, blob):
    a, ram = m["data"], m["ram"]
    k = bytes(a).find(MP_MAGIC)
    if k < 0:
        raise SystemExit("arm9 module parameters not found")
    mp = k - 0x1C
    lst = u32(a, mp) - ram
    start = u32(a, mp + 8) - ram
    dest, size, bss = struct.unpack_from("<3I", a, lst)
    if dest != ITCM or bss:
        raise SystemExit("ITCM autoload block not as expected; nothing written")
    li = lit_addr - ram
    if u32(a, li) != cave or cave < dest + size:
        raise SystemExit("ITCM arena start not as expected; nothing written")
    chunk = b"\0" * (cave - dest - size) + blob
    chunk += b"\0" * ((-len(chunk)) % 0x20)
    n = len(chunk)
    a[start + size:start + size] = chunk
    lst += n
    struct.pack_into("<I", a, lst + 4, size + n)
    struct.pack_into("<I", a, mp, u32(a, mp) + n)
    struct.pack_into("<I", a, mp + 4, u32(a, mp + 4) + n)
    if li >= start + size:
        li += n
    struct.pack_into("<I", a, li, dest + size + n)
    return n


def narc_file(d, path):
    fnt, fntsz = u32(d, 0x40), u32(d, 0x44)
    fid = ndspy.fnt.load(bytes(d[fnt:fnt + fntsz])).idOf(path)
    if fid is None:
        raise SystemExit("%s not found" % path)
    s, e = file_range(d, fid)
    n = bytes(d[s:e])
    hl = struct.unpack_from("<H", n, 0x0C)[0]
    bt = hl + u32(n, hl + 4)
    gm = bt + u32(n, bt + 4)
    if n[:4] != b"NARC" or n[hl:hl + 4] != b"BTAF" or n[gm:gm + 4] != b"GMIF":
        raise SystemExit("%s: unexpected NARC layout" % path)
    return s, hl, gm, n


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def msg_decode(b):
    n, seed = struct.unpack_from("<HH", b, 0)
    out = []
    for i in range(n):
        k = (seed * 0x2FD * (i + 1)) & 0xFFFF
        k2 = k | (k << 16)
        off, ln = struct.unpack_from("<II", b, 4 + 8 * i)
        off ^= k2
        ln ^= k2
        key = (0x91BD3 * (i + 1)) & 0xFFFF
        s = []
        for j in range(ln):
            s.append(struct.unpack_from("<H", b, off + 2 * j)[0] ^ key)
            key = (key + 0x493D) & 0xFFFF
        out.append(s)
    return seed, out


def msg_encode(seed, lines):
    n = len(lines)
    head = bytearray(struct.pack("<HH", n, seed))
    body = bytearray()
    base = 4 + 8 * n
    for i, s in enumerate(lines):
        k = (seed * 0x2FD * (i + 1)) & 0xFFFF
        k2 = k | (k << 16)
        head += struct.pack("<II", (base + len(body)) ^ k2, len(s) ^ k2)
        key = (0x91BD3 * (i + 1)) & 0xFFFF
        for c in s:
            body += struct.pack("<H", c ^ key)
            key = (key + 0x493D) & 0xFFFF
    return bytes(head + body)


def narc_members(n):
    hl = struct.unpack_from("<H", n, 0x0C)[0]
    bt = hl + u32(n, hl + 4)
    gm = bt + u32(n, bt + 4)
    if n[:4] != b"NARC" or n[hl:hl + 4] != b"BTAF" or n[bt:bt + 4] != b"BTNF" or n[gm:gm + 4] != b"GMIF":
        raise SystemExit("unexpected NARC layout")
    cnt = struct.unpack_from("<H", n, hl + 8)[0]
    return [bytes(n[gm + 8 + s:gm + 8 + e]) for s, e in (struct.unpack_from("<2I", n, hl + 12 + 8 * i) for i in range(cnt))]


def narc_rebuild(orig, files):
    hl = struct.unpack_from("<H", orig, 0x0C)[0]
    bt = hl + u32(orig, hl + 4)
    gm = bt + u32(orig, bt + 4)
    body = bytearray()
    spans = []
    for f in files:
        while len(body) % 4:
            body += b"\xff"
        spans.append((len(body), len(body) + len(f)))
        body += f
    while len(body) % 4:
        body += b"\xff"
    out = bytearray(orig[:hl + 12])
    for s, e in spans:
        out += struct.pack("<2I", s, e)
    out += orig[bt:gm]
    out += b"GMIF" + struct.pack("<I", 8 + len(body)) + bytes(body)
    struct.pack_into("<I", out, hl + 4, 12 + 8 * len(files))
    struct.pack_into("<H", out, hl + 8, len(files))
    struct.pack_into("<I", out, 8, len(out))
    if narc_members(bytes(out)) != list(files):
        raise SystemExit("NARC rebuild check failed; nothing written")
    return bytes(out)


def put_file(d, path, data):
    fnt, fntsz = u32(d, 0x40), u32(d, 0x44)
    fid = ndspy.fnt.load(bytes(d[fnt:fnt + fntsz])).idOf(path)
    fat, fatsz = u32(d, 0x48), u32(d, 0x4C)
    s, e = file_range(d, fid)
    starts = [x for x, y in (struct.unpack_from("<2I", d, fat + 8 * i) for i in range(fatsz // 8)) if y > x]
    nxt = min([x for x in starts if x > s] + [u32(d, 0x80)])
    if s + len(data) <= nxt:
        d[s:nxt] = b"\xff" * (nxt - s)
        d[s:s + len(data)] = data
        struct.pack_into("<I", d, fat + 8 * fid + 4, s + len(data))
        return "%s: in place" % path
    used = u32(d, 0x80)
    ns = (used + 0x1FF) & ~0x1FF
    if ns + len(data) > len(d):
        raise SystemExit("%s does not fit at the ROM end; nothing written" % path)
    d[s:e] = b"\xff" * (e - s)
    d[ns:ns + len(data)] = data
    struct.pack_into("<2I", d, fat + 8 * fid, ns, ns + len(data))
    struct.pack_into("<I", d, 0x80, ns + len(data))
    return "%s: moved to %X" % (path, ns)


def takeall_files(d):
    t = TAKEALL
    done = []
    for path, kind in ((t["scr"], "scripts"), (t["msg"], "messages")):
        fnt, fntsz = u32(d, 0x40), u32(d, 0x44)
        fid = ndspy.fnt.load(bytes(d[fnt:fnt + fntsz])).idOf(path)
        if fid is None:
            raise SystemExit("%s not found" % path)
        s, e = file_range(d, fid)
        orig = bytes(d[s:e])
        files = narc_members(orig)
        for row in t[kind]:
            i, osha = row[0], row[1]
            if sha1(files[i]) != osha:
                raise SystemExit("%s member %d is not the retail one; nothing written" % (path, i))
            if kind == "scripts":
                m = bytearray(files[i])
                for off, hx in row[2]:
                    nb = bytes.fromhex(hx)
                    m[off:off + len(nb)] = nb
                files[i] = bytes(m) + bytes.fromhex(row[3])
            else:
                seed, lines = msg_decode(files[i])
                if msg_encode(seed, lines) != files[i]:
                    raise SystemExit("%s member %d does not round-trip; nothing written" % (path, i))
                lines += [[int(x[k:k + 4], 16) for k in range(0, len(x), 4)] for x in row[2]]
                files[i] = msg_encode(seed, lines)
        done.append((path, narc_rebuild(orig, files)))
    return done


def where(reg, addr):
    if reg == 'narc':
        return "%s[%d]+%X" % (NARC[0], NARC[1], addr)
    return "%08X" % addr


def ndspy_version():
    try:
        from importlib.metadata import version
        return version("ndspy")
    except Exception:
        return "unknown"


def main():
    ap = argparse.ArgumentParser(description="Un-Nerf (UNTESTED beta) for Pokemon HeartGold / SoulSilver (USA)")
    ap.add_argument("rom", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--features", default=",".join(FEATURES))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--allow-other-sha1", action="store_true")
    a = ap.parse_args()
    if a.list:
        for sid, feat, reg, addr, osha, new, func in SITES:
            print("%-9s %-8s %-5s %-9s %3d bytes  %s" % (sid, feat, reg, where(reg, addr), len(new) // 2, func))
        for code, x in X4.items():
            for sid, reg, addr, old, new, func in x["sites"]:
                print("%-9s %-10s %-5s %08X   4 bytes  %s (%s)" % (sid, "exclusives", reg, addr, func, GAMES[code]["name"]))
            print("x-enc     exclusives %s %d encounter slots, ITCM %08X %d bytes (%s)" % (x["narc"], len(x["enc"].split(";")), x["cave"], len(x["blob"]) // 2, GAMES[code]["name"]))
        print("t-1       takeall    arm9  %08X   4 bytes  CallTask_NPCTrade task (both), ITCM %08X %d bytes" % (TAKEALL["task_literal"], TAKEALL["cave"], len(TAKEALL["blob"]) // 2))
        for i, osha, ow, tail in TAKEALL["scripts"]:
            print("t-scr     takeall    %s[%d] %d overwrites, %d bytes appended" % (TAKEALL["scr"], i, len(ow), len(tail) // 2))
        for i, osha, lines in TAKEALL["messages"]:
            print("t-msg     takeall    %s[%d] %d lines appended" % (TAKEALL["msg"], i, len(lines)))
        return 0
    if not a.rom:
        ap.error("give the ROM to patch")
    want = [f.strip() for f in a.features.split(",") if f.strip()]
    if not want:
        ap.error("no feature chosen; choose from %s" % ", ".join(FEATURES))
    for f in want:
        if f not in FEATURES:
            ap.error("unknown feature %r; choose from %s" % (f, ", ".join(FEATURES)))
    if "takeall" in want and "exclusives" not in want:
        ap.error("takeall needs exclusives")
    if cc is None:
        print("this script needs ndspy %s: pip install ndspy==%s" % (NDSPY, NDSPY))
        return 1
    out = a.out or os.path.splitext(a.rom)[0] + " [Un-Nerf UNTESTED].nds"
    if os.path.abspath(out) == os.path.abspath(a.rom):
        print("refusing to overwrite the input")
        return 1
    ver = ndspy_version()
    if ver != NDSPY:
        print("note: ndspy %s is installed; the published output SHA-1 was made with ndspy %s" % (ver, NDSPY))
    src = bytes(open(a.rom, "rb").read())
    d = bytearray(src)
    code = bytes(d[0x0C:0x10]).decode("ascii", "replace")
    if code not in GAMES:
        print("game code %r is not HeartGold (IPKE) or SoulSilver (IPGE) USA" % code)
        return 1
    g = GAMES[code]
    if d[0x1E] != 0:
        print("ROM revision is %d; this patch needs revision 0" % d[0x1E])
        return 1
    sha = sha1(src)
    if sha == g["out_sha1"]:
        print("this ROM is already patched")
        return 1
    if sha != g["clean_sha1"] and not a.allow_other_sha1:
        print("SHA-1 %s is not the clean %s (%s); pass --allow-other-sha1 to try anyway" % (sha, g["clean_name"], g["clean_sha1"]))
        return 1
    mods = {}
    plan = []
    for sid, feat, reg, addr, osha, new, func in SITES:
        if feat not in want:
            continue
        nb = bytes.fromhex(new)
        if reg == 'narc':
            base, size = narc_member(d)
            if addr + len(nb) > size:
                raise SystemExit("site %s outside its file" % sid)
            cur = bytes(d[base + addr:base + addr + len(nb)])
        else:
            if reg not in mods:
                mods[reg] = load(d, reg)
            m = mods[reg]
            o = addr - m["ram"]
            if o < 0 or o + len(nb) > len(m["data"]):
                raise SystemExit("address %08X is outside its code region" % addr)
            cur = bytes(m["data"][o:o + len(nb)])
        if cur == nb:
            print("site %s at %s is already patched; refusing a partly patched ROM" % (sid, where(reg, addr)))
            return 1
        if sha1(cur) != osha:
            print("site %s (%s at %s) does not hold the expected original bytes; nothing written" % (sid, func, where(reg, addr)))
            return 1
        if reg == 'narc' and sha1(bytes(d[base:base + size])) != NARC[2]:
            print("%s member %d is not the retail one; nothing written" % (NARC[0], NARC[1]))
            return 1
        plan.append((sid, reg, addr, nb, base + addr if reg == 'narc' else None))
    xplan = []
    if "exclusives" in want:
        x = X4[code]
        for sid, reg, addr, old, new, func in x["sites"]:
            if reg not in mods:
                mods[reg] = load(d, reg)
            m = mods[reg]
            o = addr - m["ram"]
            cur = bytes(m["data"][o:o + 4]).hex()
            if cur == new:
                print("site %s at %08X is already patched; refusing a partly patched ROM" % (sid, addr))
                return 1
            if cur != old:
                print("site %s (%s at %08X) does not hold the expected original bytes; nothing written" % (sid, func, addr))
                return 1
            plan.append((sid, reg, addr, bytes.fromhex(new), None))
        s0, hl, gm, n = narc_file(d, x["narc"])
        for e in x["enc"].split(";"):
            mi, off, old, new = e.split(",")
            mi, off = int(mi), int(off, 16)
            ms, me = struct.unpack_from("<2I", n, hl + 12 + 8 * mi)
            fo = s0 + gm + 8 + ms + off
            if me - ms != 0xC4 or bytes(d[fo:fo + 2]).hex() != old:
                print("%s member %d is not the retail encounter table; nothing written" % (x["narc"], mi))
                return 1
            xplan.append((fo, bytes.fromhex(new)))
        if "arm9" not in mods:
            mods["arm9"] = load(d, "arm9")
    if "takeall" in want:
        o = TAKEALL["task_literal"] - mods["arm9"]["ram"]
        cur = bytes(mods["arm9"]["data"][o:o + 4])[::-1].hex()
        if cur == TAKEALL["task_new"]:
            print("the trade task is already patched; refusing a partly patched ROM")
            return 1
        if cur != TAKEALL["task_old"]:
            print("the trade task literal at %08X is not as expected; nothing written" % TAKEALL["task_literal"])
            return 1
        tfiles = takeall_files(d)
    for fo, nb in xplan:
        d[fo:fo + len(nb)] = nb
    if "exclusives" in want:
        itcm_insert(mods["arm9"], X4[code]["cave"], X4[code]["arena_literal"], bytes.fromhex(X4[code]["blob"]))
    if "takeall" in want:
        itcm_insert(mods["arm9"], TAKEALL["cave"], TAKEALL["arena_literal"], bytes.fromhex(TAKEALL["blob"]))
        plan.append(("t-1", "arm9", TAKEALL["task_literal"], bytes.fromhex(TAKEALL["task_new"])[::-1], None))
    for sid, reg, addr, nb, fo in plan:
        if reg == 'narc':
            d[fo:fo + len(nb)] = nb
        else:
            m = mods[reg]
            o = addr - m["ram"]
            m["data"][o:o + len(nb)] = nb
    fat, fatsz = u32(src, 0x48), u32(src, 0x4C)
    starts = sorted(s for s, e in (struct.unpack_from("<2I", src, fat + 8 * i) for i in range(fatsz // 8)) if e > s)
    for reg in mods:
        print(repack(d, reg, mods[reg], starts))
    if "takeall" in want:
        for path, data in tfiles:
            print(put_file(d, path, data))
    if d[:0x15E] != src[:0x15E]:
        struct.pack_into("<H", d, 0x15E, crc16(d[:0x15E]))
    hd = [i for i in range(0x200) if d[i] != src[i]]
    if any(not (0x2C <= i < 0x30 or 0x50 <= i < 0x54 or 0x80 <= i < 0x84 or 0x15E <= i < 0x160) for i in hd):
        raise SystemExit("header changed; nothing written")
    with open(out, "wb") as f:
        f.write(d)
    outsha = sha1(d)
    print("%s: %d sites written (%s)%s" % (g["name"], len(plan), ", ".join(want), (", %d wild slots" % len(xplan)) if xplan else ""))
    print("output %s" % out)
    print("sha1   %s" % outsha)
    if sha == g["clean_sha1"] and set(want) == set(FEATURES):
        if outsha == g["out_sha1"]:
            print("matches the Un-Nerf UNTESTED build")
        else:
            print("note: differs from the Un-Nerf UNTESTED build %s (ndspy %s)" % (g["out_sha1"], ver))
    return 0


if __name__ == "__main__":
    sys.exit(main())
