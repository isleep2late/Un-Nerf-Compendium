'use strict';
// Read-only snapshot of the local Pokemon Showdown build (Hackmons Cove fork at PS_DIR)
// into data/showdown-<dexid>.json. Nothing is written under PS_DIR.
// Usage: node export_showdown.js <PS_DIR> <outdir>
const path = require('path');
const fs = require('fs');
const repo = process.argv[2] || '/srv/phnn/pokemon-showdown';
const outdir = process.argv[3] || path.join(__dirname, 'data');
global.Config = {routes: {root: 'x', client: 'x', dex: 'x', replays: 'x'}};
const {Dex} = require(path.join(repo, 'dist/sim/dex'));

const DEXES = ['gen1', 'gen2', 'gen3', 'gen4', 'gen5', 'gen6', 'gen7', 'gen7letsgo', 'gen8', 'gen8bdsp', 'gen9'];
for (const id of DEXES) {
	const dex = /^gen\d$/.test(id) ? Dex.forGen(Number(id[3])) : Dex.mod(id);
	const gen = dex.gen;
	const species = {};
	for (const s of dex.species.all()) {
		if (!s.exists || s.num <= 0) continue;
		species[s.id] = {
			id: s.id, name: s.name, num: s.num, gen: s.gen, types: s.types, baseStats: s.baseStats,
			bst: s.bst, evos: s.evos, prevo: s.prevo || '', nfe: !!s.nfe, isNonstandard: s.isNonstandard || null,
			forme: s.forme || '', baseSpecies: s.baseSpecies, battleOnly: s.battleOnly || null,
			requiredItem: s.requiredItem || s.requiredItems || null, requiredMove: s.requiredMove || null,
			changesFrom: s.changesFrom || null, cosmetic: !!s.isCosmeticForme,
			abilities: s.abilities, tags: s.tags || [], tier: s.tier || '', natDexTier: s.natDexTier || '',
		};
	}
	const moves = {};
	for (const m of dex.moves.all()) {
		if (!m.exists || m.num <= 0) continue;
		moves[m.id] = {
			id: m.id, name: m.name, num: m.num, gen: m.gen, type: m.type, category: m.category,
			basePower: m.basePower, accuracy: m.accuracy === true ? 101 : m.accuracy, priority: m.priority,
			pp: m.pp, flags: m.flags, heal: m.heal || null, drain: m.drain || null, recoil: m.recoil || null,
			isZ: !!m.isZ, isMax: !!m.isMax, isNonstandard: m.isNonstandard || null, ohko: !!m.ohko,
			selfdestruct: m.selfdestruct || null, multihit: m.multihit || null, damage: m.damage || null,
			boosts: m.boosts || null, selfBoost: (m.self && m.self.boosts) || null, status: m.status || null,
			target: m.target,
		};
	}
	const items = {};
	for (const it of dex.items.all()) {
		if (!it.exists || it.num <= 0) continue;
		items[it.id] = {
			id: it.id, name: it.name, num: it.num, gen: it.gen, isNonstandard: it.isNonstandard || null,
			megaStone: it.megaStone || null, zMove: it.zMove || null, isPokeball: !!it.isPokeball,
			isBerry: !!it.isBerry, onPlate: it.onPlate || null, onMemory: it.onMemory || null,
			itemUser: it.itemUser || null,
		};
	}
	const abilities = {};
	for (const a of dex.abilities.all()) {
		if (!a.exists || a.num <= 0) continue;
		abilities[a.id] = {id: a.id, name: a.name, num: a.num, gen: a.gen, isNonstandard: a.isNonstandard || null};
	}
	const types = {};
	for (const t of dex.types.all()) {
		if (!t.exists) continue;
		types[t.name] = {name: t.name, damageTaken: t.damageTaken, isNonstandard: t.isNonstandard || null};
	}
	const out = {dex: id, gen, species, moves, items, abilities, types};
	fs.writeFileSync(path.join(outdir, `showdown-${id}.json`), JSON.stringify(out));
	console.log(id, 'gen', gen, 'species', Object.keys(species).length, 'moves', Object.keys(moves).length,
		'items', Object.keys(items).length, 'abilities', Object.keys(abilities).length, 'types', Object.keys(types).length);
}
