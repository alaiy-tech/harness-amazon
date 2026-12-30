import numpy as np
from PIL import Image, ImageDraw

from harness import photos


def photo(product):
    im = Image.new("RGB", (400, 400), "white")
    ImageDraw.Draw(im).rectangle(product, fill="navy")
    return im


def mask(im):
    return np.asarray(im)[..., 0] < 100


def test_a_label_below_the_product_is_cut_off():
    part = photos.beside(photo((60, 40, 340, 260)), [(20, 320, 200, 360)], mask)
    assert part.size[1] < 320 and mask(part).sum() == mask(photo((60, 40, 340, 260))).sum()


def test_a_cut_through_the_product_is_refused():
    assert photos.beside(photo((60, 40, 340, 390)), [(80, 300, 200, 340)], mask) is None
