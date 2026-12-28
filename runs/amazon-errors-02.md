# Amazon errors, batch 02 (Bag charms and plush keychains), 28 Dec 2026

No Amazon error codes and no 100521 holds so far: 10 listed (KEYCHAIN), all read back with price = ASP, MRP = 1.2 x ASP,
stock 1, handling 21 days and no issues. Two families made (COLOR).

## Our own gate (not Amazon)
- "worn jewellery" refused bag charms that 1688 titles call a "pendant". Fix: harness/rules.py lets "pendant" through
  when the title also says bag, keychain, key ring, backpack or carabiner.

## Not Amazon
- Nayaglobal RATE_LIMITED on 5 of 6 in one list_bets call while a photo fetch ran beside it: retried a minute later, all live.
