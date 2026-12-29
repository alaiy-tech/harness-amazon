# uv run python scripts/preflight.py <pid>...: builds one variant of each spec.json and asks Amazon's preview about it, so a wrong
# field is found before the whole product is built. Lists nothing.
import json, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent)]
import batch, server
from harness import images

made = []
for pid in sys.argv[1:]:
    spec = json.loads((batch.WORK / pid / "spec.json").read_text())
    vid = max(spec["variants"], key=lambda v: len(json.dumps(spec["variants"][v])))  # the longest text: a title over 150 shows here
    spec["template"] = {"notes": "", "photo_notes": ""} | spec["template"]  # the factory fills these in
    try:
        d = server._build(vid, spec["template"], spec["variants"][vid])
    except Exception as e:
        print(pid, "build:", repr(e)[:300])
        continue
    batch.drafts_of = lambda pids: {vid: d}
    print(pid, "main:", images.qa_main(d["photos"][0]), "images:", len(d["photos"]), "text:", len(d["description"]))
    batch.check(pid)
    made += d["photos"]
if made:
    print(images.sheet(made, tile=330, out="runs/batch/preflight.jpg"))
