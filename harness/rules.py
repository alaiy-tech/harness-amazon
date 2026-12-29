import json
import re

from .config import ROOT

_PATTERNS = {k: re.compile(v, re.I) for k, v in json.loads((ROOT / "rules/excluded.json").read_text()).items()}
_PETS = _PATTERNS.pop("pets")
# a charm hung on a bag or keys is not worn jewellery (R103), though 1688 titles call it a pendant
_CHARM = re.compile(r"key ?chain|key ?ring|\bbags?\b|backpack|carabiner", re.I)


def text_reject(title):
    for name, pattern in _PATTERNS.items():
        text = re.sub(r"\bpendants?\b", "", title, flags=re.I) if name == "jewellery" and _CHARM.search(title) else title
        if pattern.search(text) and not (name == "toys" and _PETS.search(title)):
            return name
    return None


def rules_text():
    return (ROOT / "rules/rules.md").read_text()
