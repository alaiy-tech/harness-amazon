# Amazon error codes (preview, put, read-back)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 90220 | a required attribute is missing (item_dimensions, special_size_type, fabric_type, model_name) | APRON, PET_APPAREL | draft lacked it; the first fix checked dimensions only | listit.py now checks every attribute required_attributes(product_type) lists before anything is sent (28 Dec) | 6 preview, none reached a live listing |
| 100521 | Under review, may need more information; catalogue item held up to 48 hours | PET_APPAREL | unknown. The "newborn" wording guess is wrong: 6 sweaters without it were held too. The first 4 cleared within about 1 hour | stop listing and report on any new hold; recheck at 24h | 10 |

29 Dec 03:10 UTC: 700 live in batch 01 (54 products). Read-back of 692 new listings: all discoverable, 0 errors, 0 price mismatches, no open 100521 hold. One f258 variant (101000002213400011) fails our own listing code (TypeError), not an Amazon code. Paused on the parent's usage pacing.

<!-- factory -->
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 8560 | Your product details aren't complete enough to find a matching ASIN or create a new one. To fix this, verify your product identifiers (UPCs should have 12 digits, EANs 13 digits, and ISBNs 10 digits) are correct and include all required product information. You can then either search for your ASIN a | PET_APPAREL | first on 101000046356300001 (preview, 30 Dec 05:41) | Amazon's message went back to the reviewer for this product and into every later product's hints | 3 |
| 100521 | We are reviewing this listing to determine if any additional information is required. Please allow up to 48 hours for this process to complete. You will be notified here if your action is needed, otherwise the listing will be published. | PRODUCT | first on 101000056765000005 (read-back, 30 Dec 11:28) | held for review: no more of this product or its search term until it clears | 2 |
<!-- /factory -->
