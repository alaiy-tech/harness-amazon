# Amazon errors, batch 10 (Craft supplies), 28 Dec 2026

No Amazon error codes and no 100521 holds so far: 40 listed (CRAFT_MOLD), all read back with price = ASP, MRP = 1.2 x ASP and no issues.

## Our own gate (not Amazon)
- "Chinese text in the images or the listing": 3 letter moulds (D, F, J). Cause: OCR reads the drawn size image's
  corner as one Chinese character (score 0.66-0.96). Fix: listed them without that size image.
  Reviewers now OCR every built image (chinese.read, min_score 0.5) before handing drafts over.

## Price rule (from the user, 28 Dec about 19:00 UTC)
Skip anything priced above 2x the term's median market price. All 40 live listings above were listed before it and are over
the line (Rs 738-2,722 against medians Rs 197-286); they stay as they are.
