"""H2: run the shared REMATCH generator (unc-gbjp/work/rematch/rematch_teams.py, imported unchanged) for each
FireRed-family hack with a new rosters entry per hack (build/rosters.json, read from the hack's own data).
Gen 3 dex and FireRed ids (every hack keeps the FireRed ids 1-411 for species, 1-354 for moves and the
vanilla item ids). Output: out/teams/<hack>.json (schema is2l-unc-rematch-teams/1)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
H2 = os.path.dirname(HERE)
RM = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch"
sys.path.insert(0, RM)
import rosters  # noqa: E402
import rematch_teams  # noqa: E402

ROLE = {"gym": "gym", "elite4": "elite4", "champion": "champion"}


def entry(l):
    return rosters.L(l["key"], l["name"], ROLE[l["role"]], [l["theme"]] if l["theme"] else [], None, [])


def main():
    R = json.load(open(os.path.join(H2, "build", "rosters.json")))
    out = os.path.join(H2, "out", "teams")
    os.makedirs(out, exist_ok=True)
    for hk, d in R.items():
        roster = [entry(l) for l in d["leaders"]]
        rosters.GAMES[hk] = (3, "gen3", roster)
        data = rematch_teams.generate_game(hk, 8, rematch_teams.DEFAULT_SEED)
        data["notes"].append("H2 rosters entry '%s': leaders, roles and theme types read from the hack's own trainer "
                             "table, party species types and map scripts (tools/rosters_h2.py); ids are FireRed's, "
                             "which the hack keeps" % hk)
        for ld, l in zip(data["leaders"], d["leaders"]):
            ld["hack"] = {k: l.get(k) for k in ("tids", "tm", "entries", "sites", "map", "how", "theme_note", "badge", "coord")}
            if l["tm"]:
                ld["reward"] = {"item_id": l["tm"], "from_script": True}
        json.dump(data, open(os.path.join(out, hk + ".json"), "w"), indent=1, ensure_ascii=False)
        print(hk, len(data["leaders"]), "gaps", len(data["id_gaps"]))


if __name__ == "__main__":
    main()
