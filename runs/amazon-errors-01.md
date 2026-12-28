# Amazon error codes (preview, put, read-back)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 90220 | 'Item Height Unit' is required but missing (also special_size_type) | APRON, PET_APPAREL | draft lacked item_dimensions with all three values, and special_size_type | pre-send check in listit.py; reviewer drops the product if no real dimension | 3 preview |
| 100521 | Under review, may need more information; catalogue item held up to 48 hours | PET_APPAREL | unknown. The "newborn" wording guess is wrong: 6 sweaters without it were held too. The first 4 cleared within about 1 hour | stop listing and report on any new hold; recheck at 24h | 10 |
