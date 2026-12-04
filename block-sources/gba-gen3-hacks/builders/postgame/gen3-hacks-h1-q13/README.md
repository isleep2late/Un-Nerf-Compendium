UNTESTED DRAFT (2026-12-03, lane Q2): built and applied only (build gate). Nothing here was booted, played or emulated beyond unicorn runs of single code sites.

# Unbound's own EV-editor menu follows EVTOTAL (Unbound 2.1.1.1 and Unbound + Z-A Megas 1.2)

Lane H1's EVTOTAL lifted every 510 rule of Unbound's battle and item code to 1536, but Unbound's own EV-editor menu kept 510,
so the menu refused EVs that battles had already given past 510. `tools/ev_editor.py` writes a new EVTOTAL add-on per hack =
H1's EVTOTAL sites + four sites of the menu (found in the plain hack; same bytes in both builds):

| ROM offset | retail | patched | what |
|---|---|---|---|
| 0x1ED32EC | fe23ff33 | c023db00 | raise by L/R: refused when total > 509 -> total > 1536 |
| 0x1ED36FE | fe22ff32 | c022d200 | set to max: allowed when total <= 509 -> total <= 1536 |
| 0x1ED3724 | ff235b00181a033bff3b | c023db00181afc23c046 | set to max: min(510 - total, 252) -> min(1536 - total, 252) |
| 0x1ED37DC | fe23ff33 | c023db00 | raise by one: wraps to 0 when total > 509 -> total > 1536 |

1536 is H1's EVTOTAL cap and encoding (movs #192; lsls #3). The menu's 252-per-stat rule is the hack's own and stays.

Outputs: `out/hacks/{unbound,unbound-za}/addons/<plain stem>.EVTOTAL.{ips,bps}` (supersede H1's EVTOTAL add-on for these two hacks;
LEVEL255 stays H1's), `addons.json`, `caps-signatures.json`, `gate.json`; `out/caps-signatures.json` (the 8 editor rows).
Gate (`python3 tools/ev_editor.py > gate.out`): GATE PASS, 74 checks per hack: pre-images in the plain hack and the Un-Nerf
build; = H1 EVTOTAL + the 4 sites; with H1 LEVEL255 in both orders on plain and Un-Nerf; disjoint from and stacked in both orders
with every K3 add-on of the hack; unicorn runs of each site at totals 0-1537; negative control (plain hack refuses at 600).
