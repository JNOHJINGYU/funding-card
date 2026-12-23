# -*- coding: utf-8 -*-
"""config.js 의 siteUrl 을 index.html 의 og:url / og:image / canonical 에 반영합니다.
카카오톡·문자 미리보기는 JavaScript를 실행하지 않으므로 HTML에 절대주소가 들어가야 합니다.
실행:  python tools/set_site_url.py
"""
import re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
cfg = (root / "config.js").read_text(encoding="utf-8")
m = re.search(r'siteUrl:\s*"([^"]*)"', cfg)
url = m.group(1).strip() if m else ""
if not re.match(r"^https://[^\s\"<>]+$", url):
    sys.exit("config.js 의 siteUrl 에 https:// 로 시작하는 배포 주소를 먼저 입력하세요.")
url = url.rstrip("/") + "/"
img = url + "images/og-image.jpg"
block = f'''<!-- SITE:START (tools/set_site_url.py 가 관리) -->
<link rel="canonical" href="{url}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta name="twitter:image" content="{img}">
<!-- SITE:END -->'''
p = root / "index.html"
html, n = re.subn(r"<!-- SITE:START.*?<!-- SITE:END -->", lambda _: block, p.read_text(encoding="utf-8"), flags=re.S)
if n != 1:
    sys.exit("index.html 의 SITE 표시 영역을 찾지 못했습니다.")
p.write_text(html, encoding="utf-8", newline="\n")
print("반영 완료:", url)
