# Amazon error codes, batch 05 (Adult hobby kits), 28 Dec 2026

| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 8560 | details incomplete (asks for a barcode) | ART_AND_CRAFT_SUPPLY | the harness picked BLUETAILS from "Puppy" in the supplier title while the title said BlueSailor (preview only, nothing went live) | every draft now sets `brand` itself | 1 preview |

## Our own gate (not Amazon)
- "Chinese text in the images": the OCR read the drawn size image's height arrow as one Chinese character (as in batch 10). Fix: size image drawn without the height arrow.

## Price rule
ASP over 2x the term's median drops the variant. It drops nearly all diamond painting and crochet, and the embroidered clasp bags (Rs 991 against 896).

<!-- factory -->
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 8560 | Your product details aren't complete enough to find a matching ASIN or create a new one. To fix this, verify your product identifiers (UPCs should have 12 digits, EANs 13 digits, and ISBNs 10 digits) are correct and include all required product information. You can then either search for your ASIN a | ART_SUPPLIES | first on 101000051333600002 (preview, 30 Dec 00:00) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 100521 | We are reviewing this listing to determine if any additional information is required. Please allow up to 48 hours for this process to complete. You will be notified here if your action is needed, otherwise the listing will be published. | PRODUCT | first on 101000077546200032 (read-back, 30 Dec 00:59) | held for review: no more of this product or its search term until it clears | 53 |
| 100236 | The PT02 image has been identified as having blurred or pixelated areas. To fix, please upload a new PT02 aligning to the image requirements. | SEWING_TOOL_SET | first on 101000077546200015 (read-back, 30 Dec 01:59) | Amazon's message went back to the reviewer for this product and into every later product's hints | 10 |
| 18320 | The main image is missing or incorrect. Please submit a compliant image to lift the suppression. Also refer to Product image requirements. | SEWING_TOOL_SET | first on 101000077546200015 (read-back, 30 Dec 01:59) | Amazon's message went back to the reviewer for this product and into every later product's hints | 5 |
<!-- /factory -->
