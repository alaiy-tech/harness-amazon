# Amazon error codes, batch 13 (Summer sun-protection wear)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 90220 | special_size_type missing (harness pre-send check, nothing sent) | ARM_SLEEVE | conditional attribute the plain required_attributes list does not show | send script and review brief add special_size_type "Standard" to apparel types | 2 pre-send |

28 Dec 2026: first 3 live (arm sleeves 101000058313200002 and 016, lace sleeve 101000008988300006), no errors.
28 Dec 2026 ~21:00 UTC: 29 live, 0 held, no Amazon errors. Our gate: Chinese-text OCR false positives on floral prints and a hand (looked at); rescaling the image cleared most.

<!-- factory -->
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 90220 | 'Closure Type' is required but missing. | ARM_SLEEVE | first on 101000008502600001 (preview, 29 Dec 22:40) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 100521 | We are reviewing this listing to determine if any additional information is required. Please allow up to 48 hours for this process to complete. You will be notified here if your action is needed, otherwise the listing will be published. | PRODUCT | first on 101000082024800001 (read-back, 29 Dec 23:31) | held for review: no more of this product or its search term until it clears | 42 |
<!-- /factory -->
