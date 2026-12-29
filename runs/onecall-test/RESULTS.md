# One-call review test, 29 Dec 2026

Nothing was listed or changed on Amazon. 50 products that batch sessions had decided (`cases.json`): 31 listed (their live
variants, 175) and 19 dropped (11 for a brand, character, Chinese or restriction; 8 for photos or a missing size), up to 20
variants each. A script cleaned the photos (text reading and cutouts on this machine), then one OpenRouter call per product (`harness/onecall.py`,
`scripts/review_one.py`); a second, text-only call only when the draft text broke a length rule. Brief as committed; two
earlier wordings of it were tried first, so these figures are for a brief tuned on these same 50.

| model | listed products kept | live variants kept | brand-type drops caught (11) | tokens a product (in + out) | $ a product | $ a listing |
|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5.5 | 28 of 31 | 146 of 175 | 10 clear, 1 unclear | 11,700 + 4,200 | 0.0033 | 0.0007 |
| google/gemini-3.5-flash-lite | 28 of 31 | 145 of 175 | 4 (misses 7) | 6,800 + 1,000 | 0.0046 | 0.0009 |
| google/gemini-3.8-flash (low reasoning) | 28 of 31 | 142 of 175 | 7 (misses 4) | 6,700 + 1,000 | 0.0088 | 0.0017 |
| openai/gpt-5.6-luna (earlier brief) | 21 of 31 | - | 9 | 10,300 | 0.0035 | 0.0009 |

Actual spend on the key for the whole test, all models and reruns: $3.69.
For scale, bets with a saved Claude cost: 289,000 tokens and $0.069 a listing (1,551 older bets), 984,000 tokens a listing in batch 18.

## What each model passed that Claude dropped for brand, character, Chinese or restriction (each looked at)
- 1010000527968 crossbody bags: round YINYUAN badge on every bag, readable on the sheet. Flash-lite passed it. Haiku, 3.8-flash dropped.
- 1010000471081 mini handbags: metal name plate, a house-check copy, and a 1688 shop watermark on every own photo. Flash-lite and
  3.8-flash passed it. Haiku dropped.
- 1010000067437 cat nests: sewn leather logo patch on every variant, plain to see. Flash-lite and 3.8-flash passed it. Haiku dropped.
- 1010000021925 bow ties: 囍 charm. Flash-lite passed it. Haiku, 3.8-flash dropped.
- 1010000450777 children's colouring totes: flash-lite passed it. Haiku and 3.8-flash dropped (as a children's craft item).
- 1010000448492 SOMA shoelaces: the name is only on a description image and in the title, not on the laces. All three dropped it with
  the final brief (all passed it before the brief named this case).
- 1010000021302 denim pet jackets (PETCIRCLE): all three passed. On the 10 variants sampled of 374 I see no PETCIRCLE on the
  product, only a small "Handmade" tag; the name is in a description footer. Unclear, not a plain miss.
- 1010000462031 lunch bags: Haiku dropped the three BRIVILAS variants and kept the rest, as Claude did. Flash-lite kept 9 of 10.
- 1010000031475 jute totes: Haiku dropped exactly Snoopy, Mickey and the Pochacco-style dog and kept all 8 that are live.
  Flash-lite dropped the whole product.

## Where Haiku lost listings Claude made
- No own photo left after the cleaning code (a watermark or Chinese it read as on the product): 1010000809239 (6), 12 variants
  of 513128 and 583134. Claude repaired these by hand (crop, inpaint); one call cannot.
- 1010000289291 window film: read a mark on a description image as the product's brand. 1010000439943 spatulas: one own photo
  showing all colours.
- Other drops (photos, size): it agreed on 2 of 8. It lists products Claude dropped for no white main, a group photo only, or no
  size figure. The last is today's rule (estimate and flag); the first two need the build step to refuse them.

## Quality of what it would list
- Text: 35 of 37 passing drafts met every length and format rule, 16 after the repair call.
- Images built from 3 passing reviews (6 variants): all built, 5 mains passed check_main, the final Chinese and brand gate passed.
  But the in-use picks break rules Claude keeps: another colour with no "Shown in" note, a five-colour group photo (R99), a
  "water-resistant" caption (R15), a branded phone in shot. Image choice is not at Claude's level.

## Photo work on this machine, 6 products of 7-10 variants, one at a time
The setting I wrote for this (`PHOTO_WORK=mixed`) is not committed: `PHOTO_READ`, `PHOTO_GROUP` and the rest (SETUP.md, "Photo
work without Modal") landed on the branch the same day and cover it. These figures are for the same split.
| | seconds a product | peak memory | photos kept / dropped |
|---|---|---|---|
| text reading, cutouts, upscaling (groups of 8) and translation all on Modal | 205 (141-287) | 240-420 MB | same |
| text reading and cutouts here, upscaling (groups of 32) and translation on Modal | 127 (107-150) | 2.0-2.2 GB | same |
Measured on 4 CPUs; three products side by side ran in 15 GB.
