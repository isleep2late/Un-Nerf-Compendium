# Form A trading with yourself (Midori / Ao, Japanese text)

`formA_selftrade.py <midori|ao> <in.gb> <out.gb> <workdir>`: input is the form A delivery-man ROM (Midori
c870c0c6, Ao f7d9ce53); output is the default form A ROM (Midori 43ca8fe8, Ao e18d082a).

- `unc_self_trade_jp.asm`: the routine (bank $24, Japanese text), the same steps as the form B overlay's
  `engine/link/unnerf_self_trade.asm`.
- The builder finds the home routines by matching the pocketrgb-en build (`formA_rematch.EN`) with open operands,
  RAM from the L4 symbol file, the trade animation predef from the predef table (checked), and the receptionist's
  failed-link `ld hl, text / call PrintText / jr` in bank $01. It copies that text into bank $24 and writes a
  12-byte text-script over its start. It asserts bank $24 is empty and that nothing else changes.
- Needs rgbds in `~/.local/bin` and the pokeyellow-jp macros and charmap used by `formA_pcevents.py`.
