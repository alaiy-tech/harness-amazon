# Amazon error codes, batch 05 (Adult hobby kits), 28 Dec 2026

| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 8560 | details incomplete (asks for a barcode) | ART_AND_CRAFT_SUPPLY | the harness picked BLUETAILS from "Puppy" in the supplier title while the title said BlueSailor (preview only, nothing went live) | every draft now sets `brand` itself | 1 preview |

## Our own gate (not Amazon)
- "Chinese text in the images": the OCR read the drawn size image's height arrow as one Chinese character (as in batch 10). Fix: size image drawn without the height arrow.

## Price rule
ASP over 2x the term's median drops the variant. It drops nearly all diamond painting and crochet, and the embroidered clasp bags (Rs 991 against 896).
