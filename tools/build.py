# -*- coding: utf-8 -*-
"""shop.pie-up.kr 정적 사이트 생성기.  python3 tools/build.py"""
import json, os, html, shutil
from datetime import date
from kakao_reviews import KR, mask
from data import P, REVIEWS, DETAIL, BY, CATS, IMG, RV, AS_OF, buy_url, home_ref, PACK_URL, KAKAO, KAKAO_CH, MENTOR_SITE, REF

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://shop.pie-up.kr"
SITE = "가치부업멘토팀 × 파이업 SHOP"
ORG = "가치부업멘토팀"
NAVER_VERIFY = "075fa8dc00f894cf9478bc9019bf318a50d6de4d"   # 네이버 서치어드바이저 HTML 태그 content 값
VER = "20261215a"
E = html.escape


# ---------------- 공식몰 자동 동기화 데이터(catalog.json) 병합 ----------------
import re as _re
# 공식몰 원본이 옆으로 누워 있는 후기 사진(시계방향 회전 각도)
ROTATE = {"261108-4735ae57862a.jpeg": 90}


USED_PHOTOS = set()


def rvsrc(ph):
    """정리된 로컬 사진이 있으면 그것을, 없으면 공식몰 원본을 사용"""
    USED_PHOTOS.add(ph)
    return f"/assets/img/rv/{ph}.jpg" if os.path.exists(os.path.join(ROOT, "assets", "img", "rv", ph + ".jpg")) else f"{RV}{ph}"


def rot(ph):
    if os.path.exists(os.path.join(ROOT, "assets", "img", "rv", ph + ".jpg")):
        return ""  # 로컬 사진은 회전이 이미 반영됨
    d = ROTATE.get(ph)
    return f' class="rot{d}"' if d else ""

CAT_FILE = os.path.join(ROOT, "tools", "catalog.json")
# 효능·질병·수익 단정으로 읽힐 수 있는 후기/문구는 자동 게시하지 않음
BAN = _re.compile(r"주름|미백|기미|잡티|밝아|화이트닝|탄력|리프팅|붓기|부기|여드름|트러블|아토피|치료|효과|개선|재생|흉터|모공|피부과|시술|보톡스|작아|안티에이징|세포|수익|돈 ?벌|부업")
# 사람이 확인해 뺀 후기 사진(얼굴 노출·제품 무관 등). 새로 발견하면 여기에 파일명 추가
EXCLUDE_PHOTOS = {"261108-144f5ac18c3c.jpeg",  # 제품 무관(음식)
                  "261024-3d3eca6ae3dc.jpeg", "261205-ca60cbe9d7a9.jpg", "261102-64e8b0761dca.png"}
REVIEWS_PER_PRODUCT = 3


def _auto_cat(line, name, slug):
    t = line + " " + name
    if "세트" in t or slug.startswith(("pack", "starter")): return "set"
    if "인퓨젠" in t: return "infugen"
    if "멜라" in t: return "mela"
    if "선크림" in t or "썬" in t: return "sun"
    if any(k in t for k in ("클렌저", "필링", "세안")): return "clean"
    if "마스크" in t: return "mask"
    if "세트" in t: return "set"
    return "nkcell"


def _kind(name):
    for k in ("바디 미스트", "미스트", "선크림", "클렌저", "필링젤", "마스크팩", "토너", "앰플", "세럼", "부스터", "크림", "키트", "세트"):
        if k in name: return k
    return "스킨케어"


def _load_catalog():
    global P, REVIEWS, DETAIL, BY, AS_OF
    if not os.path.exists(CAT_FILE):
        return
    cat = json.load(open(CAT_FILE, encoding="utf-8"))
    cur = {p["slug"]: p for p in P}
    newP, newR, newD = [], {}, {}
    for c in cat["products"]:
        b = cur.get(c["slug"], {})
        is_set = "크리에이터 세트" in c.get("line", "")
        if is_set:
            comp = c["line"].split("·", 1)[-1].strip()
            sub, about = f"구성: {comp}", (f"{c['name']}는 파이업 공식몰의 크리에이터 세트입니다(공식몰 기준 1인 1회 구매). 화장품 구성({comp})이 함께 들어 있으며, 크리에이터 신청은 선택입니다. "
                                         "구매 금액 회수나 수익은 보장되지 않습니다. 구성·환불 규정은 아래 공식 상세정보와 공식몰 안내를 꼭 확인하세요.")
            b = dict(b, sub=sub, about=about, line="크리에이터 세트")
        sub = b.get("sub") or (c["sub"] if c.get("sub") and not BAN.search(c["sub"]) else "")
        p = dict(
            slug=c["slug"], cat=b.get("cat") or _auto_cat(c.get("line", ""), c["name"], c["slug"]),
            line=b.get("line") or c.get("line") or "룰루뷰", name=c["name"], sub=sub,
            price=c["price"], orig=c["orig"] if c["orig"] > c["price"] else 0,
            rating=c.get("rating", ""), count=c.get("count", 0), imgs=[c["thumb"]], dir=c.get("dir") or c["slug"],
            kind=b.get("kind") or _kind(c["name"]), soldout=c.get("soldout", False),
            badge=b.get("badge") if c["slug"] in cur else "NEW",
            about=b.get("about") or f"{c['name']}은(는) 파이업 공식몰에서 판매하는 {c.get('line') or '룰루뷰'} 제품입니다. 성분·용량·사용법은 아래 공식 상세정보에서 확인하세요.")
        newP.append(p)
        newD[c["slug"]] = c.get("detail", [])
        picks = []
        for r in c.get("reviews", []):
            ph = [x for x in r.get("photos", []) if x not in EXCLUDE_PHOTOS]
            if not ph or BAN.search(r["tx"]):
                continue
            tx = r["tx"] if len(r["tx"]) <= 80 else r["tx"][:78].rstrip() + " …"
            picks.append((r["n"], r["dt"], tx, ph[0]))
            if len(picks) >= REVIEWS_PER_PRODUCT:
                break
        if picks:
            newR[c["slug"]] = picks
    P, REVIEWS, DETAIL, AS_OF = newP, newR, newD, cat["as_of"]
    BY = {p["slug"]: p for p in P}


_load_catalog()

CATNAME = dict(CATS)
WORDS = ["리본 크림", "엔케이셀 키트", "방아 토너", "톤업 선크림", "멜라클리닉"]


def won(n):
    return f"{n:,}원"


def ico(name):
    s = {
        "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M3 6h18M3 12h18M3 18h18"/></svg>',
        "close": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M5 5l14 14M19 5L5 19"/></svg>',
        "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>',
        "review": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.8l-5.2 2.8 1-5.8-4.3-4.1 5.9-.9z"/></svg>',
        "chat": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 3C6.5 3 2 6.6 2 11c0 2.8 1.8 5.3 4.6 6.7l-.9 3.4c-.1.4.3.7.6.5l4-2.7c.6.1 1.1.1 1.7.1 5.5 0 10-3.6 10-8S17.5 3 12 3z"/></svg>',
        "up": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 19V5M6 11l6-6 6 6"/></svg>',
        "share": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="M8.2 10.8l7.6-4.4M8.2 13.2l7.6 4.4"/></svg>',
        "prev": '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="#111" stroke-width="1.8"><path d="M15 5l-7 7 7 7"/></svg>',
        "next": '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="#111" stroke-width="1.8"><path d="M9 5l7 7-7 7"/></svg>',
        "pause": '<svg viewBox="0 0 24 24" width="14" height="14"><path d="M7 5h3v14H7zM14 5h3v14h-3z" fill="#111"/></svg>',
        "home": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M3 11l9-7 9 7v9H3z"/></svg>',
    }
    return s[name]


def img_url(p, i=0):
    return IMG + p.get("dir", p["slug"]) + "/" + p["imgs"][i]


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>"


ORG_LD = {"@type": "Organization", "@id": BASE + "/#org", "name": ORG, "alternateName": ["가치멘토팀", "가치부업"],
          "url": BASE + "/", "sameAs": [MENTOR_SITE + "/", KAKAO_CH], "logo": BASE + "/assets/img/logo.png"}
# 우선 키워드 (사용자 지시 2026-12-12): 파이업 최우선. 이 사이트는 화장품 안내라 띄부띄부·릴픽스는 조직 정보·ABOUT에만 쓴다.
ORG_LD["knowsAbout"] = ["파이업", "띄부띄부", "릴픽스", "파이업 크리에이터", "룰루뷰", "인퓨젠"]
SITE_LD = {"@type": "WebSite", "@id": BASE + "/#site", "name": SITE, "alternateName": ["파이업 SHOP", "파이업 쇼핑몰", "룰루뷰 화장품 안내", "파이업 제품 후기"], "keywords": "파이업, 파이업 쇼핑몰, 룰루뷰, 룰루뷰 화장품, 파이업 화장품, 파이업 후기, 엔케이셀, 인퓨젠", "inLanguage": "ko-KR", "publisher": {"@id": BASE + "/#org"}}


def crumbs(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (n, u) in enumerate(items)]}


KW = "파이업, 파이업 쇼핑몰, 룰루뷰, 룰루뷰 화장품, 룰루뷰 엔케이셀, 파이업 화장품, 파이업 후기, 파이업 크리에이터, 엔케이셀, 인퓨젠"


def head(title, desc, path, og=None, extra_ld=None, robots="index,follow", kw=None):
    og = og or BASE + "/assets/img/og.jpg"
    graph = [ORG_LD, SITE_LD] + (extra_ld or [])
    nv = f'<meta name="naver-site-verification" content="{NAVER_VERIFY}">' if NAVER_VERIFY else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="keywords" content="{E(kw or KW)}">
<link rel="canonical" href="{BASE}{path}">
<meta name="robots" content="{robots}">
<meta name="author" content="{ORG}">
{nv}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{E(SITE)}">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{og}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#a16e72">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="/app-shop.webmanifest"><link rel="apple-touch-icon" href="/assets/icon/shop-green-180.png"><meta name="apple-mobile-web-app-title" content="파이업 SHOP">
<script>addEventListener('beforeinstallprompt',function(e){{e.preventDefault();window.__a2hsDeferred=e}})</script>
<link rel="alternate" type="text/plain" title="llms.txt" href="/llms.txt">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preconnect" href="https://pie-up.com">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&display=swap">
<link rel="stylesheet" href="/assets/site.css?v={VER}">
<!-- SHOP-SEO:head -->
{ld({"@context": "https://schema.org", "@graph": graph})}
</head>
<body>
"""


def header():
    cats = "".join(f'<a href="/shop/#{k}">{E(v)}</a>' for k, v in CATS)
    return f"""<a class="sr" href="#main">본문 바로가기</a>
<div class="band"><a href="{KAKAO}" target="_blank" rel="noopener"><span class="pc-only">가치부업멘토팀 </span>카카오톡 채널 추가하고 제품 상담 받기 →</a><button type="button" data-band-close aria-label="안내 닫기">×</button></div>
<header class="hd"><div class="hd-in">
<div><button class="icon-btn" type="button" data-open aria-label="메뉴 열기">{ico('menu')}</button></div>
<a class="logo" href="/" aria-label="{SITE} 홈"><b>gachi<i>×</i>pie-up</b><small>가치 × 파이업 SHOP</small></a>
<div class="hd-r">
<form class="search" action="/shop/" role="search"><label class="sr" for="q">제품 검색</label><input id="q" name="q" type="search" placeholder="{WORDS[0]}" data-words='{json.dumps(WORDS, ensure_ascii=False)}'><button aria-label="검색">{ico('search')}</button></form>
<a class="icon-btn" href="/reviews/" aria-label="포토후기">{ico('review')}</a>
<a class="icon-btn" href="{KAKAO}" target="_blank" rel="noopener" aria-label="카카오톡 상담">{ico('chat')}</a>
</div></div></header>
<div class="dim" data-close></div>
<aside class="drawer" aria-label="전체 메뉴">
<div class="top"><button class="icon-btn" type="button" data-close aria-label="메뉴 닫기">{ico('close')}</button><a class="logo" href="/"><b>gachi<i>×</i>pie-up</b></a></div>
<div class="hello"><a href="{KAKAO}" target="_blank" rel="noopener">KAKAO 상담 ›</a><p>제품 고르기부터 구매 방법까지 멘토팀이 답해 드려요.</p></div>
<nav>
<details><summary>ABOUT</summary><div><a href="/about/">가치부업멘토팀 이야기</a><a href="{MENTOR_SITE}/mentor/">멘토팀 소개 (pie-up.kr)</a></div></details>
<details open><summary>SHOP</summary><div>{cats}</div></details>
<details><summary>REVIEW</summary><div><a href="/reviews/">공식몰 구매 후기</a><a href="/reviews/kakao/">크리에이터 톡 후기</a></div></details>
<a href="/faq/">FAQ</a>
<a href="{home_ref()}" target="_blank" rel="sponsored noopener">파이업 공식몰</a>
</nav></aside>
<main id="main">
"""


def footer():
    return f"""</main>
<footer class="ft">
<div class="ft-in">
<div><p><b>운영</b> : {ORG} (가치창업가들)</p><p>본 사이트는 파이업 공식 사이트가 아니며, 가치부업멘토팀이 운영합니다.</p><p>멘토팀 홈 : <a href="{MENTOR_SITE}/">pie-up.kr</a></p></div>
<div><p><b>구매 안내</b></p><p>이 사이트의 구매 버튼은 가치부업멘토팀의 파이업 소개 링크입니다. 링크로 구매하면 파이업 공식몰 기준에 따라 멘토팀이 적립을 받을 수 있으며, 결제 금액은 공식몰 판매가와 같습니다.</p><p>판매·결제·배송·환불은 파이업 공식몰(주식회사 제이비엠파트너스)에서 진행됩니다.</p></div>
<div><p><b>표기 기준</b></p><p>가격·평점·후기 수 : 파이업 공식몰 {AS_OF} 조회 기준(변동 가능)</p><p>후기 : 공식몰 '구매 확인' 후기 발췌, 원문은 공식몰에서 확인</p><p>제품 사진 : 파이업 공식몰 / 배너 사진 : 이해를 돕기 위한 연출 이미지</p></div>
<div class="soc"><a href="{KAKAO}" target="_blank" rel="noopener" aria-label="카카오톡 채널">{ico('chat')}</a><a href="{MENTOR_SITE}/" aria-label="pie-up.kr">{ico('home')}</a></div>
</div>
<div class="giant" aria-hidden="true"><span>gachi<i>×</i>pie-up<em>가치 × 파이업</em></span><small>© 2026 {ORG}. All rights reserved.</small></div>
</footer>
<div class="fab"><a class="k" href="{KAKAO}" target="_blank" rel="noopener" aria-label="카카오톡 상담">{ico('chat')}</a><button type="button" data-top aria-label="맨 위로">{ico('up')}</button></div>
<script src="/assets/site.js?v={VER}" defer></script>
<script>window.A2HS_CONF={{name:"파이업 SHOP",short:"파이업 SHOP",color:"#4f7564",icon:"https://shop.pie-up.kr/assets/icon/shop-green-180.png",sw:"/sw.js"}}</script>
<script src="/assets/a2hs.js?v={VER}" defer></script>
</body></html>
"""


def card(p, rank=None, eager=False):
    off = round((1 - p["price"] / p["orig"]) * 100) if p.get("orig") else 0
    pr = (f'<span class="off">{off}%</span> ' if off else "") + f'<b>{won(p["price"])}</b>' + (f' <s>{p["orig"]:,}원</s>' if off else "")
    meta = f'<span class="st">★ {p["rating"]}</span> · 공식몰 후기 {p["count"]}' if p["count"] else "공식몰 신규 입고"
    bd = f'<span class="badge{" new" if p.get("badge") == "NEW" else ""}">{p["badge"]}</span>' if p.get("badge") else ""
    rk = f'<span class="rank">{rank}</span>' if rank else ""
    so = '<span class="so">SOLD OUT</span>' if p.get("soldout") else ""
    return (f'<a class="pc reveal" href="/p/{p["slug"]}/" data-c="{p["cat"]}" data-n="{E(p["name"].replace(" ", ""))}" data-p="{p["price"]}" data-r="{p["count"]}">'
            f'<div class="im">{rk}<img src="{img_url(p)}" alt="{E(p["name"])}" loading="{"eager" if eager else "lazy"}" width="800" height="996">{so}<span class="hov">상세 보기 · 후기 {p["count"]}개</span></div>'
            f'<p class="nm">{E(p["name"])}</p><div class="pr">{pr}</div><div class="meta">{meta}</div>{bd}</a>')


def write(path, content):
    full = os.path.join(ROOT, path.lstrip("/"))
    if full.endswith("/"):
        full += "index.html"
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


# ---------------- HOME ----------------
def _by(slug):
    return BY.get(slug) or sorted(P, key=lambda x: -x["count"])[0]


def home():
    slides = [
        ("hero1.jpg", "NK CELL REBORN", "Reborn<br>Cream", f"쫀쫀하게 감싸는 마무리 한 겹.<br>공식몰 후기 {BY['nkcell-reborn-cream']['count'] if 'nkcell-reborn-cream' in BY else ''}개, 엔케이셀 리본 크림", "/p/nkcell-reborn-cream/", "리본 크림 보기"),
        ("hero2-logo.jpg", "THE BEST KIT", "Step by<br>Step", "부스터 · 세럼 · 크림을 순서대로.<br>처음이라면 엑티브 엔케이셀 키트", "/p/nkcell-kit/", "키트 보기"),
        ("hero3-logo.jpg", "NEW · INFUGEN", "Cool<br>Down", "시원하게 시작하는 아침 루틴.<br>방아 티 라인 토너 · 크림 · 바디 미스트", "/shop/#infugen", "인퓨젠 라인 보기"),
    ]
    sh = ""
    for i, (im, eb, h, p, u, c) in enumerate(slides):
        sh += (f'<div class="slide{" on" if i == 0 else ""}"><img src="/assets/img/{im}" alt="" {"fetchpriority=high" if i == 0 else "loading=lazy"} width="1344" height="752">'
               f'<div class="txt"><p class="eyebrow">{eb}</p><h2>{h}</h2><p>{p}</p><a class="btn" href="{u}">{c}</a></div></div>')
    q = [
        (KAKAO, '<svg viewBox="0 0 48 48"><rect width="48" height="48" rx="14" fill="#fee500"/><text x="24" y="31" text-anchor="middle" font-size="17" font-weight="800" fill="#3a1d1d" font-family="Arial">Ch</text></svg>', "카톡 채널<br>구매 상담", "", True),
        ("/p/nkcell-reborn-cream/", f'<img src="{img_url(_by("nkcell-reborn-cream"))}" alt="" loading="lazy">', "BEST<br>리본 크림", "♥", False),
        ("/p/nkcell-kit/", f'<img src="{img_url(_by("nkcell-kit"))}" alt="" loading="lazy">', "엔케이셀<br>키트", "", False),
        ("/shop/#infugen", f'<img src="{img_url(_by("infugen-sorbet-cream"))}" alt="" loading="lazy">', "NEW<br>인퓨젠", "N", False),
        ("/shop/#mela", f'<img src="{img_url(_by("mela-cream"))}" alt="" loading="lazy">', "MELA<br>CLINIC", "", False),
        ("/shop/#sun", f'<img src="{img_url(_by("uv-tone-up-sun"))}" alt="" loading="lazy">', "SUN<br>CARE", "", False),
        ("/reviews/", f'<svg viewBox="0 0 48 48" fill="none" stroke="#a16e72" stroke-width="2"><rect x="8" y="11" width="32" height="26" rx="3"/><circle cx="24" cy="24" r="6"/><path d="M17 11l2-4h10l2 4"/></svg>', "공식몰<br>포토후기", "", False),
    ]
    qh = "".join(f'<a href="{u}"{" target=_blank rel=noopener" if ext else ""}><div class="c">{im}{f"<em>{b}</em>" if b else ""}</div>{t}</a>' for u, im, t, b, ext in q)
    best = sorted([p for p in P if p["cat"] != "set"], key=lambda x: -x["count"])[:4]
    bh = "".join(card(p, i + 1) for i, p in enumerate(best))
    new = ([p for p in P if p.get("badge") == "NEW"] + [p for p in P if p.get("badge") != "NEW"])[:4]
    nh = "".join(card(p) for p in new)
    wall_src = []
    for p in sorted(P, key=lambda x: -x["count"]):
        for r in REVIEWS.get(p["slug"], [])[:2]:
            wall_src.append((p["slug"], r))
    wall_src = wall_src[:9]
    wh = ""
    for s, (n, dt, tx, ph) in wall_src:
        wh += f'<a href="/reviews/#{s}"><img{rot(ph)} src="{rvsrc(ph)}" alt="{E(BY[s]["name"])} 공식몰 포토후기" loading="lazy"><span class="tag"><b>{E(BY[s]["kind"])}</b>{E(tx[:26])}…</span></a>'
    body = f"""<section class="hero" aria-label="추천 제품">
<div class="slides">{sh}</div>
<div class="ctl"><span class="bar"><i></i></span><span class="num">01 / 03</span><button type="button" data-prev aria-label="이전 배너">{ico('prev')}</button><button type="button" data-pause aria-label="자동 넘김 일시정지">{ico('pause')}</button><button type="button" data-next aria-label="다음 배너">{ico('next')}</button></div>
<span class="staged">연출 이미지</span>
</section>
<h1 class="sr">파이업 SHOP — 파이업 룰루뷰 엔케이셀·인퓨젠 제품과 공식몰 후기 모음 (가치부업멘토팀)</h1>
<nav class="quick" aria-label="바로가기">{qh}</nav>
<section class="sec wrap"><div class="sec-h reveal"><h2>BEST SELLER</h2><p>파이업 공식몰 후기 많은 순 · {AS_OF} 기준</p></div><div class="grid">{bh}</div><div class="more"><a href="/shop/">VIEW MORE</a></div></section>
<section class="sec wrap"><div class="sec-h reveal"><h2>NEW ARRIVALS</h2><p>방아 티 인퓨젠 라인과 3스텝 마스크팩</p></div>
<div class="na"><div class="big reveal"><img src="/assets/img/portrait.jpg" alt="크림을 바르는 여성 연출 사진" loading="lazy" width="800" height="1000"><span>연출 이미지</span></div><div class="grid">{nh}</div></div>
<div class="more"><a href="/shop/#infugen">VIEW MORE</a></div></section>
<section class="sec wrap"><div class="promo">
<a href="{KAKAO}" target="_blank" rel="noopener"><small>어떤 제품부터 써야 할지 모르겠다면</small><b>카카오톡 채널로<br>멘토팀에 물어보세요</b><span class="kk">Ch</span></a>
<a href="/p/nkcell-kit/"><small>처음 쓰는 분께 많이 권하는</small><b>엔케이셀 키트<br>3단계 루틴</b><img src="{img_url(_by('nkcell-kit'))}" alt="" loading="lazy"></a>
<a href="/about/"><small>한 명의 멘토가 아닌</small><b>전문 마케팅팀이<br>함께하는 파이업</b><img src="/assets/img/desk.jpg" alt="" loading="lazy"></a>
</div></section>
<section class="film" aria-label="제형 영상"><video src="/assets/video/texture.mp4" poster="/assets/video/texture.jpg" autoplay muted loop playsinline preload="metadata" aria-hidden="true"></video><div class="cap"><p>Texture, first.</p><span>연출 영상</span></div></section>
<section class="sec"><div class="sec-h reveal"><h2>PHOTO REVIEW</h2><p>파이업 공식몰 '구매 확인' 포토후기 · 사진을 누르면 제품별 후기로 이동</p></div><div class="wall">{wh}</div><div class="more"><a href="/reviews/">공식몰 후기 전체 보기</a><a href="/reviews/kakao/">크리에이터 톡 후기 보기</a></div></section>
"""
    desc = "파이업 제품을 한눈에. 룰루뷰 엔케이셀 리본 크림, 키트, 인퓨젠 방아 토너, 톤업 선크림까지 파이업 공식몰 가격·평점·포토후기와 구매 링크를 가치부업멘토팀이 정리했습니다."
    itemlist = {"@type": "ItemList", "name": "BEST SELLER", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{BASE}/p/{p['slug']}/", "name": p["name"]} for i, p in enumerate(best)]}
    write("/", head("파이업 쇼핑몰 SHOP | 룰루뷰 화장품 엔케이셀·인퓨젠 제품과 후기 - 가치부업멘토팀 × 파이업", desc, "/", extra_ld=[itemlist]) + header() + body + footer())


# ---------------- SHOP ----------------
def shop():
    tabs = "".join(f'<a href="#{k}" data-cat="{k}"{" class=on" if k == "all" else ""}>{E(v)}</a>' for k, v in CATS)
    cards_ = "".join(card(p, eager=i < 6) for i, p in enumerate(sorted(P, key=lambda x: -x["count"])))
    body = f"""<div class="ph"><h1>SHOP</h1><p>파이업 공식몰에서 판매하는 룰루뷰·인퓨젠 제품입니다. 구매 버튼을 누르면 공식몰 해당 제품으로 이동합니다.</p></div>
<nav class="tabs" aria-label="카테고리">{tabs}</nav>
<section class="wrap"><div class="toolbar"><span><span data-q></span>총 <b data-count>{len(P)}</b>개 상품</span><label><span class="sr">정렬</span><select data-sort><option value="rv">후기 많은 순</option><option value="low">낮은 가격 순</option><option value="high">높은 가격 순</option></select></label></div>
<div class="grid g3" data-shop>{cards_}</div>
<div class="empty" hidden><p>찾는 제품이 없어요.</p><p><a href="{KAKAO}" target="_blank" rel="noopener">카카오톡으로 제품 추천 받기 →</a> 또는 <a href="#all" data-cat="all">전체 제품 보기</a></p></div></section>
"""
    il = {"@type": "ItemList", "name": "파이업 제품 전체", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{BASE}/p/{p['slug']}/", "name": p["name"]} for i, p in enumerate(P)]}
    write("/shop/", head(f"파이업 쇼핑몰 제품 전체 {len(P)}종 | 룰루뷰·인퓨젠 가격·후기 비교 - 가치부업멘토팀", f"엔케이셀 리본 크림·세럼·부스터·키트, 인퓨젠 방아 티 라인, 멜라클리닉, 톤업 선크림, 마스크팩까지 파이업 공식몰 제품 {len(P)}종의 가격과 후기 수를 한 페이지에서 비교하세요.", "/shop/", extra_ld=[il, crumbs([("홈", "/"), ("SHOP", "/shop/")])]) + header() + body + footer())


# ---------------- PRODUCT ----------------
BUY_FAQ = [
    ("이 사이트에서 결제하나요?", "아니요. 이 사이트는 제품 정보와 후기를 정리한 안내 사이트이고, 결제·배송·환불은 모두 파이업 공식몰(pie-up.com)에서 진행됩니다. 구매 버튼을 누르면 공식몰의 같은 제품 페이지로 이동합니다."),
    ("소개 링크로 사면 가격이 달라지나요?", "아니요. 결제 금액은 공식몰 판매가와 같습니다. 소개 링크로 구매하면 공식몰 기준에 따라 가치부업멘토팀이 적립을 받을 수 있습니다."),
    ("배송비와 발송일은요?", f"파이업 공식몰 안내 기준 5만 원 이상 구매 시 무료배송이며, 오후 2시 이전 주문은 당일 발송됩니다({AS_OF} 확인, 변경될 수 있어 결제 화면에서 다시 확인하세요)."),
    ("환불은 어떻게 하나요?", "공식몰 기준 단순 변심은 수령일부터 7일 이내 요청할 수 있으며, 개봉·사용한 제품은 어렵습니다(제품 이상·오배송은 예외). 표시·광고와 다른 경우 수령일부터 3개월 이내 요청할 수 있습니다. 정확한 절차는 공식몰 고객센터 안내를 따릅니다."),
]


def product(p):
    s = p["slug"]
    off = round((1 - p["price"] / p["orig"]) * 100) if p.get("orig") else 0
    pr = (f'<span class="off">{off}%</span> ' if off else "") + f'<b>{won(p["price"])}</b>' + (f' <s>{p["orig"]:,}원</s>' if off else "")
    rate = (f'<p class="rate">파이업 공식몰 평점 <b>★ {p["rating"]}</b> · 후기 {p["count"]}개 <span>({AS_OF} 기준)</span></p>' if p["count"]
            else '<p class="rate">공식몰 신규 입고 제품으로 아직 후기가 많지 않습니다.</p>')
    so = '<p class="note"><b>조회 시점 기준 품절</b> — 공식몰에서 재입고 여부를 확인하세요.</p>' if p.get("soldout") else ""
    bd = f'<span class="badge{" new" if p.get("badge") == "NEW" else ""}">{p["badge"]}</span>' if p.get("badge") else ""
    rv = REVIEWS.get(s, [])
    rvh = "".join(f'<a class="rv" href="{buy_url(s)}" target="_blank" rel="sponsored noopener"><div class="im"><img{rot(ph)} src="{rvsrc(ph)}" alt="{E(p["name"])} 구매 후기 사진" loading="lazy"></div><div class="st">★★★★★</div><q>{E(tx)}</q><div class="who">{E(n)} · {dt}</div><span class="src">구매 확인 · 파이업 공식몰</span></a>' for n, dt, tx, ph in rv)
    rv_sec = (f'<div class="rv-row">{rvh}</div><p class="note" style="margin-top:18px">후기는 파이업 공식몰 구매 확인 후기 발췌이며 사용감에는 개인차가 있습니다. 전체 후기 {p["count"]}개는 <a href="{buy_url(s)}" target="_blank" rel="sponsored noopener">공식몰에서 확인</a>하세요.</p>'
              if rv else '<p class="empty">아직 공식몰 포토후기가 없는 제품입니다.</p>')
    krs = kr_for(s)
    kr_sec = (f'<section class="wrap" id="talk" style="scroll-margin-top:130px;padding-top:72px"><div class="sec-h"><h2>CREATOR TALK</h2><p>파이업 크리에이터 단톡방 실사용 대화 · 경제적 이해관계 있음</p></div>'
              f'<div class="kcs">{"".join(kr_card(r, here=s) for r in (krs[:3] + [x for x in krs[3:] if x.get("neg")][:1] if len(krs) > 4 else krs))}</div><p class="note" style="margin-top:18px">{KR_NOTE} '
              f'<a href="/reviews/kakao/#{s}">이 제품의 크리에이터 톡 후기 {len(krs)}건 모두 보기 →</a></p></section>') if krs else ""
    det = "".join(f'<img src="{IMG}{p.get("dir", s)}/{f}" alt="{E(p["name"])} 공식 상세 이미지 {i}" loading="lazy" decoding="async">' for i, f in enumerate(DETAIL.get(s, []), 1))
    rel = [x for x in P if x["cat"] == p["cat"] and x["slug"] != s][:4]
    if len(rel) < 4:
        rel += [x for x in sorted(P, key=lambda x: -x["count"]) if x not in rel and x["slug"] != s][:4 - len(rel)]
    relh = "".join(card(x) for x in rel)
    faq = BUY_FAQ
    faqh = "".join(f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in faq)
    spec = [("브랜드·라인", p["line"]), ("제품 유형", p["kind"]), ("공식몰 판매가", won(p["price"]) + (f" (정가 {p['orig']:,}원)" if off else "")),
            ("판매처", "파이업 공식몰 (주식회사 제이비엠파트너스)"), ("정보 기준일", AS_OF)]
    spech = "".join(f"<tr><th>{E(a)}</th><td>{E(b)}</td></tr>" for a, b in spec)
    body = f"""<div class="wrap"><div class="pd">
<div class="gal"><img src="{img_url(p)}" alt="{E(p["name"])}" fetchpriority="high" width="800" height="996"></div>
<div class="box"><div class="crumb"><a href="/shop/#{p["cat"]}">SHOP · {E(CATNAME[p["cat"]])}</a><button class="share" type="button" data-share aria-label="공유하기">{ico('share')}</button></div>
<h1>{E(p["name"])}</h1><p class="sub">{E(p["sub"])}</p>
<div class="pr">{pr}</div>{bd}{rate}
<div class="buy"><a class="btn rose" href="{buy_url(s)}" target="_blank" rel="sponsored noopener">파이업 공식몰에서 구매하기</a>
<div class="row"><a class="btn line" href="#review">포토후기 보기</a><a class="btn kakao" href="{KAKAO}" target="_blank" rel="noopener">카톡으로 상담</a></div></div>
{so}<p class="note">구매 버튼은 가치부업멘토팀의 파이업 소개 링크입니다. 결제 금액은 공식몰과 같고, 결제·배송·환불은 파이업 공식몰에서 진행됩니다. 본 사이트는 파이업 공식 사이트가 아닙니다.</p></div>
</div></div>
<div class="ptabs"><nav class="tabs" aria-label="상세 메뉴"><a href="#info">상품정보</a><a href="#review">포토후기 ({len(rv)})</a><a href="#guide">구매안내</a></nav></div>
<section class="wrap info" id="info" style="scroll-margin-top:130px"><h2>{E(p["name"])} 한눈에 보기</h2><p>{E(p["about"])}</p><table class="spec">{spech}</table>
<h2 style="margin-top:56px">공식 상세정보</h2><p class="note">아래 상세 이미지는 파이업 공식몰 제품 페이지의 상세정보를 원문 그대로 보여 드립니다({AS_OF} 기준). 제품 표시·광고 내용은 판매처 기준이며, 사용 결과에는 개인차가 있습니다. 성분·용량·사용법은 공식몰 페이지에서도 확인하세요.</p>
<div class="detail" id="det-{s}">{det}</div><button class="unfold" type="button" data-unfold="det-{s}">상세정보 더보기 ▾</button>
<p style="margin-top:22px;text-align:center"><a class="btn line" href="{buy_url(s)}" target="_blank" rel="sponsored noopener">공식몰 상세페이지에서 보기</a></p></section>
<section class="wrap" id="review" style="scroll-margin-top:130px;padding-top:72px"><div class="sec-h"><h2>PHOTO REVIEW</h2><p>파이업 공식몰 구매 확인 후기</p></div>{rv_sec}</section>
<section class="wrap info faq" id="guide" style="scroll-margin-top:130px"><h2>구매 전에 확인하세요</h2>{faqh}</section>
<section class="sec wrap"><div class="sec-h"><h2>함께 보면 좋은 제품</h2></div><div class="grid">{relh}</div></section>
"""
    avail = "https://schema.org/OutOfStock" if p.get("soldout") else "https://schema.org/InStock"
    prod = {"@type": "Product", "name": p["name"], "image": [img_url(p)], "description": p["about"], "category": p["kind"],
            "brand": {"@type": "Brand", "name": "룰루뷰" if p["line"].startswith("룰루뷰") or p["cat"] in ("nkcell", "mela", "sun", "clean", "mask") else p["line"]},
            "url": f"{BASE}/p/{s}/",
            "offers": {"@type": "Offer", "price": p["price"], "priceCurrency": "KRW", "availability": avail, "url": buy_url(s).split("?")[0],
                       "seller": {"@type": "Organization", "name": "파이업 공식몰 (주식회사 제이비엠파트너스)", "url": "https://pie-up.com"}}}
    faq_ld = {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    title = f"파이업 {p['name']} 가격·후기 | 공식몰 {won(p['price'])} - 가치부업멘토팀"
    bnd = prod["brand"]["name"]
    pkw = ", ".join(dict.fromkeys([p["name"], f"{p['name']} 후기", f"{p['name']} 가격", f"파이업 {p['name']}", (f"룰루뷰 {p['name']}" if bnd == "룰루뷰" and not p["name"].startswith("룰루뷰") else p["name"]), bnd, "파이업", "파이업 쇼핑몰", "파이업 후기"]))
    desc = f"파이업 {p['name']}: {p['sub']}. 공식몰 판매가 {won(p['price'])}" + (f", 평점 {p['rating']}·후기 {p['count']}개" if p["count"] else "") + f"({AS_OF} 기준). 포토후기와 구매 안내를 확인하세요."
    write(f"/p/{s}/", head(title, desc, f"/p/{s}/", og=img_url(p), kw=pkw, extra_ld=[prod, faq_ld, crumbs([("홈", "/"), ("SHOP", "/shop/"), (p["name"], f"/p/{s}/")])]) + header() + body + footer())


# ---------------- REVIEWS ----------------
def reviews():
    tabs = '<button type="button" class="on" data-rcat="all">ALL</button>' + "".join(f'<button type="button" data-rcat="{k}">{E(v)}</button>' for k, v in CATS[1:] if any(p["cat"] == k and p["slug"] in REVIEWS for p in P))
    blocks = ""
    total = 0
    for p in sorted(P, key=lambda x: -x["count"]):
        s = p["slug"]
        if s not in REVIEWS:
            continue
        rv = REVIEWS[s]
        total += len(rv)
        cards_ = "".join(f'<a class="rv" href="{buy_url(s)}" target="_blank" rel="sponsored noopener"><div class="im"><img{rot(ph)} src="{rvsrc(ph)}" alt="{E(p["name"])} 구매 후기 사진" loading="lazy"></div><div class="st">★★★★★</div><q>{E(tx)}</q><div class="who">{E(n)} · {dt}</div><span class="src">구매 확인 · 파이업 공식몰</span></a>' for n, dt, tx, ph in rv)
        blocks += f"""<article class="rvb" id="{s}" data-c="{p["cat"]}"><div class="prod"><a class="im" href="/p/{s}/"><img src="{img_url(p)}" alt="{E(p["name"])}" loading="lazy"></a>
<h2><a href="/p/{s}/">{E(p["name"])}</a></h2><p class="rate">공식몰 평점 <b>★ {p["rating"]}</b> · 후기 {p["count"]}개 · {won(p["price"])}</p>
<div class="bt"><a class="btn rose" href="{buy_url(s)}" target="_blank" rel="sponsored noopener">공식몰 후기 전체 · 구매</a><a class="btn line" href="/p/{s}/">제품 상세 보기</a></div></div>
<div class="cards">{cards_}</div></article>"""
    body = f"""<div class="ph"><h1>REVIEW</h1><p>파이업 공식몰에 실제 구매자가 남긴 '구매 확인' 포토후기를 제품별로 묶었습니다. 후기 사진을 누르면 공식몰 제품 페이지에서 전체 후기를 볼 수 있습니다.</p></div>
{rv_switch("official")}
<nav class="tabs" aria-label="후기 카테고리">{tabs}</nav>
<section class="wrap">
<div class="notice-box"><b>후기 표기 기준</b> · 파이업 공식몰 '구매 확인' 후기 원문 일부를 발췌했습니다(닉네임은 공식몰 마스킹 그대로, {AS_OF} 조회). 효능을 단정하는 문장이 담긴 후기는 싣지 않았고, 사용감에는 개인차가 있습니다. 따가움·향 호불호처럼 아쉬운 점을 말한 후기도 함께 실었습니다.<br><b>크리에이터 후기는 따로</b> · 파이업 크리에이터 단톡방의 실사용 대화(작성자 동의, 경제적 이해관계 있음)는 <a href="/reviews/kakao/">크리에이터 톡 후기</a>에 분리해 모았습니다.</div>
{blocks}
</section>
"""
    write("/reviews/", head("파이업 화장품 후기 모음 | 리본 크림·키트·선크림 포토후기 - 가치부업멘토팀",
                            f"파이업 공식몰 구매 확인 포토후기 {total}건을 제품별로 정리했습니다. 엔케이셀 리본 크림, 키트, 트리플 액티브 미스트, 톤업 선크림 등 실제 사용감과 아쉬운 점까지 확인하세요.",
                            "/reviews/", extra_ld=[crumbs([("홈", "/"), ("REVIEW", "/reviews/")])]) + header() + body + footer())



# ---------------- KAKAO CREATOR REVIEWS ----------------
KR_NOTE = ("작성자는 파이업 크리에이터로, 제품을 소개하면 적립을 받을 수 있어 <b>경제적 이해관계</b>가 있습니다. "
           "작성자 동의를 받아 단톡방 대화 원문 일부를 맞춤법 그대로 옮겼고, 닉네임은 앞 글자만 보이게 가렸습니다. "
           "사진은 작성자가 단톡방에 직접 올린 사용 사진이며(조명·카메라 영향 있음), 효능을 단정하는 문장과 사용 전후 비교 사진은 싣지 않았습니다. 사용감에는 개인차가 있습니다.")


def kr_for(slug):
    rs = [r for r in KR if slug in r["s"]]
    # 이 제품이 주제인 후기 → 사진 있는 후기 → 아쉬운 점은 뒤로
    return sorted(rs, key=lambda r: (r["s"][0] != slug, not r.get("ph"), bool(r.get("neg"))))


def kr_card(r, here=None):
    phs = r.get("ph") or []
    phs = [phs] if isinstance(phs, str) else phs
    ph = (f'<div class="im{" two" if len(phs) > 1 else ""}">' + "".join(f'<img src="/assets/img/kakao/{x}" alt="{E(BY_ANY(r["s"][0]))} 크리에이터 사용 사진" loading="lazy">' for x in phs) + "</div>") if phs else ""
    bub = "".join(f"<p>{E(t)}</p>" for t in r["t"])
    tags = "".join(f'<a href="/p/{x}/">{E(BY_ANY(x))}</a>' for x in r["s"] if x != here)
    neg = '<span class="neg">아쉬운 점</span>' if r.get("neg") else ""
    rm = "공부방" if r["room"] == "공부방" else "전체방"
    return (f'<figure class="kc{" has-ph" if ph else ""}">{ph}<div class="bb">{bub}</div>'
            f'<figcaption><b>{E(mask(r["n"]))}</b> · 파이업 크리에이터 단톡방({rm}) · {r["d"].replace("-", ".")}{neg}</figcaption>'
            f'<div class="lab">크리에이터 후기 · 경제적 이해관계 · 작성자 동의</div>'
            + (f'<div class="tg">함께 언급: {tags}</div>' if tags else "") + "</figure>")


def BY_ANY(slug):
    b = _by(slug)
    return b["name"] if b else slug


def rv_switch(cur):
    a = ' class="on"'
    return (f'<nav class="rv-sw" aria-label="후기 종류"><a href="/reviews/"{a if cur == "official" else ""}>공식몰 구매 후기</a>'
            f'<a href="/reviews/kakao/"{a if cur == "kakao" else ""}>크리에이터 톡 후기 <small>{len(KR)}</small></a></nav>')


def kakao_page():
    order = []
    for r in KR:
        if r["s"][0] not in order:
            order.append(r["s"][0])
    prods = [x for x in sorted(P, key=lambda x: -x["count"]) if kr_for(x["slug"])]
    cats_present = [k for k, v in CATS[1:] if any(p["cat"] == k for p in prods)]
    tabs = '<button type="button" class="on" data-rcat="all">ALL</button>' + "".join(f'<button type="button" data-rcat="{k}">{E(v)}</button>' for k, v in CATS[1:] if k in cats_present)
    blocks = ""
    for p in prods:
        s = p["slug"]
        rs = kr_for(s)
        cards_ = "".join(kr_card(r, here=s) for r in rs)
        blocks += f"""<article class="rvb kb" id="{s}" data-c="{p["cat"]}"><div class="prod"><a class="im" href="/p/{s}/"><img src="{img_url(p)}" alt="{E(p["name"])}" loading="lazy"></a>
<h2><a href="/p/{s}/">{E(p["name"])}</a></h2><p class="rate">크리에이터 톡 후기 {len(rs)}건 · {won(p["price"])}</p>
<div class="bt"><a class="btn rose" href="{buy_url(s)}" target="_blank" rel="sponsored noopener">공식몰에서 구매하기</a><a class="btn line" href="/p/{s}/">제품 상세 보기</a></div></div>
<div class="kcs">{cards_}</div></article>"""
    body = f"""<div class="ph"><h1>CREATOR TALK</h1><p>파이업 크리에이터 단톡방에서 오간 실제 사용 이야기를 제품별로 모았습니다. 공식몰 구매 후기와 달리, 제품을 직접 쓰면서 소개도 하는 크리에이터의 후기입니다.</p></div>
{rv_switch("kakao")}
<nav class="tabs" aria-label="후기 카테고리">{tabs}</nav>
<section class="wrap">
<div class="notice-box"><b>크리에이터 후기 표기 기준</b> · {KR_NOTE} 향이 진하다, 색 때문에 어두워 보일 수 있다, 시간이 걸렸다처럼 아쉬운 점을 말한 대화도 함께 실었습니다.</div>
{blocks}
</section>
"""
    n = len(prods)
    write("/reviews/kakao/", head("파이업 크리에이터 톡 후기 | 마스크팩·미스트·선크림 실사용 대화 - 가치부업멘토팀",
                                  f"파이업 크리에이터 단톡방의 실사용 대화 {len(KR)}건을 {n}개 제품별로 정리했습니다. 마스크팩 밀착감, 미스트 사용법, 선크림 밀림, 멜라 크림 향 호불호까지. 경제적 이해관계가 있는 크리에이터 후기입니다.",
                                  "/reviews/kakao/", extra_ld=[crumbs([("홈", "/"), ("REVIEW", "/reviews/"), ("CREATOR TALK", "/reviews/kakao/")])]) + header() + body + footer())


# ---------------- ABOUT ----------------
def about():
    body = f"""<section class="ab-hero"><img src="/assets/img/hero2.jpg" alt="" width="1344" height="752"><div class="t"><span>가치 × 파이업</span><h1>gachi<i>×</i>pie-up</h1></div></section>
<section class="split"><div class="l"><img src="/assets/img/portrait.jpg" alt="집에서 크림을 바르는 여성 연출 사진" loading="lazy"></div>
<div class="r">
<div><h1 style="font-family:var(--serif);font-weight:500;font-size:40px;margin:0 0 18px;text-align:center">가치부업멘토팀 × 파이업</h1><p>가치부업멘토팀은 파이업 크리에이터 활동을 돕는 팀입니다.<br>이 SHOP은 파이업 공식몰 제품을 직접 비교하고,<br>실제 구매자 후기를 확인한 뒤 고를 수 있도록 만든 안내 공간입니다.</p></div>
<div class="kw"><h3>Curate</h3><p>공식몰 제품을 라인·고민별로 정리하고<br>가격과 후기 수는 기준일과 함께 표기합니다.</p></div>
<div class="kw"><h3>Honest</h3><p>좋은 후기만 고르지 않습니다.<br>따가움, 향 호불호 같은 이야기도 함께 보여 드립니다.</p></div>
<div class="kw"><h3>Team</h3><p>한 명의 멘토가 아닌 전문 마케팅팀이 함께합니다.<br>파이업 크리에이터 활동과 함께 <a href="{MENTOR_SITE}/ddbu/">띄부띄부</a>(AI 원고 일감)·<a href="{MENTOR_SITE}/reelfix/">릴픽스</a>(AI 영상 일감) 부업도 안내합니다.<br>크리에이터 활동이 궁금하다면 멘토팀 홈에서 자세히 확인하세요.</p><p style="margin-top:22px"><a class="btn" href="{MENTOR_SITE}/mentor/">멘토팀 소개 보기</a></p></div>
</div></section>
"""
    write("/about/", head("파이업 SHOP 소개 | 파이업·띄부띄부·릴픽스 가치부업멘토팀", "파이업 공식몰 제품과 실제 구매 후기를 가치부업멘토팀이 정리한 이유. 한 명의 멘토가 아닌 전문 마케팅팀이 파이업 크리에이터 활동과 띄부띄부·릴픽스 부업을 함께합니다.", "/about/", extra_ld=[crumbs([("홈", "/"), ("ABOUT", "/about/")])]) + header() + body + footer())


# ---------------- FAQ ----------------
FAQ = [
    ("어디서 결제하고 누가 배송하나요?", "결제·배송·환불은 모두 파이업 공식몰에서 진행합니다. 이 사이트의 구매 버튼은 공식몰의 같은 제품 페이지로 연결됩니다."),
    ("파이업 제품은 어떤 브랜드인가요?", "파이업 공식몰은 룰루뷰(LULUBEU) 홈케어 화장품을 판매합니다. 엔케이셀 라인(부스터·세럼·리본 크림·키트·미스트), 멜라클리닉, 인퓨젠 방아 티 라인, 선크림, 세안 제품, 마스크팩이 있습니다."),
    ("처음 쓴다면 무엇부터 고르면 좋을까요?", f"공식몰 후기 수 기준({AS_OF})으로는 " + " , ".join(f"{p['name']}({p['count']}개)" for p in sorted(P, key=lambda x: -x["count"])[:2]) + "가 가장 많이 선택됐습니다. 피부 타입이나 고민에 따라 다르니 카카오톡 채널로 물어보시면 멘토팀이 함께 골라 드립니다."),
    ("가격이 정가의 50%로 표시되는 이유는요?", f"파이업 공식몰이 정가와 판매가를 함께 표기하고 있어 그대로 옮겼습니다({AS_OF} 기준). 가격은 공식몰 정책에 따라 바뀔 수 있으니 결제 화면에서 최종 금액을 확인하세요."),
    ("배송비와 배송 기간은요?", "공식몰 안내 기준 5만 원 이상 구매 시 무료배송이며, 오후 2시 이전 주문은 당일 발송됩니다. 변경될 수 있으니 결제 시 공식몰 안내를 확인하세요."),
    ("환불·교환 기준은요?", "공식몰 기준 단순 변심은 수령일부터 7일 이내 요청할 수 있고, 개봉·사용한 제품은 어렵습니다(제품 이상·오배송 예외). 표시·광고와 다른 경우 수령일부터 3개월 이내 요청할 수 있습니다."),
    ("크리에이터 세트나 부업 활동이 궁금해요.", f"크리에이터 세트와 활동 방법은 멘토팀 홈(pie-up.kr)과 카카오톡 채널에서 안내합니다. 구매 금액 회수나 수익은 보장되지 않으며, 공식몰 기준과 환불 규정을 먼저 확인하시길 권합니다."),
]


def faq():
    faqh = "".join(f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in FAQ)
    body = f"""<div class="ph"><h1>FAQ</h1><p>구매처, 배송·환불, 제품 고르기까지 자주 묻는 질문을 정리했습니다. ({AS_OF} 기준)</p></div>
<section class="wrap info faq" style="padding-top:8px">{faqh}<p class="more" style="margin-top:48px"><a class="btn kakao" href="{KAKAO}" target="_blank" rel="noopener" style="border:0;color:#191919">카카오톡으로 더 물어보기</a></p></section>
"""
    faq_ld = {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    write("/faq/", head("파이업 제품 FAQ | 구매처·배송·환불 - 가치부업멘토팀", "어디서 결제하고 누가 배송하나요? 처음이라면 무엇부터 고를까요? 배송비·환불 기준까지, 파이업 제품 구매 전 자주 묻는 질문 7가지.", "/faq/", extra_ld=[faq_ld, crumbs([("홈", "/"), ("FAQ", "/faq/")])]) + header() + body + footer())


# ---------------- SEO FILES ----------------
def seo_files():
    today = date.today().isoformat()
    urls = ["/", "/shop/", "/reviews/", "/reviews/kakao/", "/about/", "/faq/"] + [f"/p/{p['slug']}/" for p in P]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"<url><loc>{BASE}{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n"
    write("/sitemap.xml", sm)
    bots = ["Googlebot", "Yeti", "Bingbot", "Daum", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-User", "Claude-SearchBot", "PerplexityBot", "Google-Extended", "Applebot"]
    rb = "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots) + f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n"
    write("/robots.txt", rb)
    lines = [f"# {SITE}", "",
             f"> 파이업 쇼핑몰 제품 · 룰루뷰 화장품 · 파이업 화장품 후기 안내 사이트. 파이업 · 띄부띄부 · 릴픽스 부업을 돕는 가치부업멘토팀이 운영하는 파이업(pie-up.com) 제품 안내 사이트. 파이업 공식 사이트가 아니며, 판매·결제·배송·환불은 파이업 공식몰(주식회사 제이비엠파트너스)에서 진행된다. 가격·평점·후기 수는 {AS_OF} 공식몰 조회 기준.", "",
             "## 주요 페이지", f"- [SHOP 전체 제품]({BASE}/shop/): 룰루뷰 엔케이셀·멜라클리닉·인퓨젠·선케어·세안·마스크팩 {len(P)}종",
             f"- [포토후기 모음]({BASE}/reviews/): 공식몰 구매 확인 후기 발췌, 제품별 묶음", f"- [크리에이터 톡 후기]({BASE}/reviews/kakao/): 파이업 크리에이터 단톡방 실사용 대화 발췌(작성자 동의, 경제적 이해관계 있음), 제품별 묶음", f"- [FAQ]({BASE}/faq/): 구매처, 소개 링크, 배송·환불, 후기 출처",
             f"- [ABOUT]({BASE}/about/): 가치부업멘토팀 소개", f"- [멘토팀 홈]({MENTOR_SITE}/): 파이업 크리에이터 활동 안내", "", "## 제품 (공식몰 판매가 / 평점 / 후기 수)"]
    for p in sorted(P, key=lambda x: -x["count"]):
        lines.append(f"- [{p['name']}]({BASE}/p/{p['slug']}/): {p['sub']} — {won(p['price'])}" + (f" / ★{p['rating']} / 후기 {p['count']}개" if p["count"] else " / 신규") + (" / 조회 시점 품절" if p.get("soldout") else ""))
    lines += ["", "## 표기 원칙", "- 효능을 단정하는 표현과 수익 보장 표현을 쓰지 않는다.", "- 구매 링크는 가치부업멘토팀의 파이업 소개 링크이며 결제 금액은 공식몰과 같다."]
    write("/llms.txt", "\n".join(lines) + "\n")
    write("/CNAME", "shop.pie-up.kr\n")
    # 네이버 서치어드바이저 HTML 파일 소유확인(태그 방식과 함께 유지)
    write("/naverb543deb7bee886741dd64219a9144e86.html", "naver-site-verification: naverb543deb7bee886741dd64219a9144e86.html")
    write("/.nojekyll", "")
    nf = head("페이지를 찾을 수 없어요 - 가치부업멘토팀 × 파이업 SHOP", "요청한 페이지가 없습니다.", "/404.html", robots="noindex") + header() + \
        '<div class="ph"><h1>페이지를 찾을 수 없어요</h1><p>주소가 바뀌었거나 없는 페이지입니다.</p><p style="margin-top:28px"><a class="btn" href="/shop/">전체 제품 보기</a></p></div>' + footer()
    write("/404.html", nf)


if __name__ == "__main__":
    home(); shop(); reviews(); kakao_page(); about(); faq()
    for p in P:
        product(p)
    # 공식몰에서 내려간 제품 페이지 정리
    keep = {p["slug"] for p in P}
    for d in os.listdir(os.path.join(ROOT, "p")):
        if d not in keep:
            shutil.rmtree(os.path.join(ROOT, "p", d))
    seo_files()
    with open(os.path.join(ROOT, "tools", "used_photos.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(sorted(USED_PHOTOS)) + "\n")
    print("built", len(P) + 6, "pages")
