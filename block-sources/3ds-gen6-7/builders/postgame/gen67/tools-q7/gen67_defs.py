PKHAX = "/home/gyarados/AI/Games/PKHaX/Un-Nerf-Compendium/PKHaX/PKHeX.Core"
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
UNNERF_ROOT = "/home/gyarados/AI/is2l-cloud/compendium-gen12"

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
        (1094, "Xerneas (X) / Yveltal (Y) re-battle done (q7 script patch xy_legend, Geosenge Town boulder)", R, "XY", "medium"),
        (319, "Claimed Kanto Starter from Sycamore (all three, owner answer 18; work 0059 cleared when checked)", G, "XY", "medium"),
    ],
    "oras": [
        (310, "Received Johto Starter (Birch, paired with work 0247)", G, "ORAS", "medium"),
        (349, "Received Sinnoh Starter (Birch, paired with work 0247)", G, "ORAS", "medium"),
        (311, "Received Unova Starter (Birch, paired with work 0247)", G, "ORAS", "medium"),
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
        (1098, "Rayquaza re-battle done (q7 script patch oras_rayquaza, Sky Pillar apex)", R, "ORAS", "medium"),
        (1461, "Master Ball field item, Team Magma / Team Aqua Hideout (item ball 7155)", G, "ORAS", "medium"),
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
        (789, "Root Fossil Disappeared from Route 111 (both fossils, owner answer 18)", G, "ORAS", "medium"),
        (790, "Claw Fossil Disappeared from Route 111 (both fossils, owner answer 18)", G, "ORAS", "medium"),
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
        (518, "Received Surfing Pikachu", G, "USUM", "low"),
        (590, "Haunted Trainers' School Drifloon battled (read from global script 715)", S, "USUM", "low"),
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
        (867, "Totem-Sized Gifts (Heahea Beach), all received back to none", 0, 6, 6),
        (790, "Haunted Trainers' School Gastly", 6, 7, 7),
    ],
}

WORK_PTR = {
    "xy": [
        (204, "Route 12 Breeder Lapras, given back to gift pending", 1, 2, 2),
    ],
    "oras": [
        (247, "Regional Starters (Birch), all received back to Johto pending", 0, 9, 9),
    ],
}

WORK_PTR_OPTIONAL = {
    "oras": [
        (217, "Cosplay Pikachu, received back to gift pending (owner switch, off by default)", 1, 2, 2),
    ],
}

WPTR_COMPANIONS_OPTIONAL = {
    "oras": {247: [74, 75, 76]},
}

CHK_CLEAR = {
    "xy": [
        (319, (59,)),
    ],
    "oras": [
        (310, (74,)),
        (349, (75,)),
        (311, (76,)),
    ],
}

OPTIN_QUESTIONS = {
    "sm": ["Route 8 fossils: Sun and Moon sell different fossils (a version split, not an in-game choice). Should each version sell both sets?"],
    "usum": ["Route 8 fossils: Ultra Sun and Ultra Moon sell different Gen 4-6 fossils (a version split, not an in-game choice). Should each version sell both sets?"],
}

OPTIN_ANSWERS = {
    "oras": [
        "Owner answer 17 (2026-12-02): Cosplay Pikachu stays opt-in only, so work 0217 stays in the all-optin folder.",
        "Owner answer 18 (2026-12-02): all three Birch starters of every region in the default build. The default 'all' folder clears each choice work (0074/0075/0076) when the game checks its 'received' flag (0310/0349/0311) after the Champion; the all-optin folder keeps the q3 clear at work 0247 = 9 as well.",
    ],
}

PENDING = {
    "xy": [
        dict(kind="story", name="Master Ball and Big Nugget from the Poke Ball Factory president", id=None, category="item",
             refused="Read from the script (zone 312, function 0x12D4): the gift is part of the factory scene, which only sets the scene's own flags 0722-0725, 0729-0732, 0738 and story works; the game keeps no 'received' flag to clear. A second Master Ball needs a new giver, which is a design choice for the owner."),
    ],
    "oras": [
    ],
    "sm": [
        dict(kind="story", name="Master Ball from Gladion (Aether Paradise scene)", id=None, category="item",
             refused="Read from the script (tools-q7/itemgifts.py follows the helper's arguments: global script 296, scene function 0x1E88 calls the gift helper 0x1B68 with item 1): the gift is one step of the story scene and the scene sets only its own object flags (0960 set, 0144 cleared); the game keeps no 'received' flag to clear. The only other Master Ball in the scripts is the Loto-ID first prize (global script 11, daily flag 3712), which already repeats."),
        dict(kind="flag", name="Necrozma, Ten Carat Hill", id=None, category="legendary",
             refused="Not in the event scripts: no Sun/Moon script starts static encounter 99 (Necrozma); it is a tall-grass encounter made by the game code after the Looker missions. The flag that stops it needs a before/after test-save diff on a real Sun or Moon save."),
        dict(kind="decision", name="Route 8 fossils sold per version (owner answer 18)", id=None, category="gift",
             refused="Sun and Moon sell different fossils at the Route 8 Fossil Restoration Center; this is a version split, not a choice made in the game, so it is left as retail until the owner says each version should sell both sets."),
    ],
    "usum": [
        dict(kind="story", name="Master Ball from Gladion (Aether Paradise scene)", id=None, category="item",
             refused="Read from the script (tools-q7/itemgifts.py: global script 302, scene function 0x1F14 calls the gift helper 0x1BD4 with item 1): the gift is one step of the story scene and no 'received' flag is kept. The only other Master Ball in the scripts is the Loto-ID first prize (global script 11, daily flag 4672), which already repeats."),
        dict(kind="decision", name="Route 8 fossils sold per version (owner answer 18)", id=None, category="gift",
             refused="Ultra Sun and Ultra Moon sell different Gen 4-6 fossils at the Route 8 Fossil Restoration Center; this is a version split, not a choice made in the game, so it is left as retail until the owner says each version should sell both sets."),
    ],
}

SCRIPT_FINDINGS = {
    "xy": [
        dict(name="Xerneas (X) / Yveltal (Y)", read="zone 341 scene function 0x1518: static encounter 12 (X) or 1 (Y) with the field, 2 / 3 from the cutscene; object flag 0948 and flag 0301 are set after it and the room cannot be entered again. The Secret HQ entrance is the boulder in the dead end north-west of Geosenge Town (zone 21, A spot script 22 at tile 45,18, retail line 'It's an ancient artifact?')",
             done="script patch xy_legend: pressing A on that boulder starts static encounter 12 / 1 when flag 0948 and the Champion flag 2640 are set and new flag 1094 is clear; the flag is set when the battle ends any way but a loss and is in FLAGS, so each Champion clear brings the battle back. Otherwise, and when party and boxes are full, the boulder shows its retail line"),
        dict(name="Jaw / Sail Fossil (Glittering Cave)", read="zone 304: the scene keeps the choice only in scratch works 0x4000-0x4002 and ends with work 0136 = 5, work 0139 = 2, flags 0644 and 0643 set, flag 0696 cleared; no flag records which fossil was taken",
             done="script patch xy_fossil (new flags 1086 Jaw given, 1087 Sail given, 1088 post-Champion turn)"),
        dict(name="Articuno / Zapdos / Moltres (Sea Spirit's Den)", read="zone 351: the zone start script arms the den (flag 0918 cleared, work 0230 = 1) when the roamer is waiting there; the battle function takes the species from the roamer, marks it caught on battle result 4 and sets flag 0918, work 0230 = 0",
             done="script patch xy_birds (new flags 1089 first bird caught in the den, 1090 extra battle running, 1091 Articuno, 1092 Zapdos, 1093 Moltres)"),
    ],
    "oras": [
        dict(name="Rayquaza (Sky Pillar, Delta Episode)", read="global script 31 function 0x3924 starts static encounter 28 and sets no flag; the Sky Pillar apex is zone 181 (Deoxys is its map object 4, flags 1041 / 2938) and work 0209 (16593) is the Delta Episode state there: 3 while the scene runs, 4 once Rayquaza has been met",
             done="script patch oras_rayquaza: a new A spot on the apex (zone 181, script 7, tile 40,23) starts static encounter 28 once work 0209 is 4, the Champion flag 2720 is set and new flag 1098 is clear; the flag is set when the battle ends any way but a loss, and by the zone start script while the Delta Episode scene runs, and it is in FLAGS so each Champion clear brings the battle back. Nothing happens when party and boxes are full"),
        dict(name="Master Ball (Team Magma / Team Aqua Hideout)", read="it is a field item ball, not a script gift: the item ball handler (global script 39) holds a table of item, count and flag index, script 7155 is item 1 and its flag is 1306 + 155 = 1461, which is also the spawn flag of the ball object in zones 097 and 174. No event script gives a Master Ball under a one-time flag (the others are the Loto-ID prize, daily flag 3056, and two prize tables)",
             done="flag 1461 added to FLAGS"),
        dict(name="Dialga, Palkia, Giratina, Tornadus, Thundurus, Landorus", read="no zone or global script names their species, encounter or captured flags (2915, 2916, 2919, 2924, 2925, 2928); the game's own Hall of Fame respawn list (global script 51, function 0x18B8: 22 captured checks, 22 defeated clears) does not hold them either",
             done="nothing to add: there is no defeated flag for them in the scripts; every flag on the game's own respawn list is already in FLAGS"),
    ],
    "sm": [
        dict(name="Alola starters from Hala", read="Iki Town zone script 5 is Hala (his lines carry voice tag 8 and it holds the grand trial question, text file 485 lines 16-21); it hands over to global scripts 30210, 31464, 30302 and 30322, which nothing else calls",
             done="script patch sm_hala in a/0/9/2 (new flags 1237-1239)"),
        dict(name="Alola starters from Hala, festival night and grand trial", read="story stages 8 and 16 of the same talk are answered inside the Iki Town zone script itself (zone file a/0/8/2 in Sun and Ultra Sun, a/0/8/3 in Moon and Ultra Moon, entry 18, the function that also calls global script 30322)",
             done="script patch hala_zone in that zone file: the same optional gift runs first at those two stages (same flags)"),
        dict(name="Ultra Beasts (Looker missions)", read="mission battles are scripts 250 and 372-374 (static encounters 39-42) and move work 0419 through 4, 6, 8, 10, 11; they set no per-species flag",
             done="unchanged: the species stay in the wild after each mission"),
    ],
    "usum": [
        dict(name="Alola starters from Hala", read="Iki Town zone script (function 0x2DC0) is Hala; it hands over to global scripts 53560, 31182, 31464, 30302 and 30322, which nothing else calls. The starter scene is global script 423 (work 0148 = 0 Rowlet, 1 Litten, 2 Popplio; gift index 0-2)",
             done="script patch usum_hala in a/0/9/2 for v1.0 and v1.2 (new flags 1765-1767)"),
        dict(name="Alola starters from Hala, festival night and grand trial", read="story stages 8 and 16 of the same talk are answered inside the Iki Town zone script itself (zone file a/0/8/2 in Sun and Ultra Sun, a/0/8/3 in Moon and Ultra Moon, entry 18, function 0x2DC0)",
             done="script patch hala_zone in that zone file: the same optional gift runs first at those two stages (same flags)"),
        dict(name="Haunted Trainers' School Drifloon", read="global script 715 (static encounter 238) sets flag 0590 after the battle; work 0784 is the school's state, not the Drifloon",
             done="flag 0590 added to FLAGS"),
    ],
}

SCRIPT_FLAGS = {
    "xy": dict(kalos=[1080, 1081, 1082], kanto=[1083, 1084, 1085], fossil=[1086, 1087, 1088], birds=[1089, 1090, 1091, 1092, 1093],
               legend_in_flags=[1094]),
    "oras": dict(hoenn=[1095, 1096, 1097], rayquaza_in_flags=[1098]),
    "sm": dict(hala=[1237, 1238, 1239]),
    "usum": dict(hala=[1765, 1766, 1767]),
}

WORK_PTR_REFUSED = {}

QR_CONSTS = {
    "sm": [("Magearna", 0xCBE05F18356504AC)],
    "usum": [("Magearna", 0xCBE05F18356504AC), ("Partner Cap Pikachu", 0xF44E94EA7D19A8D6)],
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


def wptr_list(game, optin=False):
    fam = GAMES[game]["family"]
    comp = WPTR_COMPANIONS_OPTIONAL.get(fam, {}) if optin else {}
    rules = [r + (tuple(comp.get(r[0], ())),) for r in WORK_PTR.get(fam, [])]
    if optin:
        rules += [r + ((),) for r in WORK_PTR_OPTIONAL.get(fam, [])]
    return rules


def has_optin(game):
    fam = GAMES[game]["family"]
    return bool(WORK_PTR_OPTIONAL.get(fam) or WPTR_COMPANIONS_OPTIONAL.get(fam))


def chk_clear_list(game):
    return CHK_CLEAR.get(GAMES[game]["family"], [])


def pending_list(game):
    return PENDING.get(GAMES[game]["family"], [])


def qr_list(game):
    return QR_CONSTS.get(GAMES[game]["family"], [])


CIA = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/DLC/"
HACKS = "/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/u09/3ds/"
HACK_UNNERF = "/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/u09/ctr/unnerf/"


def _targets():
    t = {}
    for k, g in GAMES.items():
        t[k] = dict(game=k, label="v1.0", source=dict(kind="clean"), unnerf=g["unnerf"], romfs="copy",
                    title="%s 1.0 (cartridge code)" % g["name"])
    upd = [
        ("X15", "X", "v1.5", "Pokemon X Update v1.5 (All) for Citra.cia", "e0343026b064",
         "gen6_xy/azahar-mods/0004000000055D00/v1.5/all"),
        ("Y15", "Y", "v1.5", "Pok\u00e9mon Y Update v1.5 (All) for Citra.cia", "df2fa3527a73",
         "gen6_xy/azahar-mods/0004000000055E00/v1.5/all"),
        ("S12", "S", "v1.2", "Pokemon Sun Update v1.2 for Citra - pokemonerdotcom.cia", "b53cddb1ef1c",
         "gen7_sm/azahar-mods/0004000000164800/v1.2/all"),
        ("M12", "M", "v1.2", "Pokemon Moon Update v1.2 for Citra - pokemonerdotcom.cia", "ff3a56730c2b",
         "gen7_sm/azahar-mods/0004000000175E00/v1.2/all"),
        ("OR14", "OR", "v1.4", "Pokemon Omega Ruby Update v1.4 for Citra - Pokemonerdotcom.cia", None, None),
        ("AS14", "AS", "v1.4", "Pokemon Alpha Sapphire  Update v1.4 for Citra - Pokemonerdotcom.cia", None, None),
        ("US12", "US", "v1.2", "Pokemon Ultra Sun v1.2 Update for Citra.cia", None, None),
        ("UM12", "UM", "v1.2", "Pokemon Ultra Moon v1.2 Update for Citra.cia", None, None),
    ]
    for key, game, label, fn, sha, un in upd:
        t[key] = dict(game=game, label=label, source=dict(kind="cia", path=CIA + fn, sha1=sha),
                      unnerf=un, romfs="copy" if un else "none",
                      title="%s %s update code" % (GAMES[game]["name"], label[1:]))
    hacks = [
        ("XtremeYangX", "X", "XtremeYang/Xtreme-Yang X/ExeFS/code.bin", False, "340feb41728e", None),
        ("RavYinY", "Y", "RavYin/Rav-Yin Y/ExeFS/code.bin", False, "4e75654dc0c5", None),
        ("RutileRuby", "OR", "Rutile_Ruby_679/Extra_Files/ROM_Files/exefs/code.bin", False, "9ab3e8efee1d",
         HACK_UNNERF + "Rutile_Ruby.code.bin"),
        ("StarSapphire", "AS", "Star_Sapphire_679/Extra_Files/ROM_Files/exefs/code.bin", False, "2aa1cb8631c9", None),
        ("RisingRuby", "OR", "RRSSv2.1/RRSSv2.1/Drop-In Files/Rising Ruby/Drop-It-In (CRO FOR LUMA3DS ONLY)/exe/.code.bin",
         True, None, None),
        ("SinkingSapphire", "AS", "RRSSv2.1/RRSSv2.1/Drop-In Files/Sinking Sapphire/Drop-It-In (CRO FOR LUMA3DS ONLY)/exe/.code.bin",
         True, None, None),
    ]
    for key, game, rel, comp, sha, hun in hacks:
        t[key] = dict(game=game, label="hack-" + key, source=dict(kind="codebin", path=HACKS + rel, compressed=comp, sha1=sha),
                      unnerf=GAMES[game]["unnerf"], romfs="none", hack_unnerf_code=hun,
                      title="%s (hack on %s 1.0)" % (key, GAMES[game]["name"]))
    return t


TARGETS = _targets()

SAME_CODE_HACKS = {
    "NovaSun": ("S", "novasun.json"),
    "UmbraMoon": ("M", "umbramoon.json"),
    "SupernovaSun": ("US", "supernovasun.json"),
    "PenumbraMoon": ("UM", "penumbramoon.json"),
}
