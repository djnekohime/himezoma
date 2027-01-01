#!/usr/bin/env python3
"""壁紙を追加する:  python scripts/add_wallpaper.py 画像のフォルダ "カテゴリ名"
画像を 長辺2800px以内のJPG にし（撮影場所などの情報は消える）、一覧用の小さい画像も作る。"""
import hashlib, json, sys
from pathlib import Path
from PIL import Image, ImageFilter, ImageOps


def phone_size(im):
    """9:19.5（iPhoneの縦長）にする。横は切らず、主に上へ空を足す（時計とカレンダーが重ならない）。"""
    w, h = im.size
    add = round(w * 19.5 / 9) - h
    if add <= 0:
        return im
    top = round(add * 0.8); bottom = add - top
    # 端の細い帯だけを引き伸ばして強くぼかす（反転コピーは月やカレンダーが二重になるのでしない）
    s = max(8, h // 60)
    out = Image.new("RGB", (w, h + add))
    out.paste(im.crop((0, 0, w, s)).resize((w, top + s * 6)), (0, 0))
    if bottom:
        out.paste(im.crop((0, h - s, w, h)).resize((w, bottom + s * 6)), (0, top + h - s * 6))
    out = out.filter(ImageFilter.GaussianBlur(28))
    f = h // 36                      # 継ぎ目をなじませる幅（広いと上のカレンダーが薄くなる）
    mask = Image.new("L", (w, h), 255)
    for i in range(f):
        v = round(255 * i / f)
        mask.paste(v, (0, i, w, i + 1))
        if bottom:
            mask.paste(v, (0, h - 1 - i, w, h - i))
    out.paste(im, (0, top), mask)
    return out


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "static" / "wallpaper"
DB = ROOT / "data" / "wallpaper.json"

src, cat = Path(sys.argv[1]), sys.argv[2]
items = json.loads(DB.read_text(encoding="utf-8")) if DB.exists() else []
seen = {x["id"] for x in items}
new = []
for p in sorted(src.iterdir()):
    if p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
        continue
    key = hashlib.sha1(p.read_bytes()).hexdigest()[:10]
    if key in seen:
        continue
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    if im.width >= im.height:
        print("横長なので飛ばした:", p.name)
        continue
    im = phone_size(im)
    for sub, size, q in (("full", 2800, 92), ("thumb", 600, 82)):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
        c = im.copy()
        c.thumbnail((size, size), Image.LANCZOS)
        c.save(OUT / sub / f"{key}.jpg", quality=q)  # EXIFは書き出さない
    new.append({"id": key, "category": cat})
    seen.add(key)
    print("追加:", p.name)
items = new + items   # 新しく入れた分を先頭に
DB.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
print("合計", len(items), "枚")
