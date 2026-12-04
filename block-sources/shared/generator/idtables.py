"""Per-generation numeric id tables, read from the copies of the pret decomp constants in
src/pret and PKHeX's SpeciesConverter.cs in src/pkhex. Showdown's `num` is used where the
game uses the National Dex / global move, item and ability numbering (Gens 4+ for moves,
items and abilities; Gens 2, 4-8 for species), and is cross-checked against the decomps
where both exist (see selfcheck())."""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PRET = os.path.join(HERE, "src", "pret")


def norm(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


# ── RGBDS const parser (pokered / pokeyellow / pokecrystal) ────────────────────
def parse_asm(path):
    """Returns (name -> value, tm_number -> item value, hm_number -> item value)."""
    vals, tms, hms = {}, {}, {}
    cv = 0
    tm_n = 0
    hm_n = 0
    tc = 0  # pokecrystal trainerclass counter (__trainer_class__)
    in_macro = False
    num = lambda s: int(s[1:], 16) if s.startswith("$") else int(s, 0)
    for raw in open(path, encoding="utf-8", errors="replace"):
        line = raw.split(";")[0].strip()
        if not line:
            continue
        parts = line.replace(",", " ").split()
        op = parts[0]
        # check_teams fix: lines inside MACRO ... ENDM are definitions, not constants (the add_tm/add_hm and
        # trainer_const bodies hold a 'const' that shifted every TM/HM item id by one per macro).
        if op == "MACRO":
            in_macro = True
            continue
        if op == "ENDM":
            in_macro = False
            continue
        if in_macro:
            continue
        if op == "trainerclass":
            # pokecrystal: DEF \1 EQU __trainer_class__ ; __trainer_class__ += 1 ; const_def 1
            vals[parts[1]] = tc
            tc += 1
            cv = 1
            continue
        if op == "const_def":
            cv = num(parts[1]) if len(parts) > 1 else 0
        elif op == "const":
            vals[parts[1]] = cv
            cv += 1
        elif op == "const_skip":
            cv += num(parts[1]) if len(parts) > 1 else 1
        elif op == "const_next":
            cv = num(parts[1])
        elif op == "trainer_const":
            vals[parts[1]] = cv
            cv += 1
        elif op == "add_tm":
            tm_n += 1
            vals["TM_" + parts[1]] = cv
            tms[tm_n] = (cv, parts[1])
            cv += 1
        elif op == "add_hm":
            hm_n += 1
            vals["HM_" + parts[1]] = cv
            hms[hm_n] = (cv, parts[1])
            cv += 1
        elif op == "add_mt":
            cv += 1
    return vals, tms, hms


def parse_defines(path, prefix):
    out = {}
    pat = re.compile(r"#define\s+(%s\w+)\s+(\(?[^/\n]+)" % prefix)
    raw = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        m = pat.match(line.strip())
        if m:
            raw[m.group(1)] = m.group(2).strip()
    def ev(name, depth=0):
        if name in out:
            return out[name]
        if depth > 20 or name not in raw:
            return None
        expr = raw[name]
        expr2 = re.sub(r"[A-Z_][A-Z0-9_]*", lambda mm: str(ev(mm.group(0), depth + 1)), expr)
        try:
            v = int(eval(expr2, {"__builtins__": {}}))
        except Exception:
            return None
        out[name] = v
        return v
    for k in list(raw):
        ev(k)
    return {k: v for k, v in out.items() if v is not None}


def _by_norm(table, prefix=""):
    out = {}
    for k, v in table.items():
        if prefix and not k.startswith(prefix):
            continue
        key = norm(k[len(prefix):])
        out.setdefault(key, v)
    return out


GB_TYPE_NAMES = {"NORMAL": "Normal", "FIGHTING": "Fighting", "FLYING": "Flying", "POISON": "Poison",
                 "GROUND": "Ground", "ROCK": "Rock", "BUG": "Bug", "GHOST": "Ghost", "STEEL": "Steel",
                 "FIRE": "Fire", "WATER": "Water", "GRASS": "Grass", "ELECTRIC": "Electric",
                 "PSYCHIC_TYPE": "Psychic", "ICE": "Ice", "DRAGON": "Dragon", "DARK": "Dark"}
GEN5_TYPES = ["Normal", "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug", "Ghost", "Steel",
              "Fire", "Water", "Grass", "Electric", "Psychic", "Ice", "Dragon", "Dark"]
GEN6_TYPES = GEN5_TYPES + ["Fairy"]
NATURES = ["Hardy", "Lonely", "Brave", "Adamant", "Naughty", "Bold", "Docile", "Relaxed", "Impish", "Lax",
           "Timid", "Hasty", "Serious", "Jolly", "Naive", "Modest", "Mild", "Quiet", "Bashful", "Rash",
           "Calm", "Gentle", "Sassy", "Careful", "Quirky"]

# Showdown name -> decomp spelling differences that norm() does not absorb.
GB_SPECIES_ALIAS = {"nidoranf": "nidoranf", "nidoranm": "nidoranm", "mrmime": "mrmime", "farfetchd": "farfetchd"}
GB_MOVE_ALIAS = {"doubleslap": "doubleslap", "psychic": "psychicm", "selfdestruct": "selfdestruct",
                 "highjumpkick": "hijumpkick", "visegrip": "vicegrip", "thunderpunch": "thunderpunch",
                 "smokescreen": "smokescreen", "softboiled": "softboiled", "dynamicpunch": "dynamicpunch",
                 "ancientpower": "ancientpower", "dragonbreath": "dragonbreath", "extremespeed": "extremespeed",
                 "faintattack": "faintattack", "feintattack": "faintattack", "sandattack": "sandattack",
                 "conversion2": "conversion2", "solarbeam": "solarbeam", "bubblebeam": "bubblebeam",
                 "poisonpowder": "poisonpowder", "thundershock": "thundershock", "doubleedge": "doubleedge"}
GEN3_MOVE_ALIAS = {"visegrip": "vicegrip", "highjumpkick": "hijumpkick", "feintattack": "faintattack",
                   "smellingsalts": "smellingsalt", "selfdestruct": "selfdestruct"}
GB_ITEM_ALIAS = {"blackglasses": "blackglasses", "brightpowder": "brightpowder", "twistedspoon": "twistedspoon",
                 "nevermeltice": "nevermeltice", "silverpowder": "silverpowder", "miracleseed": "miracleseed",
                 "dragonfang": "dragonfang", "pinkbow": "pinkbow", "polkadotbow": "polkadotbow",
                 "miracleberry": "miracleberry", "mintberry": "mintberry", "goldberry": "goldberry",
                 "berserkgene": "berserkgene", "focusband": "focusband", "quickclaw": "quickclaw",
                 "kingsrock": "kingsrock", "scopelens": "scopelens", "leftovers": "leftovers",
                 "sharpbeak": "sharpbeak", "poisonbarb": "poisonbarb", "softsand": "softsand",
                 "hardstone": "hardstone", "spelltag": "spelltag", "metalcoat": "metalcoat",
                 "mysticwater": "mysticwater", "charcoal": "charcoal",
                 "magnet": "magnet", "berry": "berry", "blackbelt": "blackbelti", "przcureberry": "przcureberry",
                 "mysteryberry": "mysteryberry", "bitterberry": "bitterberry", "burntberry": "burntberry",
                 "iceberry": "iceberry", "psncureberry": "psncureberry", "lightball": "lightball",
                 "thickclub": "thickclub", "stick": "stick", "luckypunch": "luckypunch", "metalpowder": "metalpowder"}
GEN3_ITEM_ALIAS = {"brightpowder": "brightpowder", "twistedspoon": "twistedspoon", "nevermeltice": "nevermeltice",
                   "silverpowder": "silverpowder", "kingsrock": "kingsrock", "deepseatooth": "deepseatooth",
                   "deepseascale": "deepseascale", "blackglasses": "blackglasses"}


class Gen:
    """Id resolver for one generation (and decomp flavour)."""

    def __init__(self, gen, flavour):
        self.gen = gen
        self.flavour = flavour
        self.species = {}   # showdown id -> internal id
        self.moves = {}
        self.items = {}
        self.abilities = {}
        self.types = {}     # type name -> id
        self.tm_items = {}  # TM number -> item id
        self.trainers = {}  # decomp constant -> value
        self.source = {}
        getattr(self, "_load_" + flavour)()

    # Gen 1 -------------------------------------------------------------
    def _load_gb(self, game_dir):
        d = os.path.join(PRET, game_dir)
        mons, _, _ = parse_asm(os.path.join(d, "pokemon_constants.asm"))
        moves, _, _ = parse_asm(os.path.join(d, "move_constants.asm"))
        types, _, _ = parse_asm(os.path.join(d, "type_constants.asm"))
        items, tms, hms = parse_asm(os.path.join(d, "item_constants.asm"))
        trainers, _, _ = parse_asm(os.path.join(d, "trainer_constants.asm"))
        self._mons = {norm(k): v for k, v in mons.items() if k not in ("NO_MON",) and not k.startswith("NUM_")}
        self._moves = {norm(k): v for k, v in moves.items() if not k.startswith("NUM_")}
        self.types = {GB_TYPE_NAMES[k]: v for k, v in types.items() if k in GB_TYPE_NAMES}
        self._items = {norm(k): v for k, v in items.items()}
        self.tm_items = {n: v for n, (v, _m) in tms.items()}
        self.tm_moves = {n: m for n, (_v, m) in tms.items()}
        self.trainers = trainers
        self.source = {"species": f"src/pret/{game_dir}/pokemon_constants.asm",
                       "moves": f"src/pret/{game_dir}/move_constants.asm",
                       "types": f"src/pret/{game_dir}/type_constants.asm",
                       "items": f"src/pret/{game_dir}/item_constants.asm",
                       "trainers": f"src/pret/{game_dir}/trainer_constants.asm"}

    def _load_gen1(self):
        self._load_gb("pokered")

    def _load_gen1y(self):
        self._load_gb("pokeyellow")

    def _load_gen2(self):
        self._load_gb("pokecrystal")

    # Gen 3 -------------------------------------------------------------
    def _load_gen3(self):
        d = os.path.join(PRET, "pokeemerald")
        f = os.path.join(PRET, "pokefirered")
        self._mons = _by_norm(parse_defines(os.path.join(d, "species.h"), "SPECIES_"), "SPECIES_")
        self._moves = _by_norm(parse_defines(os.path.join(f, "moves.h"), "MOVE_"), "MOVE_")
        self._items = _by_norm(parse_defines(os.path.join(f, "items.h"), "ITEM_"), "ITEM_")
        self._abil = _by_norm(parse_defines(os.path.join(f, "abilities.h"), "ABILITY_"), "ABILITY_")
        t = parse_defines(os.path.join(d, "pokemon.h"), "TYPE_")
        self.types = {n: t["TYPE_" + n.upper()] for n in GEN5_TYPES}
        self.tm_items = {n: self._items[norm("TM%02d" % n)] for n in range(1, 51)}
        self.trainers = parse_defines(os.path.join(d, "opponents.h"), "TRAINER_")
        self.trainers_frlg = parse_defines(os.path.join(f, "opponents.h"), "TRAINER_")
        self.trainers_rs = parse_defines(os.path.join(PRET, "pokeruby-opponents.h"), "TRAINER_")
        self.source = {"species": "src/pret/pokeemerald/species.h", "moves": "src/pret/pokefirered/moves.h",
                       "items": "src/pret/pokefirered/items.h (Gen 3 item ids are shared by RSE and FRLG)",
                       "abilities": "src/pret/pokefirered/abilities.h", "types": "src/pret/pokeemerald/pokemon.h",
                       "trainers": "src/pret/pokeemerald/opponents.h (E), src/pret/pokeruby-opponents.h (RS), src/pret/pokefirered/opponents.h (FRLG)"}

    # Gen 4 -------------------------------------------------------------
    def _load_gen4(self):
        d = os.path.join(PRET, "pokeheartgold")
        self._mons = _by_norm(parse_defines(os.path.join(d, "species.h"), "SPECIES_"), "SPECIES_")
        self._moves = _by_norm(parse_defines(os.path.join(d, "moves.h"), "MOVE_"), "MOVE_")
        self._items = _by_norm(parse_defines(os.path.join(d, "items.h"), "ITEM_"), "ITEM_")
        self._abil = _by_norm(parse_defines(os.path.join(d, "abilities.h"), "ABILITY_"), "ABILITY_")
        t = parse_defines(os.path.join(d, "pokemon.h"), "TYPE_")
        self.types = {n: t["TYPE_" + n.upper()] for n in GEN5_TYPES}
        self.tm_items = {n: self._items[norm("TM%02d" % n)] for n in range(1, 93)}
        self.source = {"species": "src/pret/pokeheartgold/species.h (DPPt use the same National Dex ids)",
                       "moves": "src/pret/pokeheartgold/moves.h", "items": "src/pret/pokeheartgold/items.h",
                       "abilities": "src/pret/pokeheartgold/abilities.h", "types": "src/pret/pokeheartgold/pokemon.h"}

    # Gens 5-9 ----------------------------------------------------------
    def _load_modern(self):
        self.types = {n: i for i, n in enumerate(GEN5_TYPES if self.gen == 5 else GEN6_TYPES)}
        if self.gen in (5, 6, 7):
            # TM01-TM92 = 328-419, TM93-95 = 618-620 (Gen 5+), TM96-100 = 690-694 (Gen 6+)
            self.tm_items = {n: 327 + n for n in range(1, 93)}
            self.tm_items.update({n: 617 + (n - 92) for n in range(93, 96)})
            if self.gen >= 6:
                self.tm_items.update({n: 689 + (n - 95) for n in range(96, 101)})
        self.source = {"species": "National Dex number (Showdown num)" + (
            "; Gen 9 internal id from src/pkhex/SpeciesConverter.cs" if self.gen == 9 else ""),
            "moves": "move number (Showdown num)", "items": "item number (Showdown num)",
            "abilities": "ability number (Showdown num)",
            "types": "fixed Gen 5 order" if self.gen == 5 else "fixed Gen 6+ order (Fairy = 17)"}
        if self.gen == 9:
            self._g9 = _gen9_table()

    _load_gen5 = _load_modern
    _load_gen6 = _load_modern
    _load_gen7 = _load_modern
    _load_gen8 = _load_modern
    _load_gen9 = _load_modern

    # resolvers -----------------------------------------------------------
    def species_id(self, sp):
        if self.gen <= 3:
            key = norm(sp["name"])
            key = GB_SPECIES_ALIAS.get(key, key)
            return self._mons.get(key)
        if self.gen == 9:
            return _gen9_internal(self._g9, sp["num"])
        return sp["num"]

    def move_id(self, mv):
        if self.gen <= 2:
            key = GB_MOVE_ALIAS.get(mv["id"], mv["id"])
            v = self._moves.get(key)
            if v is None and mv["id"] == "psychic":
                v = self._moves.get("psychicm")
            return v
        if self.gen == 3:
            return self._moves.get(GEN3_MOVE_ALIAS.get(mv["id"], mv["id"]))
        if self.gen == 4:
            return self._moves.get(mv["id"], mv["num"])
        return mv["num"]

    def item_id(self, it):
        if it is None:
            return None
        if self.gen == 1:
            return None
        if self.gen == 2:
            return self._items.get(GB_ITEM_ALIAS.get(it["id"], it["id"]))
        if self.gen == 3:
            return self._items.get(GEN3_ITEM_ALIAS.get(it["id"], it["id"]))
        if self.gen == 4:
            return self._items.get(it["id"], it["num"])
        return it["num"]

    def ability_id(self, ab):
        if ab is None or self.gen <= 2:
            return None
        if self.gen == 3:
            return self._abil.get(ab["id"])
        if self.gen == 4:
            return self._abil.get(ab["id"], ab["num"])
        return ab["num"]

    def type_id(self, name):
        return self.types.get(name)


def _gen9_table():
    src = open(os.path.join(HERE, "src", "pkhex", "SpeciesConverter.cs"), encoding="utf-8").read()
    first = int(re.search(r"FirstUnalignedNational9\s*=\s*(\d+)", src).group(1))
    body = re.search(r"Table9NationalToInternal\s*=>\s*\[(.*?)\];", src, re.S).group(1)
    deltas = [int(x) for x in re.findall(r"-?\d+", body)]
    return first, deltas


def _gen9_internal(table, national):
    first, deltas = table
    shift = national - first
    if 0 <= shift < len(deltas):
        return national + deltas[shift]
    return national


GEN_FLAVOUR = {1: "gen1", 2: "gen2", 3: "gen3", 4: "gen4", 5: "gen5", 6: "gen6", 7: "gen7", 8: "gen8", 9: "gen9"}
_cache = {}


def for_game(gen, game):
    flav = "gen1y" if game == "yellow" else GEN_FLAVOUR[gen]
    if flav not in _cache:
        _cache[flav] = Gen(gen, flav)
    return _cache[flav]
