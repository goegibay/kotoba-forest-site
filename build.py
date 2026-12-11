#!/usr/bin/env python3
"""把 src/ 組成每種語言一個靜態頁（文字在 HTML 裡，不靠 JS 才出現）。

用法：python3 build.py（需要 node 來讀 src/i18n.js）
- src/body.html：頁面結構＋樣式＋腳本（含 /*I18N*/、/*ALT*/、/*PREFIX*/、/*LANG*/ 佔位）
- src/i18n.js：七語文字（zh-TW / zh-CN / en / ko / th / vi / id）
- src/alt.json：各語言商店截圖的替代文字
輸出：index.html（zh-TW）、<lang>/index.html（其他 6 語）、sitemap.xml、robots.txt
"""
import html
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "https://goegibay.github.io/kotoba-forest-site/"  # 正式網域定案後改這裡
ALL_LANGS = ["zh-TW", "zh-CN", "en", "ko", "th", "vi", "id"]
# Owner／Reviewer 2026-12-11（CL-01b §4 (c)）：ko／th／vi 沒有母語審，先不發布；要發布時加回這裡
LANGS = ["zh-TW", "zh-CN", "en", "id"]
DIR = {"zh-TW": "", "zh-CN": "zh-CN/", "en": "en/", "ko": "ko/", "th": "th/", "vi": "vi/", "id": "id/"}
OG_LOCALE = {"zh-TW": "zh_TW", "zh-CN": "zh_CN", "en": "en_US", "ko": "ko_KR", "th": "th_TH", "vi": "vi_VN", "id": "id_ID"}
APP_STORE = "https://apps.apple.com/app/id6796181858"
PLAY = "https://play.google.com/store/apps/details?id=com.kotobaforest.app"
HL = {"zh-TW": "zh_TW", "zh-CN": "zh_CN", "en": "en", "ko": "ko", "th": "th", "vi": "vi", "id": "id"}
AS = {"zh-TW": "tw", "zh-CN": "", "en": "", "ko": "kr", "th": "th", "vi": "vn", "id": "id"}
PLAY_REF = "&referrer=utm_source%3Dkotoba-site%26utm_medium%3Dweb%26utm_campaign%3D{}"  # Play Console 依 utm_source／utm_campaign 拆來源（CL-05）
AS_L = {"id": "?l=id"}  # App Store 印尼區網頁預設顯示英文，帶 l=id 才是印尼文 listing

i18n_src = (ROOT / "src/i18n.js").read_text()
T = json.loads(subprocess.run(
    ["node", "-e", "const fs=require('fs');eval(fs.readFileSync(process.argv[1],'utf8')+';globalThis.T=T');"
     "process.stdout.write(JSON.stringify(T))", str(ROOT / "src/i18n.js")],
    check=True, capture_output=True, text=True).stdout)
ALT = json.loads((ROOT / "src/alt.json").read_text())
body_src = (ROOT / "src/body.html").read_text()


def plain(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s.replace("<br>", " "))).strip()


def emify(s):
    i = s.rfind("<br>")
    return s if i < 0 else s[:i + 4] + "<em>" + s[i + 4:] + "</em>"


def store_links(l):
    a = APP_STORE.replace("apps.apple.com/", "apps.apple.com/" + (AS[l] + "/" if AS[l] else "")) + AS_L.get(l, "")
    return a, PLAY + "&hl=" + HL[l] + PLAY_REF.format(l)


def store_html(d, a, p, pa):
    apple = (f'<a class="store{" primary" if pa else ""}" href="{a}" target="_blank" rel="noopener">'
             f'<svg><use href="#i-apple"/></svg><span><small>{d["dlApple"]}</small><b>App Store</b></span></a>')
    play = (f'<a class="store{"" if pa else " primary"}" href="{p}" target="_blank" rel="noopener">'
            f'<svg><use href="#i-play"/></svg><span><small>{d["dlPlay"]}</small><b>Google Play</b></span></a>')
    return apple + play if pa else play + apple


def title_of(l):
    if l in ("zh-TW", "zh-CN"):
        return "言葉森林 Kotoba Forest"
    return "코토바 포레스트 Kotoba Forest" if l == "ko" else "Kotoba Forest 言葉森林"


def render_body(l, prefix):
    d = T[l]
    out = body_src.replace("/*I18N*/", i18n_src).replace("/*ALT*/", json.dumps(ALT, ensure_ascii=False))
    out = out.replace("/*PREFIX*/", json.dumps(prefix)).replace("/*LANG*/", json.dumps(l))
    style_end = out.index("</style>") + len("</style>")
    script_at = out.rindex("<script>")  # 主腳本是最後一個 <script>（前面還有一行 js class 標記）
    head, page, tail = out[:style_end], out[style_end:script_at], out[script_at:]

    def fill(m):
        tag_open, tag, key = m.group(1), m.group(2), m.group(3)
        if key not in d:
            return m.group(0)
        val = d[key]
        if key == "closeH":
            val = re.sub(r"<span>(.*?)</span>", r"<em>\1</em>", val)
        elif "data-em" in tag_open:
            val = emify(val)
        return f"{tag_open}{val}</{tag}>"

    page = re.sub(r'(<(\w+)\b[^>]*\bdata-i="(\w+)"[^>]*>)(.*?)</\2>', fill, page, flags=re.S)

    def shot(m):
        n = m.group(1)
        alt = html.escape((ALT.get(l) or {}).get(n, ""), quote=True)
        return f'<img data-shot="{n}" src="{prefix}img/{l}-{n}.jpg" alt="{alt}"'
    page = re.sub(r'<img data-shot="(\d+)" alt=""', shot, page)
    page = page.replace('src="img/', f'src="{prefix}img/')

    a, p = store_links(l)
    pa = l in ("zh-TW", "ko")  # 伺服器端預設；JS 依裝置再排一次
    page = page.replace('<div class="stores" data-stores></div>',
                        f'<div class="stores" data-stores>{store_html(d, a, p, pa)}</div>')
    ca, cp = (' class="primary"', "") if pa else ("", ' class="primary"')
    A = f'<a href="{a}" target="_blank" rel="noopener"{ca}>App Store</a>'
    P = f'<a href="{p}" target="_blank" rel="noopener"{cp}>Google Play</a>'
    page = page.replace('<div class="dock" data-dock></div>', f'<div class="dock" data-dock>{A + P if pa else P + A}</div>')
    for x in ALL_LANGS:
        if x not in LANGS:
            page = re.sub(rf'<option value="{x}">[^<]*</option>', "", page)
    page = page.replace(f'<option value="{l}">', f'<option value="{l}" selected>')
    return head, page + tail


# Reviewer 2026-12-11（REVIEW-CL-01 §5-1 選 b）：時間說法不進 JSON-LD（頁面文案不變）
TIME_CLAUSE = re.compile(r"[，,]\s*(每天幾分鐘|每天几分钟|a few minutes a day|하루 몇 분|mỗi ngày vài phút|beberapa menit sehari)|\s*วันละไม่กี่นาที")
TIME_FAQ = {"q5"}  # 每天要花多少時間？


def ld_desc(d):
    return TIME_CLAUSE.sub("", plain(d["lede"]))


def jsonld(l, url):
    d = T[l]
    a, p = store_links(l)
    graph = [
        {"@type": "SoftwareApplication", "@id": BASE + "#app",
         "name": d["brand"] if d["brand"] == "Kotoba Forest" else f'{d["brand"]} Kotoba Forest',
         "alternateName": [x for x in ("Kotoba Forest", "言葉森林") if x != d["brand"]],
         "operatingSystem": "iOS, Android", "applicationCategory": "EducationalApplication",
         "inLanguage": l, "description": ld_desc(d), "url": url,
         "sameAs": [APP_STORE, PLAY]},
        {"@type": "FAQPage", "inLanguage": l, "mainEntity": [
            {"@type": "Question", "name": plain(d[f"q{i}"]),
             "acceptedAnswer": {"@type": "Answer", "text": plain(d[f"a{i}"])}}
            for i in range(1, 10) if f"q{i}" in d and f"q{i}" not in TIME_FAQ]},
    ]
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)


def head_meta(l):
    d = T[l]
    url = BASE + DIR[l]
    alts = "\n".join(f'<link rel="alternate" hreflang="{x}" href="{BASE + DIR[x]}">' for x in LANGS)
    desc = html.escape(plain(d["lede"]), quote=True)
    return (
        f'<title>{title_of(l)}</title>\n'
        f'<meta name="description" content="{desc}">\n'
        f'<link rel="canonical" href="{url}">\n{alts}\n'
        f'<link rel="alternate" hreflang="x-default" href="{BASE + DIR["en"]}">\n'
        f'<meta property="og:type" content="website">\n'
        f'<meta property="og:url" content="{url}">\n'
        f'<meta property="og:title" content="{title_of(l)}">\n'
        f'<meta property="og:description" content="{desc}">\n'
        f'<meta property="og:image" content="{BASE}img/{l}-7.jpg">\n'
        f'<meta property="og:locale" content="{OG_LOCALE[l]}">\n'
        f'<script type="application/ld+json">\n{jsonld(l, url)}\n</script>\n'
    ), url


for l in LANGS:
    prefix = "../" if DIR[l] else ""
    head, page = render_body(l, prefix)
    meta, url = head_meta(l)
    head = re.sub(r"<title>.*?</title>\s*", "", head, flags=re.S)
    head = re.sub(r'<meta (name="description"|property="og:[a-z]+")[^>]*>\s*', "", head)
    head = head.replace('href="img/', f'href="{prefix}img/')
    doc = (f'<!doctype html>\n<html lang="{l}">\n<head>\n<meta charset="utf-8">\n'
           '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
           + meta + head + "\n</head>\n<body>\n" + page + "\n</body>\n</html>\n")
    out = ROOT / DIR[l] / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)
    print("wrote", out.relative_to(ROOT), len(doc), "bytes")

urls = "\n".join(
    f"  <url><loc>{BASE + DIR[l]}</loc>\n"
    + "\n".join(f'    <xhtml:link rel="alternate" hreflang="{x}" href="{BASE + DIR[x]}"/>' for x in LANGS)
    + "\n  </url>" for l in LANGS)
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
    'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + urls + "\n</urlset>\n")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")
print("wrote sitemap.xml, robots.txt")
