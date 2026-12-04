#!/usr/bin/env python3
import hashlib, json, os, re, shutil, subprocess, sys

W = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work'
PRET = '/home/gyarados/AI/pret'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else HERE
KEEP_TOP = {'rebuild-staging.py'}
CAP = 256 * 1024
TEXT_EXT = {'py', 'sh', 'c', 'h', 's', 'S', 'asm', 'inc', 'ld', 'lua', 'json', 'md', 'txt', 'tsv', 'mk', 'link',
            'cfg', 'toml', 'yml', 'yaml', 'js', 'pchtxt', 'diff', 'patch', 'csv', 'cs', 'cpp', 'hpp', 'x'}
TEXT_NAMES = {'Makefile', 'makefile', 'layout.link'}
SKIP_DIR = re.compile(r'^(out.*|logs?.*|__pycache__|build.*|partial-.*|tmp.*|roms|cache.*|\.git|nso|pool-out|work|'
                      r'hostchk|re|romfs.*|exefs.*|code-clean|extract.*|base|layers|DONE.*|venv|node_modules|test-chain|'
                      r'dumps?|baserom.*|retail.*|clean|addons|bps|ips|en-on|en-off|jp-on|jp-off|staging.*|pkg.*|zips?)$')
DATA_DIR = re.compile(r'^(tables?|data|scan|analysis|names|exh|scratch|re|dumps?|hack-rosters|il2cpp|msgdump|recipes)$')
DATA_EXT = {'json', 'tsv', 'txt', 'csv'}
DATA_NAME = re.compile(r'(hashes|known_strings|manifest\.tsv|caps-signatures|signatures|SHA1SUMS|addons-index|outputs|replacements|retail|baserom|'
                       r'\.names\.json$|dump|offsets-found|found|sites|scan|syms?\.json$|\.sym$|\.map$|gate\.out|'
                       r'run\.out|build_rc|chk_rc|logs\.rc)', re.I)
DENY_CLOSURE = {'emerald', 'frlg', 'ruby-sapphire', 'platinum', 'hgss', 'dp', 'gen5', 'gsc', 'package', 'multibot_copy',
                'psymew_copy', 'extract', 'mods', 'sv-work', 'pla-data', 'logs', 'data', 'tools', 'build', 'scratch',
                'base', 'postgame', 'switch-gen89', 'gen67', 'oak', 'spaceworld', 'rematch', 'work', 'code-q2'}
CONTAINERS = [W, W + '/postgame', W + '/postgame/switch-gen89', W + '/postgame/gen67', W + '/oak', W + '/rematch']

BLOCK_WORDS = ['LEVEL255', 'EVTOTAL', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS', 'CHOICES', 'PIECES', 'STARTERS',
               'BOTHOPTIONS', 'LEGENDS', 'ARCEUS', 'ROAMERS', 'GIFTS', 'GIFTSBOTH', 'RETURNS']

FAMILIES = [
    dict(name='gb-gen1', title='Game Boy, Gen 1',
         builders=['w1live-q15b/gen1/c7tools', 'w1live-q15b/gen1/formA', 'w1live-q15b/lg', 'oak/c7tools'],
         closure=[], deny=set(),
         switch='The blocks are assembler switches in the decomp tree: `DEF UNC_LEVEL255 EQU 1`, `DEF UNC_REMATCH EQU 1` and '
                '`DEF UNC_REMATCH_LIVE EQU 1` (constants.asm, or the file the overlay lists that holds them). Put a `;` in '
                'front of a line to leave that block out (`UNC_REMATCH_LIVE` off = the baked POOL teams). '
                '`builders/w1live-q15b/gen1/c7tools/c7build.py cfg_<tree>.py` rewrites the same lines for each variant it builds.',
         rebuild='Clone the public decomp named in UPSTREAM.txt at that commit, copy the overlay files over it (and apply any '
                 '`*.patch` with `git apply`), edit the switches, then `make` with rgbds 0.6.1. The shared generator the LIVE '
                 'form links is in `shared/generator/livegen-q15`.',
         games=[
             dict(dir='red-blue', title='Red and Blue (English)', blocks='LEVEL255, REMATCH (LIVE), REMATCH_POOL',
                  overlay=[('pokered', 'w1live-q15b/gen1/en-rby/pokered', None)], key='pokered'),
             dict(dir='yellow', title='Yellow (English)', blocks='LEVEL255, REMATCH (LIVE), REMATCH_POOL',
                  overlay=[('pokeyellow', 'w1live-q15b/gen1/en-rby/pokeyellow', None)], key='pokeyellow'),
             dict(dir='aka-midori-ao-english', title='Aka, Midori, Ao with English text (pocketrgb-en)',
                  blocks='LEVEL255, REMATCH (LIVE), REMATCH_POOL',
                  overlay=[('pocketrgb-en', 'w1live-q15b/gen1/rgb-en/en', PRET + '/pocketrgb-en')], key='rgb'),
             dict(dir='pikachu-japanese', title='Pikachu 1.0-1.3 (Japanese Yellow)', blocks='LEVEL255, REMATCH (LIVE), REMATCH_POOL',
                  overlay=[('pokeyellow-jp', 'w1live-q15b/gen1/yellow-jp/mod', None)], key='yjp'),
             dict(dir='aka-midori-ao-japanese', title='Aka, Midori, Ao (Japanese text, form A byte patches)',
                  blocks='LEVEL255, REMATCH (LIVE), REMATCH_POOL', overlay=[], key='formA',
                  note='These three are not rebuilt from a decomp: `builders/w1live-q15b/gen1/formA/build.sh` applies '
                       '`formA_rematch.py` with the switch file `unc_rematch_switch.asm` (the `DEF UNC_REMATCH_LIVE EQU 1` line; '
                       '`sw_pool.asm` is the same with it commented out) to the player\'s own built Un-Nerf ROM.'),
         ]),
    dict(name='gb-gen2', title='Game Boy Color, Gen 2',
         builders=['w1live-q15b/gsc/c7blocks', 'w1live-q15b/gsc/c7variants/tools'], closure=[], deny=set(),
         switch='The blocks are assembler switches in `includes.asm` of each tree: `DEF UNC_LEVEL255 EQU 1`, `DEF UNC_REMATCH EQU 1`, '
                '`DEF UNC_FACILITY255 EQU 1`, `DEF UNC_FACILITYHACKMONS EQU 1` (Crystal only for the facility pair), '
                '`DEF UNC_REMATCH_LIVE EQU 1` and `DEF UNC_FACILITYHACKMONS_LIVE EQU 1` (off = POOL). Put a `;` in front of a '
                'line to leave that block out. `builders/w1live-q15b/gsc/c7blocks/build.sh <letters>` sets them for you '
                '(n = none, L R F H, P = POOL).',
         rebuild='Clone the public decomp in UPSTREAM.txt at that commit, copy the overlay over it (apply any `*.patch`), edit '
                 '`includes.asm`, then `make crystal crystal11` or `make gold silver` with rgbds. The variant trees are the '
                 'same with one recipe change each (see the variant folder).',
         games=[
             dict(dir='gold-silver', title='Gold and Silver', blocks='LEVEL255, REMATCH, REMATCH_POOL',
                  overlay=[('pokegold', 'w1live-q15b/gsc/c7blocks/pokegold', None)], key='pokegold'),
             dict(dir='crystal', title='Crystal 1.0 and 1.1',
                  blocks='LEVEL255, REMATCH, REMATCH_POOL, FACILITY255, FACILITYHACKMONS, FACILITYHACKMONS_POOL',
                  overlay=[('pokecrystal', 'w1live-q15b/gsc/c7blocks/pokecrystal', None)], key='pokecrystal'),
         ] + [dict(dir='variant-' + v, title='Gold, Silver and Crystal, recipe variant ' + v,
                   blocks='the same blocks as the plain build',
                   overlay=[('pokegold', 'w1live-q15b/gsc/c7variants/%s/pokegold' % v, None,
                             ('w1live-q15b/gsc/c7blocks/pokegold', '../gold-silver/pokegold')),
                            ('pokecrystal', 'w1live-q15b/gsc/c7variants/%s/pokecrystal' % v, None,
                             ('w1live-q15b/gsc/c7blocks/pokecrystal', '../crystal/pokecrystal'))], key=v)
              for v in ['default', 'all_optin', 'bills_grandpa', 'elm_everstone', 'kurt_lure_ball', 'metal_coat',
                        'nugget_bridge', 'phone_gifts', 'rulings_off', 'togepi_egg']]),
    dict(name='spaceworld', title='Space World 1997 Gold and Silver',
         builders=['spaceworld-level255-r1'], closure=[], deny=set(),
         switch='One switch: `DEF UNC_LEVEL255 EQU 1` in `constants/battle_constants.asm` (English: `UNC_LEVEL255 EQU 1`). '
                'Comment it out and the build is the plain [Save] [Un-Nerf] build byte for byte.',
         rebuild='Clone the decomp in UPSTREAM.txt at that commit, copy the overlay over it, then `builders/spaceworld-level255-r1/'
                 'build-jp.sh` or `build-en.sh` (adapt the paths). The English `engine/unnerf/level255_en.asm` is the Japanese '
                 'level-255 code assembled and written out by `gen_en.py`; edit the Japanese source and run `gen_en.py` again.',
         games=[
             dict(dir='spaceworld-japanese', title='Space World 1997 Gold/Silver (Japanese, debug and non-debug)', blocks='LEVEL255',
                  overlay=[('pokegold-spaceworld', 'spaceworld-level255-r1/jp', None)], key='jp'),
             dict(dir='spaceworld-english', title='Space World 1997 Gold (English translation)', blocks='LEVEL255',
                  overlay=[('pokegold-spaceworld-en', 'spaceworld-level255-r1/en', None)], key='en'),
         ]),
    dict(name='gba-gen3', title='Game Boy Advance, Gen 3 retail',
         builders=[], closure=['postgame/gen3-live-k4-l2', 'postgame/gen3-live-r1-l2'], deny={'caps'},
         switch='`build.sh` of the lane folder lists one `BLOCKS+=(NAME)` line per block (LEVEL255, EVTOTAL, REMATCH, FACILITY255, '
                'FACILITYHACKMONS). Comment a line out to leave that block out; `REMATCH_MODE` / `FACILITYHACKMONS_MODE` = LIVE or POOL. '
                'The block code is `src/blocks.c` and the site table is `q7.py`.',
         rebuild='Run the lane\'s `build.sh` (FireRed, LeafGreen, Ruby, Sapphire: `builders/postgame/gen3-live-k4-l2`; Emerald: '
                 '`builders/postgame/gen3-live-r1-l2`) with devkitARM and agbcc against the player\'s own clean dump and Un-Nerf build; '
                 'it writes the add-ons and the all-blocks build.',
         games=[dict(dir=d, title=t, blocks='LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL)', key=k)
                for d, t, k in [('firered', 'FireRed', 'fr'), ('leafgreen', 'LeafGreen', 'lg'), ('ruby', 'Ruby', 'ruby'),
                                ('sapphire', 'Sapphire', 'sapphire'), ('emerald', 'Emerald', 'emerald')]]),
    dict(name='gba-gen3-hacks', title='Game Boy Advance, Gen 3 hacks',
         builders=[], closure=['postgame/gen3-hacks-live-l2', 'postgame/gen3-hacks-live-p2-l2', 'postgame/gen3-hacks-h1',
                               'postgame/gen3-hacks-h1-r1', 'postgame/gen3-hacks-h1-q13', 'postgame/gen3-hacks-k1'],
         deny={'caps'},
         switch='Each family folder has a `build.sh` with one `BLOCKS+=(NAME)` line per block (`builders/postgame/gen3-hacks-live-l2/'
                '{fr,em,x3}/build.sh`: PIECES, REMATCH, FACILITY255, FACILITYHACKMONS, CHOICES) and LIVE/POOL mode lines; LEVEL255 '
                'and EVTOTAL come from `gen3-hacks-h1` (TRE Johto: `gen3-hacks-h1-r1`; Unbound EVTOTAL: `gen3-hacks-h1-q13`; '
                'Elite Redux and SoulGold: `gen3-hacks-k1`). Comment a line out to leave the block out.',
         rebuild='Run the family `build.sh` (Heart & Soul: `builders/postgame/gen3-hacks-live-p2-l2/gate.sh`) against the player\'s '
                 'own hack ROM and its Un-Nerf build.',
         games=[dict(dir=d, title=t, blocks=b, key=k) for d, t, b, k in [
             ('unbound', 'Unbound', 'LEVEL255, EVTOTAL, REMATCH (+POOL), CHOICES, PIECES, facility blocks where present', 'unbound'),
             ('unbound-za-megas', 'Unbound + Z-A Megas', 'as Unbound', 'unbound'),
             ('radical-red', 'Radical Red', 'LEVEL255, EVTOTAL, REMATCH (+POOL), CHOICES, PIECES', 'radical'),
             ('gaia', 'Gaia', 'LEVEL255, EVTOTAL, REMATCH (+POOL), CHOICES, PIECES', 'gaia'),
             ('odyssey', 'Odyssey', 'LEVEL255, EVTOTAL, REMATCH (+POOL), CHOICES, PIECES', 'odyssey'),
             ('vega', 'Vega', 'LEVEL255, EVTOTAL, REMATCH (+POOL), CHOICES, PIECES', 'vega'),
             ('ghost-grey', 'Ghost Grey', 'LEVEL255, EVTOTAL, REMATCH (+POOL), CHOICES, PIECES', 'ghost'),
             ('inclement', 'Inclement Emerald', 'LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL), PIECES', 'inclement'),
             ('lazarus', 'Lazarus', 'as Inclement', 'lazarus'),
             ('seaglass', 'Seaglass', 'as Inclement', 'seaglass'),
             ('scorched-silver', 'Scorched Silver', 'as Inclement', 'scorched'),
             ('tre-johto', 'The Real Emerald: Johto (TRE Johto)', 'as Inclement; LEVEL255 from gen3-hacks-h1-r1', 'tre'),
             ('super-mariomon', 'Super MarioMon', 'as Inclement', 'mario'),
             ('heart-and-soul', 'Heart & Soul', 'as Inclement plus CHOICES; Dome and Factory LIVE', 'heart'),
             ('soulgold-gba', 'SoulGold GBA', 'as Inclement plus CHOICES', 'soulgold'),
             ('elite-redux', 'Elite Redux', 'as Inclement plus CHOICES', 'redux')]]),
    dict(name='nds-gen4-5', title='Nintendo DS, Gens 4-5 retail and hacks',
         builders=[], closure=['postgame/r2-rematch-g45-l2', 'postgame/r2-rematch-g45', 'postgame/r8c-hacks45'], deny={'caps'},
         switch='The BLOCKS lists are one line per block in `builders/postgame/e2-gen45/gen4/blocks_gen4.py` and `gen5/blocks_gen5.py` '
                '(retail) and `builders/postgame/hacks-gen45-live/h1_gen4.py` / `h1_gen5.py` (hacks); comment a line out to drop a '
                'block. LIVE or POOL: `SOURCE` in `builders/postgame/w3-live45/gen4/live_gen4.py`, `gen5/live_gen5.py` (hacks: '
                '`hacks-gen45-live/live_hack4.py`, `live_hack5.py`). The REMATCH post-create step: `POSTCREATE` in '
                '`builders/postgame/r2-rematch-g45-l2/pc45.py`. PIECES: `builders/postgame/r8c-hacks45`.',
         rebuild='Run the gates `builders/postgame/r2-rematch-g45-l2/{gen4/gate_pc4.py,gen5/gate_pc5.py,hacks/gate_pc_hack4.py,'
                 'hacks/gate_pc_hack5.py} LIVE|POOL [games]` with ndspy and devkitARM against the player\'s own ROM and Un-Nerf build.',
         games=[dict(dir=d, title=t, blocks=b, key=k) for d, t, b, k in [
             ('diamond-pearl', 'Diamond and Pearl', 'LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL)', 'Diamond'),
             ('platinum', 'Platinum', 'the five blocks, LIVE and POOL', 'Platinum'),
             ('heartgold-soulsilver', 'HeartGold and SoulSilver', 'the five blocks, LIVE and POOL', 'HeartGold'),
             ('black-white', 'Black and White', 'the five blocks, LIVE and POOL; PWT solo tournaments', 'Black'),
             ('black-2-white-2', 'Black 2 and White 2', 'the five blocks, LIVE and POOL', 'Black 2'),
             ('following-renegade-platinum', 'Following Renegade Platinum (+pieces)', 'the five blocks, LIVE and POOL; PIECES', 'frp'),
             ('blaze-black-2-redux', 'Blaze Black 2 Redux and its EVless build (+pieces)', 'the five blocks, LIVE and POOL; PIECES', 'bb2r'),
             ('volt-white-2-redux', 'Volt White 2 Redux and its EVless build (+pieces)', 'the five blocks, LIVE and POOL; PIECES', 'vw2r')]]),
    dict(name='3ds-gen6-7', title='Nintendo 3DS, Gens 6-7 retail and hacks',
         builders=[], closure=['postgame/gen67/live-z1-l2'], deny={'caps'},
         switch='`builders/postgame/gen67/live-z1-l2/tools/post67.py` has one line per block in `ENABLED`; put `#` in front of a '
                'line to leave that block out. LEVEL255/EVTOTAL come from `builders/postgame/gen67/caps-c5`. The hacks: '
                '`builders/postgame/gen67/live-z1-l2/hack-r3/build-r3.sh` and its tools.',
         rebuild='Run `builders/postgame/gen67/live-z1-l2/build-post.sh` (hacks: `hack-r3/build-r3.sh`) against the player\'s own '
                 'code.bin/exheader and RomFS.',
         games=[dict(dir=d, title=t, blocks='LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL), REMATCH+LEVEL255 layer', key=k)
                for d, t, k in [('x-y', 'X and Y', 'x'), ('omega-ruby-alpha-sapphire', 'Omega Ruby and Alpha Sapphire', 'or'),
                                ('sun-moon', 'Sun and Moon', 'sun'), ('ultra-sun-ultra-moon', 'Ultra Sun and Ultra Moon', 'us'),
                                ('rutile-ruby', 'Rutile Ruby (hack)', 'rutile'), ('star-sapphire', 'Star Sapphire (hack)', 'star'),
                                ('rising-ruby', 'Rising Ruby (hack)', 'rising'), ('sinking-sapphire', 'Sinking Sapphire (hack)', 'sinking'),
                                ('xtreme-yang-x', 'Xtreme Yang X (hack)', 'yang'), ('rav-yin-y', 'Rav Yin Y (hack)', 'yin'),
                                ('nova-sun', 'Nova Sun (hack)', 'nova'), ('umbra-moon', 'Umbra Moon (hack)', 'umbra'),
                                ('supernova-sun', 'Supernova Sun (hack)', 'supernova'), ('penumbra-moon', 'Penumbra Moon (hack)', 'penumbra')]]),
    dict(name='switch', title='Nintendo Switch',
         builders=['postgame/switch-gen89/bdsp-q14', 'postgame/switch-gen89/caps'],
         closure=['postgame/switch-gen89/w5-live-l2', 'postgame/switch-gen89/bdsp-q14-l2', 'postgame/switch-gen89/z2-live-l2',
                  'postgame/switch-gen89/w6-livelua', 'postgame/switch-gen89/za-q14'], deny=set(),
         switch='`builders/postgame/switch-gen89/q7blocks/build_q7.sh` (Sword/Shield, BDSP, Let\'s Go, Legends: Arceus, Scarlet/Violet), '
                '`bdsp-q14/build_q14.sh` (BDSP extra blocks) and `za-q14/build_za.sh` (Z-A) have one `BLOCKS+=(NAME)` line per block; '
                'comment a line out. LIVE/POOL: `REMATCH_VARIANT` / `FACILITYHACKMONS_VARIANT` in `w5-live-l2/build_w5.sh`, '
                '`IS2L_GEN_MODE` in `z2-live-l2/run_z2.sh` and `w6-livelua/run_w6.sh`. LEVEL255/EVTOTAL: `caps/build_caps.sh`.',
         rebuild='Run the build script for the game with the player\'s own ExeFS/RomFS extracted (hactool or the app\'s own reader) and '
                 'devkitA64 for the subsdk9 module.',
         games=[dict(dir=d, title=t, blocks=b, key=k) for d, t, b, k in [
             ('sword-shield', 'Sword and Shield', 'LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL), RETURNS', 'sword'),
             ('brilliant-diamond-shining-pearl', 'Brilliant Diamond and Shining Pearl',
              'LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL), STARTERS, BOTHOPTIONS, LEGENDS, ARCEUS, ROAMERS, GIFTS', 'bdsp'),
             ('lets-go', "Let's Go Pikachu and Eevee, and the Polished Pikachu / Enhanced Eevee hack", 'LEVEL255, REMATCH (+POOL), GIFTSBOTH', 'lgp'),
             ('legends-arceus', 'Legends: Arceus', 'LEVEL255, FACILITY255, FACILITYHACKMONS (+POOL)', 'pla'),
             ('legends-za', 'Legends: Z-A 1.0.0/1.0.1', 'LEVEL255, EVTOTAL', 'za'),
             ('scarlet-violet', 'Scarlet and Violet', 'LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL)', 'scarlet')]]),
]

SHARED = dict(name='shared', title='Shared team generator (every LIVE block)',
              roots=['rematch'], sub_skip={'out', 'logs', 'livegen', 'multibot_copy', 'psymew_copy'})


def sh(*a, cwd=None):
    return subprocess.run(list(a), cwd=cwd, capture_output=True, text=True).stdout


def git(tree, *a):
    return sh('git', '-C', tree, '-c', 'submodule.recurse=false', *a)


def ext_of(name):
    return name.rsplit('.', 1)[-1] if '.' in name else ''


HEX = re.compile(r'[0-9a-fA-F]{64,}')
ESC = re.compile(r'(?:\\x[0-9a-fA-F]{2}){32,}')
DB = re.compile(r'^\s*db\s+(.*)$', re.I | re.M)
BYTE = re.compile(r'\$[0-9a-fA-F]{2}\b')
RETAILKEY = re.compile(r'"(retail_hex|retail|old_hex|orig_hex|original_bytes|clean_hex)"\s*:')


def why_not(path, name, data, decomp, new_file=False):
    if not (ext_of(name) in TEXT_EXT or name in TEXT_NAMES):
        return 'not a source file type'
    if len(data) > CAP:
        return 'larger than 256 KiB (generated table or log, not hand-edited source)'
    if b'\0' in data:
        return 'binary'
    try:
        t = data.decode('utf-8')
    except UnicodeDecodeError:
        return 'not UTF-8 text'
    data_ext = ext_of(name) in DATA_EXT
    if not decomp and data_ext and DATA_NAME.search(name):
        return 'data or report produced from a game (signatures, dumps, names, sums), regenerated by the builder'
    if data_ext and RETAILKEY.search(t):
        return 'holds retail byte strings (retail_hex style keys)'
    if HEX.search(t):
        return 'holds a hex string of 32+ bytes (possible game bytes)'
    if ESC.search(t):
        return 'holds an escaped byte string of 32+ bytes (possible game bytes)'
    nb = sum(len(BYTE.findall(m)) for m in DB.findall(t))
    if nb >= 256 and not new_file:
        return 'raw byte table (%d db bytes; dump of game data)' % nb
    return None


class Stager:
    def __init__(self):
        self.manifest = []
        self.left = []

    def put(self, dst, data, src):
        p = os.path.join(OUT, dst)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)
        self.manifest.append((dst, len(data), hashlib.sha256(data).hexdigest(), src))

    def file(self, src, dst, decomp=False):
        name = os.path.basename(src)
        try:
            data = open(src, 'rb').read()
        except OSError as e:
            self.left.append((dst, src, 'unreadable: %s' % e))
            return False
        r = why_not(src, name, data, decomp)
        if r:
            self.left.append((dst, src, r))
            return False
        self.put(dst, data, src)
        return True

    def tree(self, root, dst, extra_skip=()):
        for dp, dns, fns in os.walk(root):
            keep = []
            for d in sorted(dns):
                full = os.path.join(dp, d)
                if DATA_DIR.match(d):
                    self.left.append((os.path.join(dst, os.path.relpath(full, root)) + '/', full,
                                      'directory of tables read from, or notes written about, a game or hack (game data); '
                                      'the builder regenerates it from the player\'s own dump'))
                    continue
                if SKIP_DIR.match(d) or d in extra_skip or d in ('obj', 'bin'):
                    continue
                if os.path.exists(os.path.join(full, '.git')) or os.path.exists(os.path.join(full, 'Makefile')) and \
                        os.path.isdir(os.path.join(full, 'engine')):
                    self.left.append((os.path.join(dst, os.path.relpath(full, root)), full,
                                      'whole decomp tree (staged as an overlay under the game folder where it is a block source)'))
                    continue
                keep.append(d)
            dns[:] = keep
            for f in sorted(fns):
                s = os.path.join(dp, f)
                if os.path.islink(s) or not os.path.isfile(s):
                    continue
                rel = os.path.relpath(s, root)
                if not (ext_of(f) in TEXT_EXT or f in TEXT_NAMES):
                    continue
                self.file(s, os.path.join(dst, rel))

    def overlay(self, tree, ref, dst, same_as=None):
        files = []
        info = {}
        if ref is None:
            head = git(tree, 'rev-parse', 'HEAD').strip()
            url = git(tree, 'remote', 'get-url', 'origin').strip()
            if url.startswith('/'):
                url = git(url, 'remote', 'get-url', 'origin').strip() or url
            info = dict(kind='git', upstream=url, commit=head)
            for line in git(tree, 'status', '--porcelain', '--untracked-files=all', '--no-renames').splitlines():
                st, p = line[:2], line[3:]
                if p.startswith('"'):
                    p = json.loads(p)
                files.append((st.strip(), p))
        else:
            head = git(ref, 'rev-parse', 'HEAD').strip()
            url = git(ref, 'remote', 'get-url', 'origin').strip()
            info = dict(kind='tree-compare', upstream=url, commit=head,
                        note='the work tree is not a git checkout; files that differ from this commit are listed')
            for dp, dns, fns in os.walk(tree):
                dns[:] = [d for d in dns if d not in ('.git', 'roms', 'out')]
                for f in fns:
                    s = os.path.join(dp, f)
                    rel = os.path.relpath(s, tree)
                    if not (ext_of(f) in TEXT_EXT or f in TEXT_NAMES):
                        continue
                    r = os.path.join(ref, rel)
                    if not os.path.exists(r):
                        files.append(('??', rel))
                    elif open(r, 'rb').read() != open(s, 'rb').read():
                        files.append(('M', rel))
        counts = dict(full=0, patch=0, deleted=0, left=0, same=0)
        if same_as:
            info['same_as'] = same_as[1]
        for st, rel in sorted(files, key=lambda x: x[1]):
            s = os.path.join(tree, rel)
            d = os.path.join(dst, 'overlay', rel)
            if st == 'D':
                counts['deleted'] += 1
                self.put(os.path.join(dst, 'overlay-deleted', rel + '.deleted'), b'', s)
                continue
            if not os.path.isfile(s) or not (ext_of(rel) in TEXT_EXT or os.path.basename(rel) in TEXT_NAMES):
                self.left.append((d, s, 'not a source file type (graphics, binary or build product)'))
                counts['left'] += 1
                continue
            data = open(s, 'rb').read()
            if same_as:
                b = os.path.join(same_as[0], rel)
                if os.path.isfile(b) and open(b, 'rb').read() == data:
                    counts['same'] += 1
                    continue
            r = why_not(s, os.path.basename(s), data, True, new_file=(st == '??'))
            if r is None:
                self.put(d, data, s)
                counts['full'] += 1
                continue
            if st == 'M' and ref is None:
                diff = git(tree, 'diff', '--no-color', '-U2', '--', rel).encode()
                r2 = None
                body = b'\n'.join(l for l in diff.splitlines() if l[:1] in (b'+', b'-') and not l.startswith((b'+++', b'---')))
                nb = len(BYTE.findall(body.decode('utf-8', 'replace')))
                if len(diff) > CAP or HEX.search(body.decode('utf-8', 'replace')) or nb > 64:
                    r2 = 'changed lines are themselves a byte table'
                if r2 is None:
                    self.put(os.path.join(dst, 'overlay-patches', rel + '.patch'), diff, s)
                    self.left.append((d, s, r + '; staged as a minimal git diff in overlay-patches/ instead'))
                    counts['patch'] += 1
                    continue
                r = r + '; ' + r2
            self.left.append((d, s, r))
            counts['left'] += 1
        info['counts'] = counts
        info['work_tree'] = tree
        self.put(os.path.join(dst, 'UPSTREAM.txt'), ('\n'.join('%s: %s' % (k, v) for k, v in info.items()) + '\n').encode(),
                 tree)
        return info


def candidates():
    c = {}
    for base in CONTAINERS:
        if not os.path.isdir(base):
            continue
        for d in os.listdir(base):
            p = os.path.join(base, d)
            if os.path.isdir(p) and len(d) > 3 and d not in DENY_CLOSURE and not SKIP_DIR.match(d):
                c.setdefault(d, []).append(p)
    return c


def closure(starts, deny):
    cands = candidates()
    seen, todo = set(), [os.path.join(W, s) for s in starts]
    rx = re.compile(r"""['"/]([A-Za-z0-9_.-]{4,})(?=['"/])""")
    while todo:
        r = todo.pop()
        if r in seen:
            continue
        seen.add(r)
        for dp, dns, fns in os.walk(r):
            if dp[len(r):].count('/') >= 3:
                dns[:] = []
            dns[:] = [d for d in dns if not SKIP_DIR.match(d) and not os.path.exists(os.path.join(dp, d, '.git'))]
            for f in fns:
                if not f.endswith(('.py', '.sh')):
                    continue
                try:
                    t = open(os.path.join(dp, f), errors='replace').read()
                except OSError:
                    continue
                for m in rx.finditer(t):
                    n = m.group(1)
                    if n in cands and n not in deny:
                        for p in cands[n]:
                            if not r.startswith(p + '/') and p != r and p not in seen and not p.startswith(W + '/rematch'):
                                todo.append(p)
    return sorted(seen)


def block_index(stg, prefix):
    idx = {b: [] for b in BLOCK_WORDS}
    for dst, size, sha, src in stg.manifest:
        if not dst.startswith(prefix) or not dst.endswith(('.py', '.sh', '.c', '.h', '.s', '.asm', '.inc', '.lua')):
            continue
        if re.match(r'(gate|test|check|uc_|emu|mock|prove|verify|cmp|compare)', os.path.basename(dst)):
            continue
        t = open(os.path.join(OUT, dst), errors='replace').read()
        for b in BLOCK_WORDS:
            n = len(re.findall(r'\b%s\b' % b, t))
            if n:
                idx[b].append((n, dst[len(prefix):]))
    return {b: [p for n, p in sorted(v, reverse=True)[:6]] for b, v in idx.items() if v}


def readme(fam, g, infos, files_for_key, bidx):
    L = ['# %s: block sources' % g['title'], '',
         'Family: %s. Blocks: %s.' % (fam['title'], g['blocks']), '',
         'These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, '
         'LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; '
         'see ../../LEFT-OUT.tsv for every file left out and why.', '',
         '## Turn a block off', '', fam['switch'], '']
    if g.get('note'):
        L += [g['note'], '']
    L += ['## Rebuild', '', fam['rebuild'], '',
          'The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team '
          'generator is in `../../shared/`. Every build reads the player\'s own dump; nothing here replaces it.', '']
    if infos:
        L += ['## Decomp overlay', '']
        for nm, inf in infos:
            c = inf['counts']
            L.append('- `%s/`: upstream %s at %s. %d files staged whole in `%s/overlay/`, %d as minimal diffs in '
                     '`%s/overlay-patches/`, %d deleted upstream files listed in `%s/overlay-deleted/`, %d left out.' %
                     (nm, inf['upstream'], inf['commit'], c['full'], nm, c['patch'], nm, c['deleted'], nm, c['left']))
            if inf.get('same_as'):
                L.append('  Copy `%s/overlay/` first, then this folder\'s overlay over it: %d changed files of this variant are '
                         'identical to that one and are not repeated here.' % (inf['same_as'], c['same']))
        L.append('')
    if files_for_key:
        L += ['## Builder files that name this game', ''] + ['- `../builders/%s`' % f for f in files_for_key[:15]] + ['']
    if bidx:
        L += ['## Where each block is (files that name it most)', '']
        for b, fs in bidx.items():
            L.append('- %s: %s' % (b, ', '.join('`%s`' % f for f in fs)))
        L.append('')
    return '\n'.join(L).encode()


def main():
    os.makedirs(OUT, exist_ok=True)
    for e in os.listdir(OUT):
        if e in KEEP_TOP:
            continue
        p = os.path.join(OUT, e)
        shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
    stg = Stager()
    summary = []
    for r in SHARED['roots']:
        stg.tree(os.path.join(W, r), os.path.join('shared', 'generator'), extra_skip=SHARED['sub_skip'])
    for fam in FAMILIES:
        roots = [os.path.join(W, b) for b in fam['builders']]
        if fam['closure']:
            roots += closure(fam['closure'], DENY_CLOSURE | fam['deny'])
        roots = sorted(set(r for r in roots if os.path.isdir(r) and not r.startswith(W + '/rematch')))
        top = [r for r in roots if not any(r != o and r.startswith(o + '/') for o in roots)]
        for r in top:
            stg.tree(r, os.path.join(fam['name'], 'builders', os.path.relpath(r, W)))
        bprefix = fam['name'] + '/builders/'
        builder_files = [d for d, *_ in stg.manifest if d.startswith(bprefix)]
        for g in fam['games']:
            gdir = os.path.join(fam['name'], g['dir'])
            infos = []
            for ov in g.get('overlay', []):
                nm, tree, ref = ov[:3]
                same = None
                if len(ov) > 3:
                    same = (os.path.join(W, ov[3][0]), ov[3][1])
                t = tree if tree.startswith('/') else os.path.join(W, tree)
                infos.append((nm, stg.overlay(t, ref, os.path.join(gdir, nm), same)))
            key = g.get('key')
            hits = []
            if key:
                rx = re.compile(re.escape(key), re.I if len(key) > 3 else 0)
                for d in builder_files:
                    if rx.search(os.path.basename(d)):
                        hits.append(d[len(bprefix):])
                if len(hits) < 3:
                    rk = re.compile(r"""['"]%s['"]""" % re.escape(key))
                    for d in builder_files:
                        if d[len(bprefix):] in hits or not d.endswith(('.py', '.sh')):
                            continue
                        if rk.search(open(os.path.join(OUT, d), errors='replace').read()):
                            hits.append(d[len(bprefix):])
            bidx = block_index(stg, gdir + '/') if infos else block_index(stg, bprefix)
            stg.put(os.path.join(gdir, 'README.md'), readme(fam, g, infos, sorted(hits), bidx), 'generated')
        summary.append((fam['name'], [os.path.relpath(r, W) for r in top]))
    lines = ['# is2l v1.0.4 Un-Nerf block sources (staging for the Un-Nerf Compendium)', '',
             'UNTESTED DRAFT staging tree, made by `rebuild-staging.py` from unc-gbjp/work. Owner\'s model: go into the source, '
             'comment out whatever block you do not want, then build and patch your own dump.', '',
             '- `<family>/<game-or-hack>/README.md`: how to turn a block off and rebuild; decomp overlays for the Game Boy games.',
             '- `<family>/builders/`: the builder sources of that family, paths as under unc-gbjp/work.',
             '- `shared/generator/`: the team generator (rematch/) every LIVE block links.',
             '- `MANIFEST.tsv`: path, size, sha256, source. `LEFT-OUT.tsv`: every file not staged and why.', '',
             '## Builder folders per family', '']
    for n, t in summary:
        lines.append('- %s: %s' % (n, ', '.join('`%s`' % x for x in t)))
    stg.put('README.md', ('\n'.join(lines) + '\n').encode(), 'generated')
    self_data = open(os.path.join(HERE, 'rebuild-staging.py'), 'rb').read()
    if OUT != HERE:
        stg.put('rebuild-staging.py', self_data, os.path.join(HERE, 'rebuild-staging.py'))
    else:
        stg.manifest.append(('rebuild-staging.py', len(self_data), hashlib.sha256(self_data).hexdigest(), 'this script'))
    with open(os.path.join(OUT, 'LEFT-OUT.tsv'), 'w') as f:
        f.write('path\tsource\treason\n')
        for d, s, r in sorted(stg.left):
            f.write('%s\t%s\t%s\n' % (d, s, r))
    with open(os.path.join(OUT, 'MANIFEST.tsv'), 'w') as f:
        f.write('path\tsize\tsha256\tsource\n')
        for d, n, h, s in sorted(stg.manifest):
            f.write('%s\t%d\t%s\t%s\n' % (d, n, h, s))
    tot = sum(n for _, n, _, _ in stg.manifest)
    print('staged %d files, %.1f MB; left out %d' % (len(stg.manifest), tot / 1e6, len(stg.left)))


if __name__ == '__main__':
    main()
