"""R8b Gen 3 hack list: hack ROMs already on this machine (read in place, never written)."""
import os

PLAIN = "/mnt/hdd2/Pokemon_ROM_Hacks_Ready/Plain"
UNNERF = "/mnt/hdd2/Pokemon_ROM_Hacks_Ready/UnNerf"
UNTESTED = "/mnt/hdd2/Pokemon_ROM_Hacks_Ready/Untested"
REFSYM = "/home/gyarados/AI/is2l-cloud/v104-draft/hack-unnerf/refsym"

# key: (display, base, engine, plain file, plain sha1, un-nerf build file or None, profile id)
HACKS = [
    ("unbound", "Pokemon Unbound 2.1.1.1", "fr", "cfru", "Pokemon Unbound (v2.1.1.1) [FireRed].gba",
     "b4776b82a4c7915d0fadeaa27e013523f99dfd94", os.path.join(UNTESTED, "Pokemon Unbound (v2.1.1.1) [FireRed] [Un-Nerf UNTESTED].gba"), "unbound-2.1.1.1"),
    ("unbound-za", "Pokemon Unbound 2.1.1.1 + Z-A Megas 1.2", "fr", "cfru", "Pokemon Unbound (v2.1.1.1) + Z-A Megas (v1.2) [FireRed].gba",
     "5a4354488753896608125d4dbdaa33451b1fbeb7", os.path.join(UNTESTED, "Pokemon Unbound (v2.1.1.1) + Z-A Megas (v1.2) [FireRed] [Un-Nerf UNTESTED].gba"), None),
    ("radical-red", "Pokemon Radical Red 4.1", "fr", "cfru", "Pokemon Radical Red (v4.1) [FireRed].gba",
     "964f951a0fdaf209e4ea1344883ef0d557bb3a80", os.path.join(UNTESTED, "Pokemon Radical Red (v4.1) [FireRed] [Un-Nerf UNTESTED].gba"), "radical-red-4.1"),
    ("gaia", "Pokemon Gaia 3.2", "fr", "fr-binary", "Pokemon Gaia (v3.2) [FireRed].gba",
     "d5b1e77975fcda831e0e9a7b527906bf3f40ecd0", os.path.join(UNTESTED, "Pokemon Gaia (v3.2) [FireRed] [Un-Nerf UNTESTED].gba"), "gaia-3.2"),
    ("odyssey", "Pokemon Odyssey 4.1", "fr", "fr-binary", "Pokemon Odyssey (v4.1) [FireRed].gba",
     "22b15310616c36af5d7fff11198d2abe4759151d", os.path.join(UNTESTED, "Pokemon Odyssey (v4.1) [FireRed] [Un-Nerf UNTESTED].gba"), "odyssey-4.1"),
    ("vega", "Pokemon Vega Fairy Edition EX 1.4", "fr", "fr-binary", "Pokemon Vega Fairy Edition EX (v1.4) [FireRed].gba",
     "3875cd9eb97ac685811cc6a054d6c5564bfef9fa", os.path.join(UNTESTED, "Pokemon Vega Fairy Edition EX (v1.4) [FireRed] [Un-Nerf UNTESTED].gba"), "vega-fe-ex-1.4"),
    ("ghost-grey", "Pokemon Ghost Grey 1.03", "fr", "fr-binary", "Pokemon Ghost Grey Version (v1.03) [FireRed].gba",
     "46e1cbb178df0bed76f703dd2148e703b409e60d", os.path.join(UNTESTED, "Pokemon Ghost Grey Version (v1.03) [FireRed] [Un-Nerf UNTESTED].gba"), "ghost-grey-1.03"),
    ("inclement", "Pokemon Inclement Emerald 1.13 (Custom 1.5)", "em", "rhh-legacy", "Pokemon Inclement Emerald (v1.13, Custom 1.5 Update) [Emerald].gba",
     "ef575893a9a516fcc710370dbc384b381879d034", os.path.join(UNNERF, "Pokemon Inclement Emerald (v1.13, Custom 1.5 Update) [Emerald] [Un-Nerf Frontier].gba"), "inclement-emerald-1.13-c1.5"),
    ("elite-redux", "Pokemon Elite Redux 2.65 beta 2", "em", "elite-redux", "Pokemon Elite Redux (v2.65 beta 2) [Emerald].gba",
     "f1323126bc043f3ce931bcc670957930559eb515", os.path.join(UNNERF, "Pokemon Elite Redux (v2.65 beta 2) [Emerald] [Un-Nerf Frontier].gba"), "elite-redux-2.65b2"),
    ("scorched-silver", "Pokemon Scorched Silver 1.3", "em", "expansion-legacy", "Pokemon Scorched Silver (v1.3) [Emerald].gba",
     "67949d03fd3dbfcec7903857560128ae6438110b", os.path.join(UNNERF, "Pokemon Scorched Silver (v1.3) [Emerald] [Un-Nerf Frontier].gba"), "scorched-silver-1.3"),
    ("super-mariomon", "Super MarioMon Anniversary 1.5.1", "em", "expansion-legacy", "Super MarioMon Anniversary (v1.5.1) [Emerald].gba",
     "831fe0f97301f17b24a9cd4a64ef0520835c4dde", os.path.join(UNNERF, "Super MarioMon Anniversary (v1.5.1) [Emerald] [Un-Nerf Frontier].gba"), "super-mariomon-1.5.1"),
    ("tre-johto", "Pokemon Team Rocket Edition Johto 2025-04-30", "em", "expansion-legacy", "Pokemon Team Rocket Edition Johto Release (2025-04-30) [Emerald].gba",
     "126ec4b5a50d2ba9f15921d59a3b718f04a169b3", os.path.join(UNNERF, "Pokemon Team Rocket Edition Johto Release (2025-04-30) [Emerald] [Un-Nerf Frontier].gba"), "tre-johto-2025-04-30"),
    ("heart-and-soul", "Pokemon Heart & Soul 2.0.6", "em", "expansion", "Pokemon Heart & Soul (v2.0.6) [Emerald].gba",
     "79ee6df0869c1773c8c6a5f764afc1f8d833d8bb", os.path.join(UNTESTED, "Pokemon Heart & Soul (v2.0.6) [Emerald] [Un-Nerf UNTESTED].gba"), "heart-and-soul-2.0.6"),
    ("lazarus", "Pokemon Lazarus 2.0", "em", "expansion", "Pokemon Lazarus (v2.0) [Emerald].gba",
     "7dcdc7e280bc4631487e13dd37e6e0cea04adea6", os.path.join(UNTESTED, "Pokemon Lazarus (v2.0) [Emerald] [Un-Nerf UNTESTED].gba"), "lazarus-2"),
    ("seaglass", "Pokemon Emerald Seaglass 3.0", "em", "expansion", "Pokemon Emerald Seaglass (v3.0) [Emerald].gba",
     "b9f4d332d30fc88c379f9e037f9eae3b2755ead4", os.path.join(UNTESTED, "Pokemon Emerald Seaglass (v3.0) [Emerald] [Un-Nerf UNTESTED].gba"), "seaglass-3.0"),
    ("soulgold-gba", "Pokemon SoulGold GBA 1.1.4", "em", "expansion", "Pokemon SoulGold GBA (v1.1.4) [Emerald].gba",
     "ea5d369cc8a31cbf1cfacb7c9470ea670f08957b", os.path.join(UNTESTED, "Pokemon SoulGold GBA (v1.1.4) [Emerald] [Un-Nerf UNTESTED].gba"), "soulgold-gba-1.1.4"),
]
KEYS = ["key", "name", "base", "engine", "plain", "plainSha1", "unnerf", "profile"]
HACKS = [dict(zip(KEYS, h)) for h in HACKS]
for h in HACKS:
    h["plain"] = os.path.join(PLAIN, h["plain"])
    rs = os.path.join(REFSYM, (h["profile"] or "") + ".json.gz")
    h["refsym"] = rs if h["profile"] and os.path.exists(rs) else None
BYKEY = {h["key"]: h for h in HACKS}
