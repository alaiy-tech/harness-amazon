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
| 100521 | We are reviewing this listing to determine if any additional information is required. Please allow up to 48 hours for this process to complete. You will be notified here if your action is needed, otherwise the listing will be published. | PRODUCT | first on 101000082024800001 (read-back, 29 Dec 23:31) | held for review: no more of this product or its search term until it clears | 57 |
| 18644 | Your main product image must have a pure white background. Submit a compliant image to make your listing visible again. | SCARF | first on 101000047158300020 (read-back, 31 Dec 01:35) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 19056 | We believe the main image has your product in packaging or brand/swing tags which is not permitted for this product type. Please submit a compliant image to lift the suppression. Also refer to Product image requirements. | SCARF | first on 101000047158300020 (read-back, 31 Dec 01:35) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 18185 | We believe the main image has a mannequin which is not permitted for this product type. Please submit a compliant image to lift the suppression. Also refer to Product image requirements. | APPAREL_HEAD_NECK_COVERING | first on 101000082108700006 (read-back, 31 Dec 05:57) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 18185 | We believe the main image has a mannequin which is not permitted for this product type. Please submit a compliant image to lift the suppression. Also refer to Product image requirements. | HAT | first on 101000024347100002 (read-back, 01 Jan 12:24) | Amazon's message went back to the reviewer for this product and into every later product's hints | 4 |
<!-- /factory -->
