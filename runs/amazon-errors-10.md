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

<!-- factory -->
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 13013 | Your offer to the SKU cannot be added because the product is not in the catalogue. Check your submission data to see if there are any other errors impacting the SKU creation, correct those errors and resubmit. If you had deleted your SKU previously, try resubmitting with the original UPC/GTIN instea | ? | first on 101000030486600013 (read-back, 29 Dec 22:28) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 100730 | Your contribution was rejected because an identical listing with the same product details (such as brand, item name, color, manufacturer, and size) is being processed in the Amazon Catalog. To resolve this error, check if you accidentally resubmitted a previous listing, in which case do not submit t | ? | first on 101000030486600013 (read-back, 29 Dec 22:28) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 100521 | We are reviewing this listing to determine if any additional information is required. Please allow up to 48 hours for this process to complete. You will be notified here if your action is needed, otherwise the listing will be published. | PRODUCT | first on 101000043616300004 (read-back, 30 Dec 02:30) | held for review: no more of this product or its search term until it clears | 11 |
| 90220 | 'Ink Base' is required but missing. | ART_CRAFT_KIT | first on 101000054840200003 (preview, 30 Dec 06:29) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 90244 | We can't accept the Not Applicable that you entered for Ink Base. To fix this, select an approved value from the list for your product category and resubmit. | ART_CRAFT_KIT | first on 101000054840200003 (preview, 30 Dec 06:33) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
<!-- /factory -->
