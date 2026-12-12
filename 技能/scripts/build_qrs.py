#!/usr/bin/env python3
"""
批量生成短视频二维码（含单张 + 总表 + 印刷版）。

用法：
  python3 build_qrs.py --base "https://user.github.io/repo/" \
                       --deploy /tmp/ksdeploy \
                       --out /workspace/二维码
"""
import argparse, json, os, qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers.pil import RoundedModuleDrawer, SquareModuleDrawer
from qrcode.image.styles.colormasks import SolidFillColorMask
from PIL import Image, ImageDraw, ImageFont

FR = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FB = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
KS_RED = (255, 44, 84)


def _logo(img, size_ratio=0.20):
    w = img.size[0]
    d0 = int(w * size_ratio)
    logo = Image.new("RGB", (d0, d0), (255, 255, 255))
    d = ImageDraw.Draw(logo)
    d.ellipse([0, 0, d0 - 1, d0 - 1], fill=KS_RED)
    cx, cy = d0 / 2, d0 / 2
    d.polygon([(cx - d0 * .10, cy - d0 * .15),
               (cx - d0 * .10, cy + d0 * .15),
               (cx + d0 * .16, cy)], fill=(255, 255, 255))
    mask = Image.new("L", (d0, d0), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, d0 - 1, d0 - 1], fill=255)
    img.paste(logo, ((w - d0) // 2, (w - d0) // 2), mask)
    return img


def make_qr(url, size=560, colored=True, logo=True):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H,
                       box_size=10, border=2 if colored else 4)
    qr.add_data(url)
    qr.make(fit=True)
    if colored:
        img = qr.make_image(image_factory=StyledPilImage,
                            module_drawer=RoundedModuleDrawer(radius_ratio=0.85),
                            color_mask=SolidFillColorMask(back_color=(255, 255, 255),
                                                          front_color=(22, 24, 28))).convert("RGB")
        if logo:
            img = _logo(img)
    else:
        img = qr.make_image(image_factory=StyledPilImage,
                            module_drawer=SquareModuleDrawer(),
                            color_mask=SolidFillColorMask(back_color=(255, 255, 255),
                                                          front_color=(0, 0, 0))).convert("RGB")
    return img.resize((size, size), Image.LANCZOS)


def _ct(draw, W, txt, font, y, col, maxw=None):
    if maxw:
        while draw.textbbox((0, 0), txt, font=font)[2] > maxw and len(txt) > 4:
            txt = txt[:-2] + "…"
    bb = draw.textbbox((0, 0), txt, font=font)
    draw.text(((W - (bb[2] - bb[0])) / 2, y), txt, font=font, fill=col)


def poster(v, url, colored=True):
    q = make_qr(url, colored=colored, logo=colored)
    PAD, TH = 50, 160
    W = q.size[0] + PAD * 2
    H = q.size[1] + PAD * 2 + TH
    c = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(c)
    if colored:
        d.rectangle([0, 0, W, 8], fill=KS_RED)
    c.paste(q, (PAD, PAD))
    y = PAD + q.size[1] + 30
    _ct(d, W, "扫码观看", ImageFont.truetype(FB, 34), y, (22, 24, 28) if colored else (0, 0, 0))
    _ct(d, W, v.get("title", ""), ImageFont.truetype(FR, 22), y + 48,
        (70, 74, 82) if colored else (40, 40, 40), W - 60)
    sub = v.get("desc", "")
    if v.get("plays"):
        sub += (" ｜ 播放 " + str(v["plays"]) + " 次")
    _ct(d, W, sub, ImageFont.truetype(FR, 19), y + 82,
        (140, 145, 155) if colored else (90, 90, 90), W - 60)
    return c


def sheet(items, cols=4, cell_w=320, cell_h=430):
    rows = (len(items) + cols - 1) // cols
    HEAD = 110
    if len(items) == 1:
        cols, cell_w, cell_h, rows = 1, 460, 640, 1
    W = cols * cell_w + 60
    H = HEAD + rows * cell_h + 40
    canvas = Image.new("RGB", (W, H), (247, 248, 250))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, W, HEAD], fill=KS_RED)
    _ct(d, W, "视频二维码总表", ImageFont.truetype(FB, 40), 24, (255, 255, 255))
    _ct(d, W, "共 %d 个视频 · 每个二维码永久有效" % len(items),
        ImageFont.truetype(FR, 21), 72, (255, 235, 240))
    for i, (v, p) in enumerate(items):
        r, cc = divmod(i, cols)
        x = 30 + cc * cell_w
        yy = HEAD + 20 + r * cell_h
        cw, ch = cell_w - 30, cell_h - 30
        d.rounded_rectangle([x, yy, x + cw, yy + ch], 16,
                            fill=(255, 255, 255), outline=(232, 234, 238), width=2)
        pw = cw - 50
        pp = p.resize((pw, int(p.size[1] * pw / p.size[0])), Image.LANCZOS)
        if pp.size[1] > ch - 40:
            pp = p.resize((int(p.size[0] * (ch - 40) / p.size[1]), ch - 40), Image.LANCZOS)
        canvas.paste(pp, (x + (cw - pp.size[0]) // 2, yy + (ch - pp.size[1]) // 2))
        num = str(i + 1)
        d.ellipse([x + 10, yy + 10, x + 44, yy + 44], fill=KS_RED)
        fn = ImageFont.truetype(FB, 20)
        nb = d.textbbox((0, 0), num, font=fn)
        d.text((x + 27 - (nb[2] - nb[0]) / 2, yy + 27 - (nb[3] - nb[1]) / 2 - 2),
               num, font=fn, fill=(255, 255, 255))
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help="跳转页基础网址，如 https://x.github.io/repo/")
    ap.add_argument("--deploy", required=True, help="含 videos.json 的目录")
    ap.add_argument("--out", default="/workspace/二维码")
    a = ap.parse_args()

    os.makedirs(a.out, exist_ok=True)
    data = json.load(open(os.path.join(a.deploy, "videos.json"), encoding="utf-8"))
    videos = data.get("videos", [])
    base = a.base if a.base.endswith("/") else a.base + "/"

    # 页面始终按 ?id= 取视频（模板不区分单/多视频），因此一律带 id
    items = []
    for v in videos:
        url = base + "?id=" + v["id"]
        p = poster(v, url, colored=True)
        p.save(os.path.join(a.out, "%s.png" % v["id"]))
        poster(v, url, colored=False).save(os.path.join(a.out, "%s_印刷版.png" % v["id"]))
        items.append((v, p))
        print("OK", v["id"], "->", url)

    if items:
        sheet(items).save(os.path.join(a.out, "二维码总表.png"))
    print("TOTAL", len(items), "->", a.out)


if __name__ == "__main__":
    main()
