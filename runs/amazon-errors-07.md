# Amazon error codes, batch 07 (Travel organisers)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 100521 | Under review, up to 48 hours | listed as toiletry bag, shows PRODUCT | unknown; new ASINs. 101000039908700002 and ...004 (mesh bath tote, product 1010000399087), seen about 20:50 UTC 28 Dec 2026 | send no more of this product or mesh bath totes; carry on (1 product held) | 2 |

Listed: 118 live by 29 Dec (paused then by the parent session for the weekly Claude limit) (mesh bath tote 100521 holds since cleared, 0 products held at last read-back). Do not send more mesh bath totes.
Harness refusal, not Amazon: ...700004 first refused "Chinese text" (OCR misread on the drawn size image); sent without that image.
Harness, not Amazon: one send of product 1010000395252 failed with TypeError (NoneType) on all 5; resending worked.
Not Amazon: 1010000315105 (6 drafts) refused by the harness as gone from Nayaglobal.

<!-- factory -->
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 990103 | The Product Description has the following prohibited phrase(s) use before, which are not compliant with Amazon policy and should be removed from the Product Description. | COSMETIC_CASE | first on 101000032138500005 (preview, 29 Dec 07:48) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 100521 | We are reviewing this listing to determine if any additional information is required. Please allow up to 48 hours for this process to complete. You will be notified here if your action is needed, otherwise the listing will be published. | PRODUCT | first on 101000031793300005 (read-back, 29 Dec 08:16) | held for review: no more of this product or its search term until it clears | 10 |
<!-- /factory -->
