# Amazon errors, batch 10 (Craft supplies), 28 Dec 2026

No Amazon error codes and no 100521 holds so far: 40 listed (CRAFT_MOLD), all read back with price = ASP, MRP = 1.2 x ASP and no issues.

## Our own gate (not Amazon)
- "Chinese text in the images or the listing": 3 letter moulds (D, F, J). Cause: OCR reads the drawn size image's
  corner as one Chinese character (score 0.66-0.96). Fix: listed them without that size image.
  Reviewers now OCR every built image (chinese.read, min_score 0.5) before handing drafts over.
