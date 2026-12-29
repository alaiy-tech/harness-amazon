import json
import os
from datetime import datetime
from pathlib import Path

import httpx

from harness.config import ROOT
from harness.remote import OverLimit, choice

LOCAL_MODEL = Path("data/models/quickmt-zh-en")
LOG = ROOT / "logs" / "translate.jsonl"
PROMPT = ("These are short Chinese captions read off a supplier's product photo. Translate each into short, natural English "
          "for the same spot on the photo. Keep numbers and units. Reply with only a JSON object: the same keys, the English as values.\n")


def remote(texts):
    from harness import remote
    return remote.grouped("harness-translate", "Translator", "translate", texts, size=200)


def local(texts):
    import ctranslate2
    import sentencepiece as spm
    from huggingface_hub import snapshot_download
    m = Path(snapshot_download("quickmt/quickmt-zh-en", local_dir=LOCAL_MODEL))
    src, tgt = spm.SentencePieceProcessor(str(m / "src.spm.model")), spm.SentencePieceProcessor(str(m / "tgt.spm.model"))
    out = ctranslate2.Translator(str(m), device="cpu", compute_type="int8").translate_batch(
        [src.encode(x, out_type=str) for x in texts], max_batch_size=32, beam_size=4)
    return [tgt.decode(o.hypotheses[0]) for o in out]


def openrouter(texts):
    # one cheap call for all of a product's captions; a caption that comes back missing is erased with nothing written
    model = os.environ.get("PHOTO_TRANSLATE_MODEL", "deepseek/deepseek-v4.1-flash")
    reply = httpx.post("https://openrouter.ai/api/v1/chat/completions", timeout=120,
                       headers={"Authorization": "Bearer " + os.environ.get("OPENROUTER_API_KEY", "proxy-injected")},
                       json={"model": model, "temperature": 0, "reasoning": {"enabled": False}, "usage": {"include": True},
                             "response_format": {"type": "json_object"},
                             "messages": [{"role": "user", "content": PROMPT + json.dumps(dict(enumerate(texts)), ensure_ascii=False)}]})
    reply.raise_for_status()
    reply = reply.json()
    said = reply["choices"][0]["message"]["content"]
    out = json.loads(said[said.index("{"):said.rindex("}") + 1])
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps({"date": datetime.now().isoformat(timespec="seconds"), "model": model, "texts": len(texts),
                            "usd": (reply.get("usage") or {}).get("cost")}) + "\n")
    return [out.get(str(i)) if isinstance(out.get(str(i)), str) else "" for i in range(len(texts))]


def erase(texts):
    return [""] * len(texts)


WAYS = {"modal": "remote", "openrouter": "openrouter", "local": "local", "erase": "erase"}  # PHOTO_TRANSLATE -> function here
_done = {}


def english(texts):
    new = [t for t in dict.fromkeys(texts) if t not in _done]
    if new:
        way = choice("PHOTO_TRANSLATE", "openrouter", "local")  # rare now (image ladder): no GPU kept for it
        try:
            out = globals()[WAYS[way]](new)
        except OverLimit:
            raise
        except Exception as e:
            print(f"translator ({way}) failed, using local quickmt:", e)
            try:
                out = local(new)
            except Exception as e:  # no model and no way to fetch it: the Chinese is erased with nothing written back
                print("local translator failed:", e)
                return {t: _done.get(t, "") for t in texts}
        _done.update(zip(new, out))
    return {t: _done[t] for t in texts}
