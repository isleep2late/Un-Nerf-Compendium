"""Rematch rosters per mainline game, Gens 1-9.

Each leader: key, name, role, types (theme; [] = mixed, i.e. Champion-style), reward, trainer_ref.
- types[0] is the theme type every real pick must carry; types[1:] (Gen 1 only) is the
  partner typing used for disguised fillers when the sprite species has no second type.
- reward: {"tm": n, "move": name} as given by the retail script (Gens 1-4 checked against
  the pret decomps' TM tables by rematch_teams.py; Gens 5-9 from the lead's knowledge,
  marked "verify": True -- the ROM lane re-gives whatever item the leader's own script gives).
  Gen 7 trials and kahunas give Z-Crystals, not TMs.
- trainer_ref: decomp constant names to resolve (first that exists wins), Gens 1-3 only.
"""

def L(key, name, role, types, reward=None, ref=None, games=None):
    return {"key": key, "name": name, "role": role, "types": list(types), "reward": reward,
            "trainer_ref": ref or [], "games": games}


def TM(n, move, verify=False):
    d = {"tm": n, "move": move}
    if verify:
        d["verify"] = True
    return d


def Z(item):
    return {"item": item, "kind": "z_crystal", "verify": True}


GEN1 = [
    L("brock", "Brock", "gym", ["Rock", "Ground"], TM(34, "Bide"), ["BROCK"]),
    L("misty", "Misty", "gym", ["Water"], TM(11, "BubbleBeam"), ["MISTY"]),
    L("lt_surge", "Lt. Surge", "gym", ["Electric"], TM(24, "Thunderbolt"), ["LT_SURGE"]),
    L("erika", "Erika", "gym", ["Grass", "Poison"], TM(21, "Mega Drain"), ["ERIKA"]),
    L("koga", "Koga", "gym", ["Poison"], TM(6, "Toxic"), ["KOGA"]),
    L("sabrina", "Sabrina", "gym", ["Psychic"], TM(46, "Psywave"), ["SABRINA"]),
    L("blaine", "Blaine", "gym", ["Fire"], TM(38, "Fire Blast"), ["BLAINE"]),
    L("giovanni", "Giovanni", "gym", ["Ground", "Rock"], TM(27, "Fissure"), ["GIOVANNI"]),
    L("lorelei", "Lorelei", "elite4", ["Ice", "Water"], None, ["LORELEI"]),
    L("bruno", "Bruno", "elite4", ["Fighting", "Rock"], None, ["BRUNO"]),
    L("agatha", "Agatha", "elite4", ["Ghost", "Poison"], None, ["AGATHA"]),
    L("lance", "Lance", "elite4", ["Dragon", "Flying"], None, ["LANCE"]),
    L("champion", "Blue (Champion)", "champion", [], None, ["RIVAL3"]),
]

GEN2_JOHTO = [
    L("falkner", "Falkner", "gym", ["Flying"], TM(31, "Mud-Slap"), ["FALKNER"]),
    L("bugsy", "Bugsy", "gym", ["Bug"], TM(49, "Fury Cutter"), ["BUGSY"]),
    L("whitney", "Whitney", "gym", ["Normal"], TM(45, "Attract"), ["WHITNEY"]),
    L("morty", "Morty", "gym", ["Ghost"], TM(30, "Shadow Ball"), ["MORTY"]),
    L("chuck", "Chuck", "gym", ["Fighting"], TM(1, "DynamicPunch"), ["CHUCK"]),
    L("jasmine", "Jasmine", "gym", ["Steel"], TM(23, "Iron Tail"), ["JASMINE"]),
    L("pryce", "Pryce", "gym", ["Ice"], TM(16, "Icy Wind"), ["PRYCE"]),
    L("clair", "Clair", "gym", ["Dragon"], TM(24, "DragonBreath"), ["CLAIR"]),
    L("will", "Will", "elite4", ["Psychic"], None, ["WILL"]),
    L("koga", "Koga", "elite4", ["Poison"], None, ["KOGA"]),
    L("bruno", "Bruno", "elite4", ["Fighting"], None, ["BRUNO"]),
    L("karen", "Karen", "elite4", ["Dark"], None, ["KAREN"]),
    L("champion", "Lance (Champion)", "champion", [], None, ["CHAMPION"]),
]
GEN2_KANTO = [
    L("lt_surge", "Lt. Surge", "gym_kanto", ["Electric"], None, ["LT_SURGE"]),
    L("sabrina", "Sabrina", "gym_kanto", ["Psychic"], None, ["SABRINA"]),
    L("erika", "Erika", "gym_kanto", ["Grass"], None, ["ERIKA"]),
    L("janine", "Janine", "gym_kanto", ["Poison"], None, ["JANINE"]),
    L("misty", "Misty", "gym_kanto", ["Water"], None, ["MISTY"]),
    L("brock", "Brock", "gym_kanto", ["Rock"], None, ["BROCK"]),
    L("blaine", "Blaine", "gym_kanto", ["Fire"], None, ["BLAINE"]),
    L("blue", "Blue (Viridian Gym)", "gym_kanto", [], None, ["BLUE"]),
    L("red", "Red (Mt. Silver)", "postgame", [], None, ["RED"]),
]

RSE = [
    L("roxanne", "Roxanne", "gym", ["Rock"], TM(39, "Rock Tomb"), ["TRAINER_ROXANNE_1", "TRAINER_ROXANNE"]),
    L("brawly", "Brawly", "gym", ["Fighting"], TM(8, "Bulk Up"), ["TRAINER_BRAWLY_1", "TRAINER_BRAWLY"]),
    L("wattson", "Wattson", "gym", ["Electric"], TM(34, "Shock Wave"), ["TRAINER_WATTSON_1", "TRAINER_WATTSON"]),
    L("flannery", "Flannery", "gym", ["Fire"], TM(50, "Overheat"), ["TRAINER_FLANNERY_1", "TRAINER_FLANNERY"]),
    L("norman", "Norman", "gym", ["Normal"], TM(42, "Facade"), ["TRAINER_NORMAN_1", "TRAINER_NORMAN"]),
    L("winona", "Winona", "gym", ["Flying"], TM(40, "Aerial Ace"), ["TRAINER_WINONA_1", "TRAINER_WINONA"]),
    L("tate_liza", "Tate & Liza", "gym", ["Psychic"], TM(4, "Calm Mind"), ["TRAINER_TATE_AND_LIZA_1", "TRAINER_TATE_AND_LIZA"]),
    L("wallace_gym", "Wallace", "gym", ["Water"], TM(3, "Water Pulse"), ["TRAINER_WALLACE"], games=["ruby", "sapphire"]),
    L("juan", "Juan", "gym", ["Water"], TM(3, "Water Pulse"), ["TRAINER_JUAN_1"], games=["emerald"]),
    L("sidney", "Sidney", "elite4", ["Dark"], None, ["TRAINER_SIDNEY"]),
    L("phoebe", "Phoebe", "elite4", ["Ghost"], None, ["TRAINER_PHOEBE"]),
    L("glacia", "Glacia", "elite4", ["Ice"], None, ["TRAINER_GLACIA"]),
    L("drake", "Drake", "elite4", ["Dragon"], None, ["TRAINER_DRAKE"]),
    L("champion", "Steven (Champion)", "champion", [], None, ["TRAINER_STEVEN"], games=["ruby", "sapphire"]),
    L("champion", "Wallace (Champion)", "champion", [], None, ["TRAINER_WALLACE"], games=["emerald"]),
]
FRLG = [
    L("brock", "Brock", "gym", ["Rock"], TM(39, "Rock Tomb"), ["TRAINER_LEADER_BROCK"]),
    L("misty", "Misty", "gym", ["Water"], TM(3, "Water Pulse"), ["TRAINER_LEADER_MISTY"]),
    L("lt_surge", "Lt. Surge", "gym", ["Electric"], TM(34, "Shock Wave"), ["TRAINER_LEADER_LT_SURGE"]),
    L("erika", "Erika", "gym", ["Grass"], TM(19, "Giga Drain"), ["TRAINER_LEADER_ERIKA"]),
    L("koga", "Koga", "gym", ["Poison"], TM(6, "Toxic"), ["TRAINER_LEADER_KOGA"]),
    L("sabrina", "Sabrina", "gym", ["Psychic"], TM(4, "Calm Mind"), ["TRAINER_LEADER_SABRINA"]),
    L("blaine", "Blaine", "gym", ["Fire"], TM(38, "Fire Blast"), ["TRAINER_LEADER_BLAINE"]),
    L("giovanni", "Giovanni", "gym", ["Ground"], TM(26, "Earthquake"), ["TRAINER_LEADER_GIOVANNI"]),
    L("lorelei", "Lorelei", "elite4", ["Ice"], None, ["TRAINER_ELITE_FOUR_LORELEI"]),
    L("bruno", "Bruno", "elite4", ["Fighting"], None, ["TRAINER_ELITE_FOUR_BRUNO"]),
    L("agatha", "Agatha", "elite4", ["Ghost"], None, ["TRAINER_ELITE_FOUR_AGATHA"]),
    L("lance", "Lance", "elite4", ["Dragon"], None, ["TRAINER_ELITE_FOUR_LANCE"]),
    L("champion", "Rival (Champion)", "champion", [], None, ["TRAINER_CHAMPION_FIRST_SQUIRTLE"]),
]

DPPT = [
    L("roark", "Roark", "gym", ["Rock"], TM(76, "Stealth Rock")),
    L("gardenia", "Gardenia", "gym", ["Grass"], TM(86, "Grass Knot")),
    L("maylene", "Maylene", "gym", ["Fighting"], TM(60, "Drain Punch")),
    L("crasher_wake", "Crasher Wake", "gym", ["Water"], TM(55, "Brine")),
    L("fantina", "Fantina", "gym", ["Ghost"], TM(65, "Shadow Claw")),
    L("byron", "Byron", "gym", ["Steel"], TM(91, "Flash Cannon")),
    L("candice", "Candice", "gym", ["Ice"], TM(72, "Avalanche")),
    L("volkner", "Volkner", "gym", ["Electric"], TM(57, "Charge Beam")),
    L("aaron", "Aaron", "elite4", ["Bug"]),
    L("bertha", "Bertha", "elite4", ["Ground"]),
    L("flint", "Flint", "elite4", ["Fire"]),
    L("lucian", "Lucian", "elite4", ["Psychic"]),
    L("champion", "Cynthia (Champion)", "champion", []),
]
HGSS = [
    L("falkner", "Falkner", "gym", ["Flying"], TM(51, "Roost")),
    L("bugsy", "Bugsy", "gym", ["Bug"], TM(89, "U-turn")),
    L("whitney", "Whitney", "gym", ["Normal"], TM(45, "Attract")),
    L("morty", "Morty", "gym", ["Ghost"], TM(30, "Shadow Ball")),
    L("chuck", "Chuck", "gym", ["Fighting"], TM(1, "Focus Punch")),
    L("jasmine", "Jasmine", "gym", ["Steel"], TM(23, "Iron Tail")),
    L("pryce", "Pryce", "gym", ["Ice"], TM(7, "Hail")),
    L("clair", "Clair", "gym", ["Dragon"], TM(59, "Dragon Pulse")),
    L("will", "Will", "elite4", ["Psychic"]),
    L("koga", "Koga", "elite4", ["Poison"]),
    L("bruno", "Bruno", "elite4", ["Fighting"]),
    L("karen", "Karen", "elite4", ["Dark"]),
    L("champion", "Lance (Champion)", "champion", []),
    L("lt_surge", "Lt. Surge", "gym_kanto", ["Electric"], TM(57, "Charge Beam")),
    L("sabrina", "Sabrina", "gym_kanto", ["Psychic"], TM(48, "Skill Swap")),
    L("misty", "Misty", "gym_kanto", ["Water"], TM(3, "Water Pulse")),
    L("erika", "Erika", "gym_kanto", ["Grass"], TM(19, "Giga Drain")),
    L("janine", "Janine", "gym_kanto", ["Poison"], TM(84, "Poison Jab")),
    L("brock", "Brock", "gym_kanto", ["Rock"], TM(80, "Rock Slide")),
    L("blaine", "Blaine", "gym_kanto", ["Fire"], TM(50, "Overheat")),
    L("blue", "Blue (Viridian Gym)", "gym_kanto", [], TM(92, "Trick Room")),
    L("red", "Red (Mt. Silver)", "postgame", []),
]

V = True
BW = [
    L("cilan", "Cilan", "gym", ["Grass"], TM(83, "Work Up", V)),
    L("chili", "Chili", "gym", ["Fire"], TM(83, "Work Up", V)),
    L("cress", "Cress", "gym", ["Water"], TM(83, "Work Up", V)),
    L("lenora", "Lenora", "gym", ["Normal"], TM(67, "Retaliate", V)),
    L("burgh", "Burgh", "gym", ["Bug"], TM(76, "Struggle Bug", V)),
    L("elesa", "Elesa", "gym", ["Electric"], TM(72, "Volt Switch", V)),
    L("clay", "Clay", "gym", ["Ground"], TM(78, "Bulldoze", V)),
    L("skyla", "Skyla", "gym", ["Flying"], TM(62, "Acrobatics", V)),
    L("brycen", "Brycen", "gym", ["Ice"], TM(79, "Frost Breath", V)),
    L("drayden", "Drayden", "gym", ["Dragon"], TM(82, "Dragon Tail", V), games=["black"]),
    L("iris_gym", "Iris", "gym", ["Dragon"], TM(82, "Dragon Tail", V), games=["white"]),
    L("shauntal", "Shauntal", "elite4", ["Ghost"]),
    L("marshal", "Marshal", "elite4", ["Fighting"]),
    L("grimsley", "Grimsley", "elite4", ["Dark"]),
    L("caitlin", "Caitlin", "elite4", ["Psychic"]),
    L("champion", "Alder (Champion)", "champion", []),
]
B2W2 = [
    L("cheren", "Cheren", "gym", ["Normal"], TM(83, "Work Up", V)),
    L("roxie", "Roxie", "gym", ["Poison"], TM(9, "Venoshock", V)),
    L("burgh", "Burgh", "gym", ["Bug"], TM(76, "Struggle Bug", V)),
    L("elesa", "Elesa", "gym", ["Electric"], TM(72, "Volt Switch", V)),
    L("clay", "Clay", "gym", ["Ground"], TM(78, "Bulldoze", V)),
    L("skyla", "Skyla", "gym", ["Flying"], TM(62, "Acrobatics", V)),
    L("drayden", "Drayden", "gym", ["Dragon"], TM(82, "Dragon Tail", V)),
    L("marlon", "Marlon", "gym", ["Water"], TM(55, "Scald", V)),
    L("shauntal", "Shauntal", "elite4", ["Ghost"]),
    L("marshal", "Marshal", "elite4", ["Fighting"]),
    L("grimsley", "Grimsley", "elite4", ["Dark"]),
    L("caitlin", "Caitlin", "elite4", ["Psychic"]),
    L("champion", "Iris (Champion)", "champion", []),
]

XY = [
    L("viola", "Viola", "gym", ["Bug"], TM(83, "Infestation", V)),
    L("grant", "Grant", "gym", ["Rock"], TM(39, "Rock Tomb", V)),
    L("korrina", "Korrina", "gym", ["Fighting"], TM(98, "Power-Up Punch", V)),
    L("ramos", "Ramos", "gym", ["Grass"], TM(86, "Grass Knot", V)),
    L("clemont", "Clemont", "gym", ["Electric"], TM(24, "Thunderbolt", V)),
    L("valerie", "Valerie", "gym", ["Fairy"], TM(99, "Dazzling Gleam", V)),
    L("olympia", "Olympia", "gym", ["Psychic"], TM(4, "Calm Mind", V)),
    L("wulfric", "Wulfric", "gym", ["Ice"], TM(13, "Ice Beam", V)),
    L("malva", "Malva", "elite4", ["Fire"]),
    L("siebold", "Siebold", "elite4", ["Water"]),
    L("wikstrom", "Wikstrom", "elite4", ["Steel"]),
    L("drasna", "Drasna", "elite4", ["Dragon"]),
    L("champion", "Diantha (Champion)", "champion", []),
]
ORAS = [
    L("roxanne", "Roxanne", "gym", ["Rock"], TM(39, "Rock Tomb", V)),
    L("brawly", "Brawly", "gym", ["Fighting"], TM(8, "Bulk Up", V)),
    L("wattson", "Wattson", "gym", ["Electric"], TM(72, "Volt Switch", V)),
    L("flannery", "Flannery", "gym", ["Fire"], TM(50, "Overheat", V)),
    L("norman", "Norman", "gym", ["Normal"], TM(67, "Retaliate", V)),
    L("winona", "Winona", "gym", ["Flying"], TM(19, "Roost", V)),
    L("tate_liza", "Tate & Liza", "gym", ["Psychic"], TM(4, "Calm Mind", V)),
    L("wallace_gym", "Wallace", "gym", ["Water"], TM(55, "Scald", V)),
    L("sidney", "Sidney", "elite4", ["Dark"]),
    L("phoebe", "Phoebe", "elite4", ["Ghost"]),
    L("glacia", "Glacia", "elite4", ["Ice"]),
    L("drake", "Drake", "elite4", ["Dragon"]),
    L("champion", "Steven (Champion)", "champion", []),
]

SMUSUM = [
    L("ilima", "Ilima", "captain", ["Normal"], Z("Normalium Z")),
    L("lana", "Lana", "captain", ["Water"], Z("Waterium Z")),
    L("kiawe", "Kiawe", "captain", ["Fire"], Z("Firium Z")),
    L("mallow", "Mallow", "captain", ["Grass"], Z("Grassium Z")),
    L("sophocles", "Sophocles", "captain", ["Electric"], Z("Electrium Z")),
    L("acerola_captain", "Acerola", "captain", ["Ghost"], Z("Ghostium Z")),
    L("mina", "Mina", "captain", ["Fairy"], Z("Fairium Z")),
    L("hala_kahuna", "Hala", "kahuna", ["Fighting"], Z("Fightinium Z")),
    L("olivia_kahuna", "Olivia", "kahuna", ["Rock"], Z("Rockium Z")),
    L("nanu", "Nanu", "kahuna", ["Dark"], Z("Darkinium Z")),
    L("hapu", "Hapu", "kahuna", ["Ground"], Z("Groundium Z")),
    L("hala_e4", "Hala", "elite4", ["Fighting"], games=["sun", "moon"]),
    L("molayne", "Molayne", "elite4", ["Steel"], games=["ultrasun", "ultramoon"]),
    L("olivia_e4", "Olivia", "elite4", ["Rock"]),
    L("acerola_e4", "Acerola", "elite4", ["Ghost"]),
    L("kahili", "Kahili", "elite4", ["Flying"]),
    L("champion", "Kukui (Champion)", "champion", [], games=["sun", "moon"]),
    L("champion", "Hau (Champion)", "champion", [], games=["ultrasun", "ultramoon"]),
]
LGPE = [
    L("brock", "Brock", "gym", ["Rock"], {"from_script": True}),
    L("misty", "Misty", "gym", ["Water"], {"from_script": True}),
    L("lt_surge", "Lt. Surge", "gym", ["Electric"], {"from_script": True}),
    L("erika", "Erika", "gym", ["Grass"], {"from_script": True}),
    L("koga", "Koga", "gym", ["Poison"], {"from_script": True}),
    L("sabrina", "Sabrina", "gym", ["Psychic"], {"from_script": True}),
    L("blaine", "Blaine", "gym", ["Fire"], {"from_script": True}),
    L("giovanni", "Giovanni", "gym", ["Ground"], {"from_script": True}),
    L("lorelei", "Lorelei", "elite4", ["Ice"]),
    L("bruno", "Bruno", "elite4", ["Fighting"]),
    L("agatha", "Agatha", "elite4", ["Ghost"]),
    L("lance", "Lance", "elite4", ["Dragon"]),
    L("champion", "Trace (Champion)", "champion", []),
]

SWSH = [
    L("milo", "Milo", "gym", ["Grass"], TM(10, "Magical Leaf", V)),
    L("nessa", "Nessa", "gym", ["Water"], TM(36, "Whirlpool", V)),
    L("kabu", "Kabu", "gym", ["Fire"], TM(38, "Will-O-Wisp", V)),
    L("bea", "Bea", "gym", ["Fighting"], TM(42, "Revenge", V), games=["sword"]),
    L("allister", "Allister", "gym", ["Ghost"], TM(77, "Hex", V), games=["shield"]),
    L("opal", "Opal", "gym", ["Fairy"], TM(87, "Draining Kiss", V)),
    L("gordie", "Gordie", "gym", ["Rock"], TM(48, "Rock Tomb", V), games=["sword"]),
    L("melony", "Melony", "gym", ["Ice"], TM(46, "Avalanche", V), games=["shield"]),
    L("piers", "Piers", "gym", ["Dark"], TM(85, "Snarl", V)),
    L("raihan", "Raihan", "gym", ["Dragon"], TM(99, "Breaking Swipe", V)),
    L("marnie", "Marnie", "cup", ["Dark"]),
    L("bede", "Bede", "cup", ["Fairy"]),
    L("hop", "Hop", "cup", []),
    L("champion", "Leon (Champion)", "champion", []),
]
BDSP = [dict(x, reward=({"from_script": True} if x["reward"] else None)) for x in DPPT]

SV = [
    L("katy", "Katy", "gym", ["Bug"], TM(21, "Pounce", V)),
    L("brassius", "Brassius", "gym", ["Grass"], TM(20, "Trailblaze", V)),
    L("iono", "Iono", "gym", ["Electric"], TM(48, "Volt Switch", V)),
    L("kofu", "Kofu", "gym", ["Water"], TM(22, "Chilling Water", V)),
    L("larry_gym", "Larry", "gym", ["Normal"], TM(25, "Facade", V)),
    L("ryme", "Ryme", "gym", ["Ghost"], TM(114, "Shadow Ball", V)),
    L("tulip", "Tulip", "gym", ["Psychic"], TM(120, "Psychic", V)),
    L("grusha", "Grusha", "gym", ["Ice"], TM(124, "Ice Spinner", V)),
    L("rika", "Rika", "elite4", ["Ground"]),
    L("poppy", "Poppy", "elite4", ["Steel"]),
    L("larry_e4", "Larry", "elite4", ["Flying"]),
    L("hassel", "Hassel", "elite4", ["Dragon"]),
    L("champion", "Geeta (Top Champion)", "champion", []),
    L("nemona", "Nemona (Champion rival)", "postgame", []),
    L("crispin", "Crispin", "elite4_dlc", ["Fire"]),
    L("amarys", "Amarys", "elite4_dlc", ["Steel"]),
    L("lacey", "Lacey", "elite4_dlc", ["Fairy"]),
    L("drayton", "Drayton", "elite4_dlc", ["Dragon"]),
    L("kieran", "Kieran (BB League Champion)", "champion_dlc", []),
]

# game -> (gen, showdown dex id, roster, notes)
GAMES = {
    "red": (1, "gen1", GEN1), "blue": (1, "gen1", GEN1), "yellow": (1, "gen1", GEN1),
    "gold": (2, "gen2", GEN2_JOHTO + GEN2_KANTO), "silver": (2, "gen2", GEN2_JOHTO + GEN2_KANTO),
    "crystal": (2, "gen2", GEN2_JOHTO + GEN2_KANTO),
    "ruby": (3, "gen3", RSE), "sapphire": (3, "gen3", RSE), "emerald": (3, "gen3", RSE),
    "firered": (3, "gen3", FRLG), "leafgreen": (3, "gen3", FRLG),
    "diamond": (4, "gen4", DPPT), "pearl": (4, "gen4", DPPT), "platinum": (4, "gen4", DPPT),
    "heartgold": (4, "gen4", HGSS), "soulsilver": (4, "gen4", HGSS),
    "black": (5, "gen5", BW), "white": (5, "gen5", BW), "black2": (5, "gen5", B2W2), "white2": (5, "gen5", B2W2),
    "x": (6, "gen6", XY), "y": (6, "gen6", XY), "omegaruby": (6, "gen6", ORAS), "alphasapphire": (6, "gen6", ORAS),
    "sun": (7, "gen7", SMUSUM), "moon": (7, "gen7", SMUSUM), "ultrasun": (7, "gen7", SMUSUM),
    "ultramoon": (7, "gen7", SMUSUM),
    "letsgopikachu": (7, "gen7letsgo", LGPE), "letsgoeevee": (7, "gen7letsgo", LGPE),
    "sword": (8, "gen8", SWSH), "shield": (8, "gen8", SWSH),
    "brilliantdiamond": (8, "gen8bdsp", BDSP), "shiningpearl": (8, "gen8bdsp", BDSP),
    "scarlet": (9, "gen9", SV), "violet": (9, "gen9", SV),
}

SKIPPED = {
    "legendsarceus": "no Gym Leaders, Elite Four or Champion (Wardens/nobles are not trainer rematches)",
    "legendsza": "no Gym Leaders, Elite Four or Champion (ranked battle zones); not covered",
    "scarlet/violet Titans": "the Titans are wild Pokemon, not trainers; their quest owner Arven is not a rematch trainer",
}


def roster_for(game):
    gen, dex, roster = GAMES[game]
    return gen, dex, [x for x in roster if not x["games"] or game in x["games"]]
