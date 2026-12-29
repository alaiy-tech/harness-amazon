# Amazon errors, batch 10 (Craft supplies), 28 Dec 2026

No Amazon error codes and no 100521 holds so far: 40 listed (CRAFT_MOLD), all read back with price = ASP, MRP = 1.2 x ASP and no issues.

## Our own gate (not Amazon)
- "Chinese text in the images or the listing": 3 letter moulds (D, F, J). Cause: OCR reads the drawn size image's
  corner as one Chinese character (score 0.66-0.96). Fix: listed them without that size image.
  Reviewers now OCR every built image (chinese.read, min_score 0.5) before handing drafts over.

## Price rule (from the user, 28 Dec about 19:00 UTC)
Skip anything priced above 2x the term's median market price. All 40 live listings above were listed before it and are over
the line (Rs 738-2,722 against medians Rs 197-286); they stay as they are.

## Sets and singles within 2x median (28 Dec, after 19:30 UTC)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 100521 | Under review, up to 48 hours | DECORATIVE_RIBBON_TRIM (shows PRODUCT while held) | unknown; chiffon ribbon colours 101000047305700001 and ...006, seen about 20:30 UTC | no more ribbon sent; 9 sibling colours left as they are | 2 SKUs, 1 product |

Listed since 40: 4 embroidered patches (101000015497300001, 2, 4, 5) and 11 chiffon ribbon rolls (101000047305700001-11): 55 live.
1 product held of 9 listed: under the stop limit (3 products and over 5%).
