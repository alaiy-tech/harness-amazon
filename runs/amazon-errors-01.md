# Amazon error codes (preview, put, read-back)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 90220 | a required attribute is missing (item_dimensions, special_size_type, fabric_type, model_name) | APRON, PET_APPAREL | draft lacked it; the first fix checked dimensions only | listit.py now checks every attribute required_attributes(product_type) lists before anything is sent (28 Dec) | 6 preview, none reached a live listing |
| 100521 | Under review, may need more information; catalogue item held up to 48 hours | PET_APPAREL | unknown. The "newborn" wording guess is wrong: 6 sweaters without it were held too. The first 4 cleared within about 1 hour | stop listing and report on any new hold; recheck at 24h | 10 |
