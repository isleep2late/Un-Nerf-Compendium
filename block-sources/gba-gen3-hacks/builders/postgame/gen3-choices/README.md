# Gen 3 optional choices: static check of the flags used

Static source check (2026-12-02, `postgame/gen3-choices/static_free_check.py`, output `static_free_check.json`, exit 0 = no clash). Source search only, nothing played.

- Ruby / Sapphire flags 0x30-0x34 (starters, bikes, Scanner): not named in pokeruby `include/constants/flags.h`, not used by number anywhere in pokeruby. No clash.
- The same script also checks the Yellow spare bits against pokeyellow and Black 2 / White 2 work 0x415C against pokebw2. Results are in `../../oak/en-rby/README-static-free-check.md` and `../gen5/README.md`.
- Run: `python3 -I static_free_check.py`. It reads `/home/gyarados/AI/pret` only.
