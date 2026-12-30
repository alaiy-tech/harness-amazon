from PIL import Image, ImageDraw

from scripts import panel_crops


def test_the_size_arrows_stay_out_of_the_crop(tmp_path):
    im = Image.new("RGB", (1000, 1000), "white")
    d = ImageDraw.Draw(im)
    for n in range(5):  # tiles with white gaps
        d.rectangle((200 + n * 120, 200, 310 + n * 120, 700), fill="brown")
    d.line((200, 760, 790, 760), fill="black", width=6)
    d.line((850, 200, 850, 700), fill="black", width=6)
    im.save(tmp_path / "a.png")
    assert [round(x, 1) for x in panel_crops.edges(tmp_path / "a.png", 0)] == [.2, .2, .8, .7]
