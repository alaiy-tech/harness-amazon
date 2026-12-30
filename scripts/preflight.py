# uv run python scripts/preflight.py <pid>...: builds one variant of each spec and asks Amazon's preview about it, so a wrong field is found
# before the whole product is built. Lists nothing. Reads spec.try.json when there is one, and renames it to spec.json only when it passes:
# the factory builds a spec.json at once, in the same folders. The images are on runs/batch/preflight.jpg.
import one_at_a_time  # noqa: F401
import json, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent)]
import batch, factory, server
from PIL import Image
from harness import images

made = []
for pid in sys.argv[1:]:
    trial = batch.WORK / pid / "spec.try.json"
    path = trial if trial.exists() else trial.with_name("spec.json")
    spec = json.loads(path.read_text())
    clean = {p for v in json.loads((batch.WORK / pid / "photos.json").read_text()) for p in v["photos"]}
    if wrong := factory.shape(spec, list(spec["variants"]), clean):  # the factory's own check, before it builds
        print(pid, "spec:", wrong)
        continue
    vid = max(spec["variants"], key=lambda v: len(json.dumps(spec["variants"][v])))  # the longest text: a title over 150 shows here
    spec["template"] = {"notes": "", "photo_notes": ""} | spec["template"]  # the factory fills these in
    try:
        d = server._build(vid, spec["template"], spec["variants"][vid])
    except Exception as e:
        print(pid, "build:", repr(e)[:300])
        continue
    batch.drafts_of = lambda pids: {vid: d}
    main = images.qa_main(d["photos"][0])
    print(pid, "main:", main, "images:", len(d["photos"]), "text:", len(d["description"]))
    made.append(images.sheet(d["photos"], tile=330, out=str(batch.WORK / pid / "preflight.jpg")))
    if not batch.check(pid) and not main and path == trial:
        trial.rename(trial.with_name("spec.json"))
        print(pid, "passed: spec.json")
if made:
    rows = [Image.open(m) for m in made]
    page = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)), "white")
    for i, r in enumerate(rows):
        page.paste(r, (0, sum(x.height for x in rows[:i])))
    page.save("runs/batch/preflight.jpg")
