# Amazon errors, batch 02 (Bag charms and plush keychains), 28 Dec 2026

No Amazon error codes and no 100521 holds so far: 10 listed (KEYCHAIN), all read back with price = ASP, MRP = 1.2 x ASP,
stock 1, handling 21 days and no issues. Two families made (COLOR).

## Our own gate (not Amazon)
- "worn jewellery" refused bag charms that 1688 titles call a "pendant". Fix: harness/rules.py lets "pendant" through
  when the title also says bag, keychain, key ring, backpack or carabiner.

## Not Amazon
- Nayaglobal RATE_LIMITED on 5 of 6 in one list_bets call while a photo fetch ran beside it: retried a minute later, all live.

<!-- factory -->
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 5561 | Your Search Terms contains Trademarked terms [SAKURA]. Remove any trademark terms and resubmit your listing. | KEYCHAIN | first on 101000058927400003 (preview, 29 Dec 23:42) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 100521 | We are reviewing this listing to determine if any additional information is required. Please allow up to 48 hours for this process to complete. You will be notified here if your action is needed, otherwise the listing will be published. | PRODUCT | first on 101000038742100015 (read-back, 30 Dec 00:10) | held for review: no more of this product or its search term until it clears | 49 |
| 18027 | We believe the main image has text, logo, graphic or watermark which is not permitted for this product type. Please submit a compliant image to lift the suppression. Also refer to Product image requirements. | BODY_STRAP | first on 101000043784500004 (read-back, 31 Dec 11:06) | Amazon's message went back to the reviewer for this product and into every later product's hints | 9 |
<!-- /factory -->
