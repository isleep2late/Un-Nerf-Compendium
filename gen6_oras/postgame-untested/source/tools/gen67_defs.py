PKHAX = "/path/to/AI/Games/PKHaX/Un-Nerf-Compendium/PKHaX/PKHeX.Core"
SRC_FLAGS = {
    "xy": "Resources/text/script/gen6/flags_xy_en.txt",
    "oras": "Resources/text/script/gen6/flags_oras_en.txt",
    "sm": "Resources/text/script/gen7/flags_sm_en.txt",
    "usum": "Resources/text/script/gen7/flags_usum_en.txt",
}
SRC_CONST = {
    "xy": "Resources/text/script/gen6/const_xy_en.txt",
    "oras": "Resources/text/script/gen6/const_oras_en.txt",
    "sm": "Resources/text/script/gen7/const_sm_en.txt",
    "usum": "Resources/text/script/gen7/const_usum_en.txt",
}
UNNERF_ROOT = "/path/to/AI/is2l-cloud/compendium-gen12"

GAMES = {
    "X": dict(name="Pokemon X", family="xy", tid="0004000000055D00", clean_sha1="cee48dc75e07",
              unnerf="gen6_xy/azahar-mods/0004000000055D00/v1.0/all",
              flagbase=0x2F4, limit=0xD00, champ=2640, set=0x3E3250, check=0x140170, work=None),
    "Y": dict(name="Pokemon Y", family="xy", tid="0004000000055E00", clean_sha1="4a0c0b79fdfa",
              unnerf="gen6_xy/azahar-mods/0004000000055E00/v1.0/all",
              flagbase=0x2F4, limit=0xD00, champ=2640, set=0x3E3250, check=0x140170, work=None),
    "OR": dict(name="Pokemon Omega Ruby", family="oras", tid="000400000011C400", clean_sha1="f0a007360be0",
               unnerf="gen6_oras/azahar-mods/000400000011C400/all",
               flagbase=0x2F4, limit=0xD00, champ=2720, set=0x406B30, check=0x12FD48, work=None),
    "AS": dict(name="Pokemon Alpha Sapphire", family="oras", tid="000400000011C500", clean_sha1="8819d013d63a",
               unnerf="gen6_oras/azahar-mods/000400000011C500/all",
               flagbase=0x2F4, limit=0xD00, champ=2720, set=0x406B28, check=0x12FD48, work=None),
    "S": dict(name="Pokemon Sun", family="sm", tid="0004000000164800", clean_sha1="271b0c77432c",
              unnerf="gen7_sm/azahar-mods/0004000000164800/v1.0/all",
              flagbase=0x7D4, limit=0xF80, champ=3100, set=0x399FD8, check=0x49F05C, work=0x39A058),
    "M": dict(name="Pokemon Moon", family="sm", tid="0004000000175E00", clean_sha1="90b2a20adcf6",
              unnerf="gen7_sm/azahar-mods/0004000000175E00/v1.0/all",
              flagbase=0x7D4, limit=0xF80, champ=3100, set=0x399FD8, check=0x49F05C, work=0x39A058),
    "US": dict(name="Pokemon Ultra Sun", family="usum", tid="00040000001B5000", clean_sha1="d05602171c18",
               unnerf="gen7_usum/azahar-mods/00040000001B5000/all",
               flagbase=0x7D4, limit=0x1340, champ=4060, set=0x3A8A7C, check=0x4BB1F0, work=0x3A8AFC),
    "UM": dict(name="Pokemon Ultra Moon", family="usum", tid="00040000001B5100", clean_sha1="46be5f8a8502",
               unnerf="gen7_usum/azahar-mods/00040000001B5100/all",
               flagbase=0x7D4, limit=0x1340, champ=4060, set=0x3A8A80, check=0x4BB1F8, work=0x3A8B00),
}

R = "legendary"
S = "static"
G = "gift"
T = "trade"
E = "event"

FLAGS = {
    "xy": [
        (210, "Zygarde Captured", R, "XY", "low"),
        (886, "Zygarde Defeated", R, "XY", "low"),
        (211, "Mewtwo Captured", R, "XY", "low"),
        (1059, "Mewtwo Defeated", R, "XY", "low"),
        (321, "Snorlax Captured", S, "XY", "medium"),
        (631, "Snorlax Disappeared", S, "XY", "medium"),
        (949, "Received Lucario Gift", G, "XY", "medium"),
    ],
    "oras": [
        (744, "Groudon Defeated", R, "OR", "low"),
        (2935, "Groudon Captured", R, "OR", "low"),
        (743, "Kyogre Defeated", R, "AS", "low"),
        (2936, "Kyogre Captured", R, "AS", "low"),
        (304, "Ho-Oh Defeated", R, "OR", "low"),
        (2911, "Ho-Oh Captured", R, "OR", "low"),
        (305, "Lugia Defeated", R, "AS", "low"),
        (2910, "Lugia Captured", R, "AS", "low"),
        (2915, "Dialga Captured", R, "AS", "low"),
        (2916, "Palkia Captured", R, "OR", "low"),
        (2924, "Tornadus Captured", R, "OR", "low"),
        (2925, "Thundurus Captured", R, "AS", "low"),
        (2928, "Landorus Captured", R, "ORAS", "low"),
        (278, "Reshiram Defeated", R, "OR", "low"),
        (2926, "Reshiram Captured", R, "OR", "low"),
        (279, "Zekrom Defeated", R, "AS", "low"),
        (2927, "Zekrom Captured", R, "AS", "low"),
        (515, "Latias Disappeared (Southern Island, Eon Ticket)", E, "OR", "medium"),
        (2930, "Latias Captured", E, "OR", "medium"),
        (516, "Latios Disappeared (Southern Island, Eon Ticket)", E, "AS", "medium"),
        (2931, "Latios Captured", E, "AS", "medium"),
        (1041, "Deoxys Disappeared @ Sky Pillar", R, "ORAS", "low"),
        (2938, "Deoxys Captured @ Sky Pillar", R, "ORAS", "low"),
        (269, "Raikou Defeated", R, "ORAS", "low"),
        (2907, "Raikou Captured", R, "ORAS", "low"),
        (270, "Entei Defeated", R, "ORAS", "low"),
        (2908, "Entei Captured", R, "ORAS", "low"),
        (271, "Suicune Defeated", R, "ORAS", "low"),
        (2909, "Suicune Captured", R, "ORAS", "low"),
        (272, "Cobalion Defeated", R, "ORAS", "low"),
        (2921, "Cobalion Captured", R, "ORAS", "low"),
        (273, "Terrakion Defeated", R, "ORAS", "low"),
        (2922, "Terrakion Captured", R, "ORAS", "low"),
        (274, "Virizion Defeated", R, "ORAS", "low"),
        (2923, "Virizion Captured", R, "ORAS", "low"),
        (280, "Kyurem Defeated", R, "ORAS", "low"),
        (2929, "Kyurem Captured", R, "ORAS", "low"),
        (275, "Uxie Defeated", R, "ORAS", "low"),
        (2912, "Uxie Captured", R, "ORAS", "low"),
        (276, "Mesprit Defeated", R, "ORAS", "low"),
        (2913, "Mesprit Captured", R, "ORAS", "low"),
        (277, "Azelf Defeated", R, "ORAS", "low"),
        (2914, "Azelf Captured", R, "ORAS", "low"),
        (268, "Cresselia Defeated", R, "ORAS", "low"),
        (2920, "Cresselia Captured", R, "ORAS", "low"),
        (2919, "Giratina Captured", R, "ORAS", "low"),
        (356, "Heatran Defeated", R, "ORAS", "low"),
        (2917, "Heatran Captured", R, "ORAS", "low"),
        (1052, "Regirock Defeated", R, "ORAS", "low"),
        (2932, "Regirock Captured", R, "ORAS", "low"),
        (1053, "Regice Defeated", R, "ORAS", "low"),
        (2933, "Regice Captured", R, "ORAS", "low"),
        (1054, "Registeel Defeated", R, "ORAS", "low"),
        (2934, "Registeel Captured", R, "ORAS", "low"),
        (348, "Regigigas Defeated", R, "ORAS", "low"),
        (2918, "Regigigas Captured", R, "ORAS", "low"),
        (927, "Voltorb (1) Disappeared from New Mauville", S, "ORAS", "low"),
        (928, "Voltorb (2) Disappeared from New Mauville", S, "ORAS", "low"),
        (929, "Voltorb (3) Disappeared from New Mauville", S, "ORAS", "low"),
        (930, "Voltorb (4) Disappeared from New Mauville", S, "ORAS", "low"),
        (1044, "Electrode (1) Disappeared from Team Magma Hideout", S, "OR", "low"),
        (1045, "Electrode (2) Disappeared from Team Magma Hideout", S, "OR", "low"),
        (1042, "Electrode (1) Disappeared from Team Aqua Hideout", S, "AS", "low"),
        (1043, "Electrode (2) Disappeared from Team Aqua Hideout", S, "AS", "low"),
        (504, "Invisible Kecleon Disappeared (Route 119, Above the Waterfall)", S, "ORAS", "low"),
        (506, "Invisible Kecleon Disappeared (Route 120, Stairs)", S, "ORAS", "low"),
        (508, "Invisible Kecleon Disappeared (Route 120, Left of Long Grass Maze)", S, "ORAS", "low"),
        (510, "Invisible Kecleon Disappeared (Lavaridge Town)", S, "ORAS", "low"),
        (512, "Invisible Kecleon Disappeared (Mossdeep Space Center)", S, "ORAS", "low"),
        (302, "Spiritomb Defeated", S, "ORAS", "low"),
        (303, "Spiritomb Captured", S, "ORAS", "low"),
        (119, "Received Castform Gift (Weather Institute)", G, "ORAS", "low"),
        (249, "Received Beldum Gift (Mossdeep City Steven's House)", G, "ORAS", "low"),
        (147, "Received Wynaut Egg Gift (Lavaridge Town Hot-Springs)", G, "ORAS", "medium"),
        (187, "Received Togepi Egg Gift (Lavaridge Town Hot-Springs)", G, "ORAS", "medium"),
        (264, "Received Camerupt Gift (Battle Resort)", G, "ORAS", "low"),
        (265, "Received Sharpedo Gift (Battle Resort)", G, "ORAS", "low"),
    ],
    "sm": [
        (1216, "Received Gift Cosmog (second source of Solgaleo/Lunala)", G, "SM", "low"),
        (499, "Received Gift Type: Null", G, "SM", "low"),
        (493, "Received Gift Porygon", G, "SM", "low"),
        (504, "Received Gift Aerodactyl", G, "SM", "low"),
        (443, "Received Gift Eevee Egg", G, "SM", "low"),
        (3487, "Received Gift Magearna (QR constant still needed)", E, "SM", "medium"),
    ],
    "usum": [
        (4420, "Articuno Captured", R, "USUM", "low"),
        (4421, "Zapdos Captured", R, "USUM", "low"),
        (4422, "Moltres Captured", R, "USUM", "low"),
        (4423, "Mewtwo Captured", R, "USUM", "low"),
        (4260, "Raikou Captured", R, "US", "low"),
        (4261, "Entei Captured", R, "UM", "low"),
        (4262, "Suicune Captured", R, "USUM", "low"),
        (4263, "Lugia Captured", R, "UM", "low"),
        (4264, "Ho-Oh Captured", R, "US", "low"),
        (4285, "Regirock Captured", R, "USUM", "low"),
        (4286, "Regice Captured", R, "USUM", "low"),
        (4287, "Registeel Captured", R, "USUM", "low"),
        (4283, "Latias Captured", R, "UM", "low"),
        (4284, "Latios Captured", R, "US", "low"),
        (4289, "Kyogre Captured", R, "UM", "low"),
        (4288, "Groudon Captured", R, "US", "low"),
        (4290, "Rayquaza Captured", R, "USUM", "low"),
        (4265, "Uxie Captured", R, "USUM", "low"),
        (4266, "Mesprit Captured", R, "USUM", "low"),
        (4267, "Azelf Captured", R, "USUM", "low"),
        (4268, "Dialga Captured", R, "US", "low"),
        (4269, "Palkia Captured", R, "UM", "low"),
        (4270, "Heatran Captured", R, "US", "low"),
        (4271, "Regigigas Captured", R, "UM", "low"),
        (4272, "Giratina Captured", R, "USUM", "low"),
        (4273, "Cresselia Captured", R, "USUM", "low"),
        (4274, "Cobalion Captured", R, "USUM", "low"),
        (4275, "Terrakion Captured", R, "USUM", "low"),
        (4276, "Virizion Captured", R, "USUM", "low"),
        (4277, "Tornadus Captured", R, "US", "low"),
        (4278, "Thundurus Captured", R, "UM", "low"),
        (4279, "Reshiram Captured", R, "US", "low"),
        (4280, "Zekrom Captured", R, "UM", "low"),
        (4281, "Landorus Captured", R, "USUM", "low"),
        (4282, "Kyurem Captured", R, "USUM", "low"),
        (4424, "Xerneas Captured", R, "US", "low"),
        (4425, "Yveltal Captured", R, "UM", "low"),
        (1627, "Solgaleo/Lunala Captured (Mahalo Trail)", R, "USUM", "high"),
        (1552, "Necrozma Captured (Mount Lanakila)", R, "USUM", "medium"),
        (4370, "Stakataka in Poni Grove", R, "UM", "low"),
        (4371, "Blacephalon in Poni Grove", R, "US", "low"),
        (503, "Received Gift Cosmog (second source of Solgaleo/Lunala)", G, "USUM", "low"),
        (654, "Received Gift Type: Null (1)", G, "USUM", "low"),
        (1101, "Received Gift Type: Null (2)", G, "USUM", "low"),
        (269, "Received Gift Poipole", G, "USUM", "low"),
        (493, "Received Gift Porygon", G, "USUM", "low"),
        (504, "Received Gift Aerodactyl", G, "USUM", "low"),
        (443, "Received Gift Eevee Egg", G, "USUM", "low"),
        (4447, "Received Gift Magearna (QR constant still needed)", E, "USUM", "medium"),
        (4563, "Received Partner Cap Pikachu (QR constant still needed)", E, "USUM", "medium"),
        (547, "Defeated Bewear in Hau'oli City Shopping District", S, "USUM", "low"),
        (607, "Defeated Route 14 Frillish", S, "USUM", "low"),
        (1592, "Defeated Route 15 Sandygast", S, "UM", "low"),
    ],
}

FORCE_TRUE = {
    "oras": [
        (3010, "Received Eon Ticket", E, "ORAS", "high"),
    ],
}

WORKS = {
    "sm": [
        (432, "Tapu Koko", 3, 4, 5),
        (433, "Tapu Lele", 1, 2, 3),
        (434, "Tapu Bulu", 1, 2, 3),
        (404, "Tapu Fini", 3, 4, 5),
    ],
    "usum": [
        (432, "Tapu Koko", 3, 4, 5),
        (433, "Tapu Lele", 1, 2, 3),
        (434, "Tapu Bulu", 1, 2, 3),
        (404, "Tapu Fini", 3, 4, 5),
        (755, "Zygarde (Resolution Cave)", 1, 2, 5),
    ],
}

VERSION_OF = {"X": "X", "Y": "Y", "OR": "OR", "AS": "AS", "S": "S", "M": "M", "US": "US", "UM": "UM"}
SHARED = {"XY": ("X", "Y"), "ORAS": ("OR", "AS"), "SM": ("S", "M"), "USUM": ("US", "UM")}


def applies(tag, game):
    if tag in SHARED:
        return game in SHARED[tag]
    return tag == game


def flag_list(game):
    fam = GAMES[game]["family"]
    return [r for r in FLAGS.get(fam, []) if applies(r[3], game)]


def true_list(game):
    fam = GAMES[game]["family"]
    return [r for r in FORCE_TRUE.get(fam, []) if applies(r[3], game)]


def work_list(game):
    return WORKS.get(GAMES[game]["family"], [])
