"""共有したときに出る見出し画像（og.png）と、検索向けの情報を各ページに入れる。

python make_og.py        … 5ページ分の og.png を作り直し、<head> の情報と sitemap.xml の更新日をそろえる
題と説明文は、各ページの <title> と meta description をそのまま使う（ここに別の文を書かない）。
何度走らせても同じ結果になる（入れた所は目印のコメントで囲み、作り直すたびに置き換える）。
"""
import datetime as dt
import json
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
BASE = "https://cart231-ffly-b.github.io/dougu/"
SITE = "小さな道具"
PAGES = ["", "kabe-check/", "nencho/", "furusato/", "iryohi/"]
FONT = "C:/Windows/Fonts/YuGothB.ttc"
W, H = 1200, 630
BEGIN, END = "<!-- og:begin -->", "<!-- og:end -->"


def split_title(title: str) -> list[str]:
    """題を、意味の切れ目（「（」の前）で行に分ける。数字や語の途中では切らない。"""
    m = re.match(r"^(.*?)(（.*）)$", title)
    return [m[1], m[2]] if m and m[1] else [title]


def make_image(path: Path, lines: list[str]) -> None:
    img = Image.new("RGB", (W, H), "#fafaf7")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 28, H], fill="#2f6f4f")
    d.rounded_rectangle([90, 80, W - 70, H - 80], radius=28, fill="#ffffff", outline="#dddddd", width=3)
    y = 140
    for i, line in enumerate(lines):
        size = 84 if i == 0 else 60
        font = ImageFont.truetype(FONT, size)
        while d.textlength(line, font=font) > W - 300 and size > 36:  # 1行に収まるまで小さくする
            size -= 4
            font = ImageFont.truetype(FONT, size)
        d.text((150, y), line, font=font, fill="#222222" if i == 0 else "#444444")
        y += int(size * 1.4)
    small = ImageFont.truetype(FONT, 34)
    d.text((150, H - 190), f"{SITE}｜無料・入れた数字はどこにも送りません", font=small, fill="#555555")
    img.save(path, optimize=True)


def last_change(rel: str) -> str:
    """そのページを最後に変えた commit の日付。git が無ければ今日。"""
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%cs", "--", rel + "index.html"],
                             capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        out = ""
    return out or dt.date.today().isoformat()


def main() -> None:
    urls = []
    for rel in PAGES:
        page = ROOT / rel / "index.html"
        text = page.read_text(encoding="utf-8")
        title = re.search(r"<title>(.*?)</title>", text, re.S)[1].strip()
        desc = re.search(r'<meta name="description" content="([^"]*)"', text)[1]
        name = title.split("｜")[0]
        parts = title.split("｜")
        extra = [parts[1]] if len(parts) > 2 else []  # 題が「名前｜ひとこと｜小さな道具」のときは、ひとことも出す
        make_image(ROOT / rel / "og.png",
                   split_title(name) + extra if rel else [SITE, "年収の壁・年末調整", "ふるさと納税・医療費控除"])
        url = BASE + rel
        data = {"@context": "https://schema.org", "name": name, "description": desc, "url": url, "inLanguage": "ja",
                "image": url + "og.png"}
        if rel:
            data.update({"@type": "WebApplication", "applicationCategory": "FinanceApplication", "operatingSystem": "Any",
                         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
                         "isPartOf": {"@type": "WebSite", "name": SITE, "url": BASE}})
        else:
            data.update({"@type": "WebSite"})
        block = "\n".join([
            BEGIN,
            f'<meta property="og:image" content="{url}og.png">',
            f'<meta property="og:site_name" content="{SITE}">',
            '<meta name="twitter:card" content="summary_large_image">',
            '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>",
            END,
        ])
        if BEGIN in text:
            text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), lambda _: block, text, count=1, flags=re.S)
        else:
            anchor = re.search(r'<meta property="og:url" content="[^"]*">\r?\n', text)
            text = text[:anchor.end()] + block + "\n" + text[anchor.end():]
        page.write_text(text, encoding="utf-8", newline="")
        urls.append((url, last_change(rel)))
    body = "\n".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + body + "\n</urlset>\n", encoding="utf-8", newline="")
    print(f"{len(urls)} ページを更新した")


if __name__ == "__main__":
    main()
