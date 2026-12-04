r"""Draws the two made-up "box photos" the barcode-photo tests and the P2 walk use (no real product, no real photo):

* barcode-box.jpg: a box front with a printed EAN-13 of the made-up code 0200000001230 (UPC-A 200000001230, in the
  2xx restricted-circulation range, valid check digit). app/fake_upc.py knows it as "Test Pattern (Blu-ray)".
* plain-box.jpg: the same box with no barcode.

Run from the repo root:  .venv\Scripts\python frontend\src\lib\fixtures\make_barcode_photos.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

CODE = '0200000001230'
L = ['0001101', '0011001', '0010011', '0111101', '0100011', '0110001', '0101111', '0111011', '0110111', '0001011']
G = [c[::-1] for c in ['1110010', '1100110', '1101100', '1000010', '1011100', '1001110', '1010000', '1000100',
                       '1001000', '1110100']]
R = ['1110010', '1100110', '1101100', '1000010', '1011100', '1001110', '1010000', '1000100', '1001000', '1110100']
PARITY = ['LLLLLL', 'LLGLGG', 'LLGGLG', 'LLGGGL', 'LGLLGG', 'LGGLLG', 'LGGGLL', 'LGLGLG', 'LGLGGL', 'LGGLGL']


def ean13_bits(code: str) -> str:
    d = [int(c) for c in code]
    left = ''.join((L if p == 'L' else G)[x] for p, x in zip(PARITY[d[0]], d[1:7]))
    right = ''.join(R[x] for x in d[7:])
    return '101' + left + '01010' + right + '101'


def box(with_code: bool) -> Image.Image:
    img = Image.new('RGB', (1200, 1500), (88, 108, 92))
    draw = ImageDraw.Draw(img)
    for y in range(1500):  # a soft table-top gradient behind the box
        draw.line([(0, y), (1200, y)], fill=(88 + y // 30, 108 + y // 30, 92 + y // 40))
    draw.rounded_rectangle([170, 120, 1030, 1380], 18, fill=(30, 96, 58))
    draw.rectangle([170, 120, 1030, 330], fill=(200, 150, 50))
    font = ImageFont.load_default(size=72)
    small = ImageFont.load_default(size=34)
    draw.text((220, 180), 'TEST PATTERN', font=font, fill=(250, 245, 235))
    draw.text((220, 380), 'A made-up film for the barcode test', font=small, fill=(220, 225, 235))
    draw.text((220, 430), 'Blu-ray', font=small, fill=(220, 225, 235))
    if with_code:
        module = 5
        bits = ean13_bits(CODE)
        x0, y0, h = 360, 1020, 220
        draw.rectangle([x0 - 60, y0 - 40, x0 + len(bits) * module + 60, y0 + h + 90], fill=(255, 255, 255))
        for i, b in enumerate(bits):
            if b == '1':
                draw.rectangle([x0 + i * module, y0, x0 + (i + 1) * module - 1, y0 + h], fill=(0, 0, 0))
        draw.text((x0 - 40, y0 + h + 15), f'{CODE[0]}  {CODE[1:7]}   {CODE[7:]}', font=small, fill=(0, 0, 0))
    return img.rotate(4, resample=Image.BICUBIC, fillcolor=(88, 108, 92)).filter(ImageFilter.GaussianBlur(0.8))


if __name__ == '__main__':
    here = Path(__file__).parent
    box(True).save(here / 'barcode-box.jpg', quality=82)
    box(False).save(here / 'plain-box.jpg', quality=82)
    print('wrote', here / 'barcode-box.jpg', here / 'plain-box.jpg')
