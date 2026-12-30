import json

import numpy as np
import pytest
from PIL import Image, ImageDraw

from harness import images


def picture(path, box, size=(800, 600)):
    a = np.full((size[1], size[0], 3), 255, np.uint8)
    x0, y0, x1, y1 = box
    a[y0:y1, x0:x1] = (30, 60, 200)
    Image.fromarray(a).save(path)
    return str(path)


def test_inpaint_removes_box(tmp_path):
    src = picture(tmp_path / "a.png", (100, 100, 700, 500))
    a = np.array(Image.open(src)); a[280:320, 380:420] = 0; Image.fromarray(a).save(src)
    out = str(tmp_path / "b.jpg")
    images.prep(src, out, mode="pad", inpaint=[[0.45, 0.45, 0.55, 0.55]])
    b = np.asarray(Image.open(out).convert("RGB")).astype(int)
    assert (b == 0).all(axis=2).sum() == 0


def test_pad_makes_white_square(tmp_path):
    src = picture(tmp_path / "a.png", (50, 50, 300, 200))
    info = images.prep(src, str(tmp_path / "b.jpg"), mode="pad")
    assert Image.open(tmp_path / "b.jpg").size == (1600, 1600)
    assert info["border_pure_white"]


def test_qa_main_flags_cut_off(tmp_path):
    assert "cut_off" in images.qa_main(picture(tmp_path / "a.png", (0, 100, 500, 500), (600, 600)))
    good = picture(tmp_path / "g.png", (120, 120, 1480, 1480), (1600, 1600))
    assert images.qa_main(good) == []


def test_qa_main_flags_not_white(tmp_path):
    p = tmp_path / "g.jpg"
    Image.new("RGB", (1600, 1600), (230, 230, 230)).save(p)
    assert "not_white" in images.qa_main(str(p))


def test_is_white(tmp_path):
    assert images.is_white(picture(tmp_path / "a.png", (100, 100, 700, 500)))
    p = tmp_path / "g.png"
    Image.new("RGB", (400, 400), (200, 180, 150)).save(p)
    assert not images.is_white(str(p))


def test_sheet_and_grid(tmp_path):
    paths = [picture(tmp_path / f"{i}.png", (10, 10, 100, 100)) for i in range(3)]
    assert Image.open(images.sheet(paths)).size[0] > 0
    assert Image.open(images.grid(paths[0])).size == (800, 600)


def test_ai_edit_stops_at_cap(tmp_path, monkeypatch):
    log = tmp_path / "ai.jsonl"
    log.write_text(json.dumps({"usage": {"cost": 9.95}}) + "\n")
    monkeypatch.setattr(images, "AI_LOG", log)
    monkeypatch.setattr(images.httpx, "post", lambda *a, **k: pytest.fail("no HTTP call expected"))
    with pytest.raises(RuntimeError, match="cap"):
        images.ai_edit("make it red", [], str(tmp_path / "o.png"))


def test_qa_main_passes_straight_edged_product(tmp_path):
    p = tmp_path / "glove.png"
    im = Image.new("RGB", (1600, 1600), "white")
    d = ImageDraw.Draw(im)
    d.rectangle((300, 200, 1300, 1300), fill=(150, 150, 200))
    d.polygon([(700, 1300), (900, 1300), (800, 1400)], fill=(150, 150, 200))
    im.save(p)
    assert images.qa_main(str(p)) == []


def test_cutout_mends_patches_but_keeps_real_gaps(monkeypatch):
    src = np.full((200, 200, 3), 235, np.uint8)
    src[20:180, 20:180] = (150, 180, 190)
    src[120:150, 120:150] = 235  # a real gap: the backdrop shows through
    rgba = np.dstack([src, np.zeros((200, 200), np.uint8)])
    rgba[20:180, 20:180, 3] = 255
    rgba[120:150, 120:150, 3] = 0
    rgba[40:55, 40:60, 3] = 0  # a patch the remover ate
    monkeypatch.setattr(images, "_remove", lambda im: rgba.copy())
    out = np.array(images._cutout(Image.fromarray(src)))
    assert abs(out[27, 30].astype(int) - (150, 180, 190)).max() < 3
    assert (out[115, 115] == 255).all()


def test_key_keeps_a_thin_stick_on_a_plain_backdrop(tmp_path):
    a = np.full((400, 400, 3), (250, 190, 205), np.uint8)
    a[40:360, 198:203] = (120, 80, 40)
    a[250:330, 150:250] = (30, 60, 160)
    Image.fromarray(a).save(tmp_path / "a.png")
    images.prep(tmp_path / "a.png", str(tmp_path / "b.jpg"), mode="key")
    b = np.asarray(Image.open(tmp_path / "b.jpg")).astype(int)
    assert b[150:1450, 794:806].sum(2).max() < 500 and b[5, 5].min() == 255 and b[300, 300].min() > 250


def test_a_thin_rod_is_not_a_ragged_edge_but_fraying_is(tmp_path):
    a = np.full((400, 400, 3), 255, np.uint8)  # the size the check works at
    a[275:350, 150:250] = 60
    a[60:275, 200] = 20
    Image.fromarray(a).save(tmp_path / "rod.png")
    assert images.qa_main(tmp_path / "rod.png") == []
    a[260:275, 150:250:5] = 60
    Image.fromarray(a).save(tmp_path / "frayed.png")
    assert images.qa_main(tmp_path / "frayed.png") == ["ragged_edge"]


def test_the_same_photo_is_cut_out_once(tmp_path, monkeypatch):
    done = []
    monkeypatch.setattr(images, "_cut_rgba", lambda im: done.append(1) or np.array(im.convert("RGBA")))
    for name, colour in (("a", "red"), ("b", "blue")):
        Image.new("RGB", (80, 80), colour).save(tmp_path / f"{name}.png")
    for n, name in enumerate("aabba"):
        images.prep(tmp_path / f"{name}.png", tmp_path / f"{n}.jpg")
    assert len(done) == 2 and (tmp_path / "0.jpg").read_bytes() == (tmp_path / "4.jpg").read_bytes() != (tmp_path / "2.jpg").read_bytes()


def test_size_image_with_only_a_height(tmp_path):
    from harness import drawn
    out = str(tmp_path / "size.jpg")
    drawn.size_image(picture(tmp_path / "a.png", (100, 50, 200, 550), (300, 600)), out, [72], height_cm=72)
    assert Image.open(out).size == (1600, 1600)


def test_a_pale_product_on_pure_white_keeps_its_surface():
    a = np.full((200, 200, 3), 255, np.uint8)
    a[50:150, 50:150] = 247
    out = np.array(images._trim_white(a))
    assert out.shape[:2] == (100, 100) and (out == 247).all()


def test_description_photos_never_fetch_from_1688(monkeypatch, tmp_path):
    monkeypatch.setattr(images, "WORK", tmp_path)
    monkeypatch.setattr(images, "fetch", lambda v: v["images"])
    html = '<img src="https://ma.m.1688.com/touch/code/sCode?id=1"/><img src="https://cbu01.alicdn.com/a.jpg"/>'
    assert images.description_photos({"id": "1", "description": html}) == ["https://cbu01.alicdn.com/a.jpg"]


def test_holes_eaten_into_a_product_are_filled_but_a_real_opening_stays():
    photo = np.full((200, 200, 3), 255, np.uint8)
    photo[40:160, 40:160] = 30
    photo[110:140, 110:140] = 255  # a handle: the white background shows through
    alpha = np.zeros((200, 200), np.uint8)
    alpha[40:160, 40:160] = 255
    alpha[110:140, 110:140] = 0
    alpha[60:80, 60:80] = 0  # eaten
    rgba = np.dstack([np.where(alpha[..., None] > 0, photo, 0), alpha])  # the cutter blanks what it cuts
    out = images._fill_holes(photo, rgba)
    assert (out[60:80, 60:80] == (30, 30, 30, 255)).all() and (out[110:140, 110:140, 3] == 0).all() and (out[:40, :, 3] == 0).all()


def test_a_product_running_out_of_the_photo_is_seen():
    strip = np.eye(200, dtype=bool)
    for i in range(1, 30):
        strip |= np.eye(200, k=i, dtype=bool)
    whole = np.zeros((200, 200), bool)
    whole[40:160, 40:160] = True
    panel = np.zeros((200, 200), bool)
    panel[10:190] = True
    assert images.cut_by_photo(strip) and not images.cut_by_photo(whole) and not images.cut_by_photo(panel)


def test_a_cutout_that_loses_part_of_a_product_on_black_is_seen():
    photo = np.zeros((200, 200, 3), np.uint8)
    photo[40:160, 40:120] = photo[120:150, 150:180] = (60, 250, 150)
    whole = np.where(photo.max(2) > 0, 255, 0)
    without_moon = whole.copy()
    without_moon[:, 140:] = 0
    assert images.lost(photo, whole) == 0 and images.lost(photo, without_moon) > 0.03
    assert images.lost(255 - photo, without_moon) == 0 and images.lost(255 - photo, whole * 0) == 1
    photo[[0, -1]] = photo[:, [0, -1]] = 255  # a white frame line
    assert images.lost(photo, without_moon) > 0.03


def test_a_scrap_cut_from_a_patterned_photo_is_a_broken_cutout():
    photo = np.random.default_rng(0).integers(0, 255, (200, 200, 3), np.uint8)
    kept = np.zeros((200, 200), np.uint8)
    kept[100:140, 100:150] = 255  # the end of the roll: 5%
    assert images.lost(photo, kept) > 0.5
    kept[40:160, 40:160] = 255
    assert images.lost(photo, kept) == 0


def test_one_photo_for_many_sizes_is_prepared_once(tmp_path, monkeypatch):
    calls, real = [], images.prep
    monkeypatch.setattr(images, "prep", lambda *a, **k: calls.append(a) or real(*a, **k))
    src = tmp_path / "s.jpg"
    photo = np.full((200, 200, 3), 255, np.uint8)
    photo[60:140, 60:140] = (200, 30, 30)
    Image.fromarray(photo).save(src)
    outs = [str(tmp_path / v / "main.jpg") for v in "abc"]
    for out in outs:
        assert images.prep_once(str(src), out, mode="pad")["out"] == out
    assert len(calls) == 1 and len({open(o, "rb").read() for o in outs}) == 1
    Image.new("RGB", (10, 10)).save(outs[0])  # turned into a pack picture: it is not copied on
    images.prep_once(str(src), outs[1], mode="pad")
    images.prep_once(str(src), outs[2], mode="pad", fill=0.5)
    assert len(calls) == 3


def test_crop_keeps_a_pale_panel_as_photographed(tmp_path):
    photo = np.zeros((400, 400, 3), np.uint8)
    photo[100:300, 100:300] = 243
    src = tmp_path / "s.png"
    Image.fromarray(photo).save(src)
    out = str(tmp_path / "m.jpg")
    assert not images.prep(str(src), out, mode="crop", crop=[0.25, 0.25, 0.75, 0.75])["cut_by_photo"]
    assert images._rgb(out).getpixel((800, 800)) == (243, 243, 243)


def test_a_crop_that_shaves_the_product_is_widened_to_all_of_it():
    a = np.full((800, 800, 3), 255, np.uint8)
    a[300:500, 40:760] = 90
    a[700:780, 0:800] = 200  # a banner below is another thing
    assert images._whole(a, (48, 280, 740, 520)) == (30, 280, 770, 520)
    assert images._whole(a, (300, 280, 500, 520)) == (300, 280, 500, 520)  # a close-up stays one
    a[:] = 180  # no white around it: nothing to measure
    assert images._whole(a, (20, 20, 780, 780)) in ((20, 20, 780, 780), (0, 0, 800, 800))
