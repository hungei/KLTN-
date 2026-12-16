import asyncio
import html
import json
import re
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from app.api.routes.auth import require_admin

router = APIRouter()

SEED_PATH = Path(__file__).resolve().parent.parent.parent / "services" / "gearvn_news_seed.json"
_LAST_AUTO_SYNC_TS: float = 0.0
_AUTO_SYNC_RUNNING: bool = False
_AUTO_SYNC_INTERVAL_SEC: float = 1800.0  # Tự động kiểm tra bài mới mỗi 30 phút (không chặn request)

CAT_LABELS = {
    "cong-nghe": "Tin Công Nghệ",
    "danh-gia-tu-van": "Đánh Giá & Tư Vấn",
    "thu-thuat-giai-dap": "Thủ Thuật & Giải Đáp",
    "tin-tuc": "Tin Tức ICT",
    "game-hay": "Game & Cấu Hình",
    "tin-game": "Tin Game",
    "review": "Review Phần Cứng",
    "khuyen-mai": "Khuyến Mãi",
}

_CACHE: List[dict] = []


def _strip_tags(s: str) -> str:
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def _parse_full_article_html(ahtml: str, url: str, cat_slug: str) -> Optional[dict]:
    """
    Trích xuất ĐẦY ĐỦ toàn bộ nội dung bài viết (Tiêu đề H2/H3, Đoạn văn, Danh sách bullet,
    Bảng thông số so sánh Table và Hình ảnh minh họa inline) theo đúng thứ tự bài viết gốc.
    Loại bỏ hoàn toàn các bài viết rỗng/stub 1 dòng hoặc trang chủ bị lẫn.
    """
    og_title = re.search(r'property="og:title"\s+content="([^"]+)"', ahtml)
    og_img = re.search(r'property="og:image"\s+content="([^"]+)"', ahtml)
    og_desc = re.search(r'property="og:description"\s+content="([^"]+)"', ahtml)
    pub_m = re.search(r'property="article:published_time"\s+content="([^"]+)"', ahtml) or re.search(
        r'"datePublished"\s*:\s*"([^"]+)"', ahtml
    )
    auth_m = re.search(r'"author"\s*:\s*\{\s*"@type"\s*:\s*"Person"\s*,\s*"name"\s*:\s*"([^"]+)"', ahtml)

    title = html.unescape((og_title.group(1) if og_title else "").strip())
    if not title or "Thiết bị Gaming" in title or "Tất cả bài viết" in title or len(title) < 18:
        return None

    image = html.unescape((og_img.group(1) if og_img else "").strip())
    if image.startswith("//"):
        image = "https:" + image
    elif image.startswith("http://"):
        image = image.replace("http://", "https://", 1)
    excerpt = html.unescape((og_desc.group(1) if og_desc else "").strip())
    published_at = (pub_m.group(1) if pub_m else datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")).strip()
    author = html.unescape((auth_m.group(1) if auth_m else "Ban Biên Tập AI BUILD").strip())
    if "gearvn" in author.lower():
        author = "Ban Biên Tập AI BUILD"

    body_html = ahtml
    for pat in [
        r'<div[^>]+class="[^"]*(?:article-content|blog-content|article-body|box-article-detail|content-detail|rte)[^"]*"[^>]*>([\s\S]*?)(?:<div[^>]+class="[^"]*(?:article-tags|article-related|related-posts|blog-related|author-box)|</article>)',
        r"<article[^>]*>([\s\S]*?)</article>",
    ]:
        m = re.search(pat, ahtml, re.I)
        if m and len(m.group(1)) > 800:
            body_html = m.group(1)
            break

    body_html = re.sub(
        r"<(script|style|noscript|iframe|svg|form|nav|footer|header)[^>]*>[\s\S]*?</\1>",
        "",
        body_html,
        flags=re.I,
    )

    sections = []
    gallery = [image] if image else []
    token_re = re.compile(
        r'(<h2[^>]*>[\s\S]*?</h2>|<h3[^>]*>[\s\S]*?</h3>|<h4[^>]*>[\s\S]*?</h4>|<table[^>]*>[\s\S]*?</table>|<ul[^>]*>[\s\S]*?</ul>|<ol[^>]*>[\s\S]*?</ol>|<figure[^>]*>[\s\S]*?</figure>|<p[^>]*>[\s\S]*?</p>)',
        re.I,
    )
    seen_texts = set()
    noise_phrases = (
        "đăng ký nhận bản tin",
        "hệ thống showroom",
        "tổng đài hỗ trợ",
        "chính sách bảo mật",
        "bản quyền thuộc về",
        "kết nối với chúng tôi",
        "phương thức thanh toán",
        "danh mục sản phẩm",
    )

    for m in token_re.finditer(body_html):
        block = m.group(1)
        low = block.lower()
        if low.startswith("<h2"):
            t = _strip_tags(block)
            if t and len(t) > 3 and t not in seen_texts and not any(np in t.lower() for np in noise_phrases):
                if t.lower() in ("bài viết liên quan", "tin tức liên quan", "bình luận", "sản phẩm liên quan"):
                    break
                seen_texts.add(t)
                sections.append({"type": "h2", "text": t})
        elif low.startswith("<h3") or low.startswith("<h4"):
            t = _strip_tags(block)
            if t and len(t) > 3 and t not in seen_texts and not any(np in t.lower() for np in noise_phrases):
                seen_texts.add(t)
                sections.append({"type": "h3", "text": t})
        elif low.startswith("<table"):
            rows = []
            for tr in re.findall(r"<tr[^>]*>([\s\S]*?)</tr>", block, re.I):
                cells = [_strip_tags(c) for c in re.findall(r"<t[hd][^>]*>([\s\S]*?)</t[hd]>", tr, re.I)]
                if any(cells):
                    rows.append(cells)
            if len(rows) >= 2:
                sections.append({"type": "table", "rows": rows})
        elif low.startswith("<ul") or low.startswith("<ol"):
            items = [_strip_tags(li) for li in re.findall(r"<li[^>]*>([\s\S]*?)</li>", block, re.I)]
            items = [
                it
                for it in items
                if 15 <= len(it) <= 600
                and not it.lower().startswith("xem thêm")
                and not any(np in it.lower() for np in noise_phrases)
            ]
            if items and len(items) <= 15:
                key = " | ".join(items[:2])
                if key not in seen_texts:
                    seen_texts.add(key)
                    sections.append({"type": "list", "items": items})
        elif low.startswith("<figure") or low.startswith("<p"):
            for img_m in re.finditer(r'<img[^>]+(?:data-src|src)="([^"]+)"[^>]*>', block, re.I):
                src = html.unescape(img_m.group(1).strip())
                if src.startswith("//"):
                    src = "https:" + src
                elif src.startswith("http://"):
                    src = src.replace("http://", "https://", 1)
                if src.startswith("https://") and not any(
                    x in src.lower() for x in ("icon", "logo", "avatar", "svg", "badge", "payment", "footer")
                ):
                    if src not in gallery:
                        gallery.append(src)
                    cap_m = re.search(r"<figcaption[^>]*>([\s\S]*?)</figcaption>", block, re.I) or re.search(
                        r'alt="([^"]+)"', block, re.I
                    )
                    cap = _strip_tags(cap_m.group(1)) if cap_m else ""
                    if not sections or sections[-1].get("src") != src:
                        sections.append({"type": "img", "src": src, "caption": cap})
            t = _strip_tags(block)
            if t and len(t) >= 25 and t not in seen_texts and not any(np in t.lower() for np in noise_phrases):
                seen_texts.add(t)
                sections.append({"type": "p", "text": t})

    text_sections = [s for s in sections if s["type"] in ("p", "h2", "h3", "list", "table")]
    if len(text_sections) < 4:
        return None

    word_count = sum(len(str(s.get("text") or " ".join(s.get("items", []))).split()) for s in text_sections)
    read_mins = max(4, min(15, round(word_count / 180)))
    slug = url.rstrip("/").split("/")[-1]

    return {
        "slug": slug,
        "title": title,
        "excerpt": excerpt or next((s["text"] for s in sections if s["type"] == "p"), title),
        "category": cat_slug if cat_slug in CAT_LABELS else "cong-nghe",
        "categoryLabel": CAT_LABELS.get(cat_slug, "Tin Công Nghệ"),
        "image": image or (gallery[0] if gallery else ""),
        "gallery": gallery[:10],
        "author": author,
        "publishedAt": published_at,
        "readTime": f"{read_mins} phút đọc",
        "sourceUrl": url,
        "sourceName": "AI BUILD Tech News",
        "sections": sections,
    }


def _load_seed() -> List[dict]:
    global _CACHE
    if _CACHE:
        return _CACHE
    if SEED_PATH.exists():
        try:
            raw = json.loads(SEED_PATH.read_text(encoding="utf-8"))
            clean_list = []
            seen_slugs = set()
            seen_titles = set()
            for a in raw:
                slug = a.get("slug")
                title = html.unescape(a.get("title") or "")
                secs = a.get("sections") or []
                if (
                    not slug
                    or slug in seen_slugs
                    or title in seen_titles
                    or "Thiết bị Gaming" in title
                    or len(secs) < 3
                ):
                    continue
                seen_slugs.add(slug)
                seen_titles.add(title)
                a["title"] = title
                a["excerpt"] = html.unescape(a.get("excerpt") or "")
                clean_list.append(a)
            _CACHE = clean_list
            return _CACHE
        except Exception:
            pass
    return []


def _sync_latest_news_sync(max_new: int = 6) -> int:
    """Kéo bài viết mới nhất từ nguồn tin công nghệ (chạy trong thread nền, không chặn FastAPI)."""
    global _CACHE, _LAST_AUTO_SYNC_TS, _AUTO_SYNC_RUNNING
    if _AUTO_SYNC_RUNNING:
        return 0
    _AUTO_SYNC_RUNNING = True
    _LAST_AUTO_SYNC_TS = time.time()
    added = 0
    try:
        items = list(_load_seed())
        existing_slugs = {a.get("slug") for a in items}
        existing_titles = {a.get("title") for a in items}
        req = urllib.request.Request(
            "https://gearvn.com/blogs/all",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            idx_html = resp.read().decode("utf-8", errors="ignore")
        matches = re.findall(r'href="(/blogs/([a-z0-9\-]+)/([a-z0-9\-]+))"', idx_html, re.I)
        candidates = []
        for full_path, cat_slug, slug in matches:
            if cat_slug in ("all", "author") or slug in ("tagged", "all") or len(slug) < 8:
                continue
            if slug not in existing_slugs:
                existing_slugs.add(slug)
                candidates.append((f"https://gearvn.com{full_path}", cat_slug, slug))

        for url, cat_slug, slug in candidates[:max_new]:
            try:
                art_req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                )
                with urllib.request.urlopen(art_req, timeout=8) as aresp:
                    ahtml = aresp.read().decode("utf-8", errors="ignore")
                parsed = _parse_full_article_html(ahtml, url, cat_slug)
                if parsed and parsed["title"] not in existing_titles:
                    existing_titles.add(parsed["title"])
                    parsed["id"] = len(items) + 1
                    items.insert(0, parsed)
                    added += 1
            except Exception:
                continue

        # Luôn sắp xếp mới nhất lên đầu ngay cả khi không có bài mới
        items.sort(key=lambda x: str(x.get("publishedAt") or ""), reverse=True)
        _CACHE = items
        if added > 0:
            try:
                SEED_PATH.write_text(json.dumps(_CACHE, ensure_ascii=False, indent=2), encoding="utf-8")
            except Exception:
                pass
    except Exception:
        pass
    finally:
        _AUTO_SYNC_RUNNING = False
    return added


@router.get("")
@router.get("/")
async def list_news(
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=40, ge=1, le=120),
):
    """Lấy danh sách đầy đủ bài viết tin tức công nghệ (tự động đồng bộ bài mới mỗi 30 phút dưới nền)."""
    if (time.time() - _LAST_AUTO_SYNC_TS) > _AUTO_SYNC_INTERVAL_SEC and not _AUTO_SYNC_RUNNING:
        asyncio.create_task(asyncio.to_thread(_sync_latest_news_sync, 6))

    items = _load_seed()
    items = sorted(items, key=lambda x: str(x.get("publishedAt") or ""), reverse=True)
    if category and category != "all":
        items = [a for a in items if a.get("category") == category]
    if q:
        term = q.lower().strip()
        items = [
            a
            for a in items
            if term in (a.get("title") or "").lower()
            or term in (a.get("excerpt") or "").lower()
            or term in (a.get("categoryLabel") or "").lower()
        ]
    return {
        "total": len(items),
        "items": items[:limit],
    }


@router.post("/sync")
async def sync_from_gearvn(_admin=Depends(require_admin)):
    """Đồng bộ thủ công ngay lập tức các bài viết mới nhất."""
    added = await asyncio.to_thread(_sync_latest_news_sync, 8)
    return {
        "added": added,
        "total": len(_CACHE),
        "items": _CACHE,
    }


@router.get("/{slug}")
async def get_news_detail(slug: str):
    items = _load_seed()
    for a in items:
        if a.get("slug") == slug or str(a.get("id")) == slug:
            return a
    raise HTTPException(status_code=404, detail="Không tìm thấy bài viết tin tức")
