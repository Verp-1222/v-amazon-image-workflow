#!/usr/bin/env python3
"""Download discovered Amazon A+ assets and build a shareable ZIP package."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import mimetypes
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

FIELDS = ["asin", "product_title", "product_url", "asset_type", "image_group", "section", "module", "page_order", "source_image_url", "resolved_image_url", "downloaded_filename", "relative_path", "width", "height", "status", "note"]
UA = "Mozilla/5.0 (compatible; AplusAssetPackager/1.0)"

def write_preview(root: Path, rows: list[dict], archive: Path) -> None:
    """Create a portable local preview page for the extracted image library."""
    preview_rows = [{
        "asin": row["asin"], "section": row["section"], "module": row["module"],
        "order": row["page_order"], "status": row["status"], "size": " × ".join(filter(None, [row["width"], row["height"]])),
        "path": f"{row['asin']}/{row['downloaded_filename']}" if row["downloaded_filename"] else "",
        "source": row["source_image_url"], "note": row["note"],
    } for row in rows]
    data = json.dumps(preview_rows, ensure_ascii=False).replace("</", "<\\/")
    zip_href = "../" + urllib.parse.quote(archive.name)
    page = f"""<!doctype html>
<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Amazon A+ Image Library</title>
<style>body{{margin:0;background:#f6f7f9;color:#172033;font:14px Arial,sans-serif}}header{{position:sticky;top:0;background:#fff;padding:18px 5%;box-shadow:0 1px 6px #0002;z-index:1}}h1{{margin:0 0 12px;font-size:22px}}.controls{{display:flex;gap:8px;flex-wrap:wrap}}input,select,a.button{{border:1px solid #c8ced8;border-radius:6px;padding:8px;background:#fff;color:#172033;text-decoration:none}}a.button{{background:#1f5eff;color:#fff;border:0}}main{{padding:22px 5%}}#count{{margin:0 0 14px;color:#5d6675}}#grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}}.card{{background:#fff;border:1px solid #e1e5ea;border-radius:8px;overflow:hidden}}.image{{height:155px;background:#edf0f4;display:grid;place-items:center}}img{{width:100%;height:100%;object-fit:contain}}.meta{{padding:10px;line-height:1.45}}.meta b{{display:block;font-size:13px}}.muted{{color:#667085;font-size:12px}}.failed{{padding:18px;color:#8b1e1e}}</style></head>
<body><header><h1>Amazon A+ Image Library</h1><div class=\"controls\"><input id=\"search\" placeholder=\"Search ASIN or module\"><select id=\"section\"><option value=\"\">All sections</option></select><select id=\"status\"><option value=\"\">All statuses</option></select><a class=\"button\" href=\"{html.escape(zip_href, quote=True)}\" download>Download full ZIP</a></div></header><main><p id=\"count\"></p><div id=\"grid\"></div></main>
<script>const rows={data};const $=id=>document.getElementById(id);function fill(id,values){{for(const v of [...new Set(values)].filter(Boolean).sort())$(id).insertAdjacentHTML('beforeend',`<option>${{v}}</option>`);}}fill('section',rows.map(r=>r.section));fill('status',rows.map(r=>r.status));function esc(v){{const e=document.createElement('span');e.textContent=v||'';return e.innerHTML;}}function render(){{const q=$('search').value.toLowerCase(),sec=$('section').value,stat=$('status').value;const shown=rows.filter(r=>(!q||`${{r.asin}} ${{r.module}}`.toLowerCase().includes(q))&&(!sec||r.section===sec)&&(!stat||r.status===stat));$('count').textContent=`Showing ${{shown.length}} of ${{rows.length}} assets`;$('grid').innerHTML=shown.map(r=>`<article class=\"card\"><div class=\"image\">${{r.path?`<a href=\"${{esc(r.path)}}\" target=\"_blank\"><img src=\"${{esc(r.path)}}\" loading=\"lazy\"></a>`:`<span class=\"failed\">${{esc(r.status)}}<br>${{esc(r.note)}}</span>`}}</div><div class=\"meta\"><b>${{esc(r.asin)}} · #${{esc(r.order)}}</b><div>${{esc(r.section)}} · ${{esc(r.module)}}</div><div class=\"muted\">${{esc(r.size)}} · ${{esc(r.status)}}</div></div></article>`).join('');}}['search','section','status'].forEach(id=>$(id).addEventListener('input',render));render();</script></body></html>"""
    (root / "web_preview.html").write_text(page, encoding="utf-8")

def write_preview_v2(root: Path, rows: list[dict], archive: Path) -> None:
    """Create the four-button gallery/downloader requested for final delivery."""
    items = [{
        "asin": row["asin"], "productUrl": row["product_url"], "section": row["section"],
        "module": row["module"], "order": row["page_order"], "status": row["status"],
        "size": " × ".join(filter(None, [row["width"], row["height"]])),
        "path": f"{row['asin']}/{row['downloaded_filename']}" if row["downloaded_filename"] else "",
        "note": row["note"],
    } for row in rows]
    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    page = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Amazon A+ 图片预览与打包器</title><style>body{margin:0;background:#f5f6f8;color:#172033;font:14px Arial,sans-serif}header{position:sticky;top:0;z-index:2;background:#fff;padding:18px 5%;box-shadow:0 1px 6px #0002}h1{margin:0 0 12px;font-size:22px}.controls,.actions{display:flex;gap:8px;flex-wrap:wrap}.actions{margin-top:10px}input,select,a,button{box-sizing:border-box;border:1px solid #ccd2db;border-radius:6px;padding:8px;background:#fff;color:#172033;font:inherit;text-decoration:none;cursor:pointer}.primary{background:#1f5eff;color:#fff;border:0}main{padding:22px 5%}#count{margin:0 0 14px;color:#667085}#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}.card{background:#fff;border:1px solid #e1e5ea;border-radius:8px;overflow:hidden}.image{height:155px;background:#edf0f4;display:grid;place-items:center}.image img{width:100%;height:100%;object-fit:contain}.meta{padding:10px;line-height:1.45}.meta b{display:block}.muted{color:#667085;font-size:12px}.failed{padding:18px;color:#8b1e1e}</style></head><body><header><h1>Amazon A+ 图片预览与打包器</h1><div class="controls"><input id="search" placeholder="搜索 ASIN 或模块"><select id="asin"><option value="">全部 ASIN</option></select><select id="section"><option value="">全部模块</option></select><select id="status"><option value="">全部状态</option></select></div><div class="actions"><a class="primary" href="@@ZIP@@" download>下载全部并打包 ZIP</a><button id="premium">只下载 Premium A+</button><button id="brand">只下载 Brand Story</button><button id="product">打开商品页面</button></div></header><main><p id="count"></p><div id="grid"></div></main><script>const rows=@@DATA@@,byId=id=>document.getElementById(id),esc=v=>{const e=document.createElement('span');e.textContent=v||'';return e.innerHTML};function options(id,values){[...new Set(values)].filter(Boolean).sort().forEach(v=>byId(id).insertAdjacentHTML('beforeend',`<option>${esc(v)}</option>`))}options('asin',rows.map(r=>r.asin));options('section',rows.map(r=>r.section));options('status',rows.map(r=>r.status));function shown(){const q=byId('search').value.toLowerCase(),asin=byId('asin').value,section=byId('section').value,status=byId('status').value;return rows.filter(r=>(!q||`${r.asin} ${r.module}`.toLowerCase().includes(q))&&(!asin||r.asin===asin)&&(!section||r.section===section)&&(!status||r.status===status))}function render(){const list=shown();byId('count').textContent=`显示 ${list.length} / ${rows.length} 张图片`;byId('grid').innerHTML=list.map(r=>`<article class="card"><div class="image">${r.path?`<a href="${esc(r.path)}" target="_blank"><img src="${esc(r.path)}" loading="lazy"></a>`:`<span class="failed">${esc(r.status)}<br>${esc(r.note)}</span>`}</div><div class="meta"><b>${esc(r.asin)} · #${esc(r.order)}</b><div>${esc(r.section)} · ${esc(r.module)}</div><div class="muted">${esc(r.size)} · ${esc(r.status)}</div></div></article>`).join('')}function downloadGroup(term){const list=rows.filter(r=>r.status==='downloaded'&&r.path&&r.section.toLowerCase().includes(term));if(!list.length){alert(`没有可下载的 ${term} 图片`);return}list.forEach((r,i)=>setTimeout(()=>{const a=document.createElement('a');a.href=encodeURI(r.path);a.download=r.path.split('/').pop();document.body.appendChild(a);a.click();a.remove()},i*180))}byId('premium').onclick=()=>downloadGroup('premium');byId('brand').onclick=()=>downloadGroup('brand story');byId('product').onclick=()=>{const asin=byId('asin').value,item=rows.find(r=>(!asin||r.asin===asin)&&r.productUrl);if(item)window.open(item.productUrl,'_blank');else alert('没有可打开的商品页面')};['search','asin','section','status'].forEach(id=>byId(id).addEventListener('input',render));render()</script></body></html>"""
    (root / "web_preview.html").write_text(page.replace("@@DATA@@", data).replace("@@ZIP@@", html.escape("../" + urllib.parse.quote(archive.name), quote=True)), encoding="utf-8")

def write_preview_v3(root: Path, rows: list[dict], archive: Path) -> None:
    """Create the five-button local dashboard for A+ and product gallery assets."""
    items = [{"asin": r["asin"], "productUrl": r["product_url"], "assetType": r["asset_type"], "section": r["section"], "module": r["module"], "order": r["page_order"], "status": r["status"], "size": " × ".join(filter(None, [r["width"], r["height"]])), "path": r["relative_path"], "note": r["note"]} for r in rows]
    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    page = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Amazon 图片预览与打包器</title><style>body{margin:0;background:#f5f6f8;color:#172033;font:14px Arial,sans-serif}header{position:sticky;top:0;z-index:2;background:#fff;padding:18px 5%;box-shadow:0 1px 6px #0002}h1{margin:0 0 12px;font-size:22px}.controls,.actions{display:flex;gap:8px;flex-wrap:wrap}.actions{margin-top:10px}input,select,a,button{box-sizing:border-box;border:1px solid #ccd2db;border-radius:6px;padding:8px;background:#fff;color:#172033;font:inherit;text-decoration:none;cursor:pointer}.primary{background:#1f5eff;color:#fff;border:0}main{padding:22px 5%}#count{margin:0 0 14px;color:#667085}#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}.card{background:#fff;border:1px solid #e1e5ea;border-radius:8px;overflow:hidden}.image{height:155px;background:#edf0f4;display:grid;place-items:center}.image img{width:100%;height:100%;object-fit:contain}.meta{padding:10px;line-height:1.45}.meta b{display:block}.muted{color:#667085;font-size:12px}.failed{padding:18px;color:#8b1e1e}</style></head><body><header><h1>Amazon 图片预览与打包器</h1><div class="controls"><input id="search" placeholder="搜索 ASIN 或模块"><select id="asin"><option value="">全部 ASIN</option></select><select id="section"><option value="">全部模块</option></select><select id="status"><option value="">全部状态</option></select></div><div class="actions"><a class="primary" href="@@ZIP@@" download>下载全部并打包 ZIP</a><button id="premium">只下载 Premium A+</button><button id="brand">只下载 Brand Story</button><button id="mainimage">只下载商品主图</button><button id="product">打开商品页面</button></div></header><main><p id="count"></p><div id="grid"></div></main><script>const rows=@@DATA@@,byId=id=>document.getElementById(id),esc=v=>{const e=document.createElement('span');e.textContent=v||'';return e.innerHTML};function options(id,values){[...new Set(values)].filter(Boolean).sort().forEach(v=>byId(id).insertAdjacentHTML('beforeend',`<option>${esc(v)}</option>`))}options('asin',rows.map(r=>r.asin));options('section',rows.map(r=>r.section));options('status',rows.map(r=>r.status));function shown(){const q=byId('search').value.toLowerCase(),asin=byId('asin').value,section=byId('section').value,status=byId('status').value;return rows.filter(r=>(!q||`${r.asin} ${r.module}`.toLowerCase().includes(q))&&(!asin||r.asin===asin)&&(!section||r.section===section)&&(!status||r.status===status))}function render(){const list=shown();byId('count').textContent=`显示 ${list.length} / ${rows.length} 张图片`;byId('grid').innerHTML=list.map(r=>`<article class="card"><div class="image">${r.path?`<a href="${esc(r.path)}" target="_blank"><img src="${esc(r.path)}" loading="lazy"></a>`:`<span class="failed">${esc(r.status)}<br>${esc(r.note)}</span>`}</div><div class="meta"><b>${esc(r.asin)} · #${esc(r.order)}</b><div>${esc(r.section)} · ${esc(r.module)}</div><div class="muted">${esc(r.size)} · ${esc(r.status)}</div></div></article>`).join('')}function downloadItems(predicate,label){const list=rows.filter(r=>r.status==='downloaded'&&r.path&&predicate(r));if(!list.length){alert(`没有可下载的 ${label} 图片`);return}list.forEach((r,i)=>setTimeout(()=>{const a=document.createElement('a');a.href=encodeURI(r.path);a.download=r.path.split('/').pop();document.body.appendChild(a);a.click();a.remove()},i*180))}byId('premium').onclick=()=>downloadItems(r=>r.section.toLowerCase().includes('premium'),'Premium A+');byId('brand').onclick=()=>downloadItems(r=>r.section.toLowerCase().includes('brand story'),'Brand Story');byId('mainimage').onclick=()=>downloadItems(r=>r.assetType==='product_main_image'||r.section==='商品主图','商品主图');byId('product').onclick=()=>{const asin=byId('asin').value,item=rows.find(r=>(!asin||r.asin===asin)&&r.productUrl);if(item)window.open(item.productUrl,'_blank');else alert('没有可打开的商品页面')};['search','asin','section','status'].forEach(id=>byId(id).addEventListener('input',render));render()</script></body></html>"""
    (root / "web_preview.html").write_text(page.replace("@@DATA@@", data).replace("@@ZIP@@", html.escape("../" + urllib.parse.quote(archive.name), quote=True)), encoding="utf-8")

def candidate_urls(url: str) -> list[str]:
    parsed = urllib.parse.urlsplit(url)
    path = parsed.path
    candidates = []
    if "._" in path:
        candidates.append(urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, path.split("._", 1)[0] + Path(path).suffix, "", "")))
    candidates.append(url)
    return list(dict.fromkeys(candidates))

def image_size(data: bytes) -> tuple[str, str]:
    try:
        from PIL import Image
        from io import BytesIO
        with Image.open(BytesIO(data)) as image:
            return str(image.width), str(image.height)
    except Exception:
        return "", ""

def extension(url: str, content_type: str | None) -> str:
    by_url = Path(urllib.parse.urlsplit(url).path).suffix.lower()
    if by_url in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"}:
        return by_url
    return mimetypes.guess_extension((content_type or "").split(";", 1)[0]) or ".jpg"

def fetch(asset: dict, product: dict, destination: Path, image_group: str) -> dict:
    row = {"asin": product["asin"], "product_title": product.get("title", ""), "product_url": product.get("product_url", ""), "asset_type": asset.get("asset_type", "aplus_image"), "image_group": image_group, "section": asset.get("section", "A+"), "module": asset.get("module", "A+ module"), "page_order": asset.get("order", ""), "source_image_url": asset["image_url"], "resolved_image_url": "", "downloaded_filename": "", "relative_path": "", "width": "", "height": "", "status": "failed", "note": ""}
    last_error = ""
    for url in candidate_urls(asset["image_url"]):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"})
            with urllib.request.urlopen(request, timeout=45) as response:
                data, content_type = response.read(), response.headers.get("Content-Type")
            if not data:
                raise ValueError("empty response")
            name = f"{int(asset.get('order', 0) or 0):03d}_{asset.get('section', 'Aplus').replace(' ', '_')}_{asset.get('module', 'module').replace(' ', '_')}_{hashlib.sha1(data).hexdigest()[:10]}{extension(url, content_type)}"
            name = "".join(c if c.isalnum() or c in "._-" else "_" for c in name)
            target = destination / name
            target.write_bytes(data)
            width, height = image_size(data)
            row.update({"resolved_image_url": url, "downloaded_filename": target.name, "relative_path": f"{image_group}/{product['asin']}/{target.name}", "width": width, "height": height, "status": "downloaded", "note": "original media variant" if url != asset["image_url"] else ""})
            return row
        except (urllib.error.URLError, urllib.error.HTTPError, ValueError, TimeoutError) as exc:
            last_error = str(exc)
    row["note"] = last_error[:500]
    return row

def load_products(path: Path) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    products = payload.get("products", []) if isinstance(payload, dict) else payload
    if not isinstance(products, list) or not products:
        raise ValueError("Manifest must contain a non-empty products list.")
    for product in products:
        if not product.get("asin") or not isinstance(product.get("assets"), list):
            raise ValueError("Every product needs asin and assets fields.")
        for asset in product["assets"]:
            if not asset.get("image_url"):
                raise ValueError(f"An asset for {product['asin']} is missing image_url.")
    return products


# ---- Asset filtering: exclude review photos, customer photos, ads ----
EXCLUDED_SECTION_KEYWORDS = [
    "review", "customer review", "customer reviews", "reviews",
    "user generated", "user-generated", "ugc",
    "customer photo", "customer photos", "buyer show",
    "评论", "评论图", "买家秀", "用户实拍", "晒单",
    "ad", "advertisement", "sponsored", "广告",
    "recommendation", "recommended", "推荐", "相关推荐",
    "also bought", "customers also bought", "customers also viewed",
    "similar products", "compare with similar",
]

EXCLUDED_MODULE_KEYWORDS = [
    "review", "customer review", "user review", "product review",
    "user photo", "customer photo", "buyer photo", "user image",
    "customer image", "review image", "review photo",
    "评论", "评论图", "买家秀", "用户晒图", "晒单图",
    "ad", "advertisement", "sponsored", "promo", "广告",
    "recommendation", "推荐位", "相关推荐", "猜你喜欢",
]

EXCLUDED_URL_PATTERNS = [
    "/review/", "/reviews/", "customer-reviews", "customer_reviews",
    "/ugc/", "user-generated", "user_generated",
    "/customer-photos/", "customer_photos", "customer-photo",
    "/buyer-show/", "buyer_show",
    "/sponsored/", "/ad/", "/advertisement/",
    "review-image", "review_image", "reviewphoto",
    "customer-image", "customer_image",
]


def is_excluded_asset(asset: dict) -> tuple[bool, str]:
    """Check if an asset should be excluded (review photos, buyer shows, ads, etc.).
    Returns (is_excluded, reason)."""
    section = str(asset.get("section", "")).lower()
    module = str(asset.get("module", "")).lower()
    asset_type = str(asset.get("asset_type", "")).lower()
    url = str(asset.get("image_url", "")).lower()

    # Check asset_type
    for kw in ["review", "customer_review", "user_generated", "ugc", "buyer_show"]:
        if kw in asset_type:
            return True, f"asset_type contains '{kw}'"

    # Check section
    for kw in EXCLUDED_SECTION_KEYWORDS:
        if kw in section:
            return True, f"section '{asset.get('section')}' contains '{kw}'"

    # Check module
    for kw in EXCLUDED_MODULE_KEYWORDS:
        if kw in module:
            return True, f"module '{asset.get('module')}' contains '{kw}'"

    # Check URL patterns
    for pattern in EXCLUDED_URL_PATTERNS:
        if pattern in url:
            return True, f"URL contains '{pattern}'"

    return False, ""


def filter_products(products: list[dict]) -> tuple[list[dict], list[dict]]:
    """Filter out excluded assets from products.
    Returns (filtered_products, excluded_records)."""
    filtered = []
    excluded = []
    for product in products:
        kept_assets = []
        for asset in product.get("assets", []):
            is_excl, reason = is_excluded_asset(asset)
            if is_excl:
                excluded.append({
                    "asin": product.get("asin", ""),
                    "image_url": asset.get("image_url", ""),
                    "section": asset.get("section", ""),
                    "module": asset.get("module", ""),
                    "asset_type": asset.get("asset_type", ""),
                    "reason": reason,
                })
            else:
                kept_assets.append(asset)
        if kept_assets:
            p = dict(product)
            p["assets"] = kept_assets
            filtered.append(p)
    return filtered, excluded

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSON manifest created during page inspection")
    parser.add_argument("--output", type=Path, required=True, help="Output folder")
    parser.add_argument("--workers", type=int, default=6, help="Concurrent downloads (default: 6)")
    parser.add_argument("--no-filter", action="store_true", help="Disable review/ad/buyer-show image filtering (NOT recommended)")
    args = parser.parse_args()
    products = load_products(args.manifest)

    # Apply asset filtering (exclude review photos, buyer shows, ads, recommendations)
    excluded = []
    if not args.no_filter:
        original_count = sum(len(p.get("assets", [])) for p in products)
        products, excluded = filter_products(products)
        filtered_count = sum(len(p.get("assets", [])) for p in products)
        print(f"[Filter] Excluded {len(excluded)} review/ad/buyer-show assets, kept {filtered_count} of {original_count}")
        if excluded:
            print(f"[Filter] Sample excluded reasons:")
            for e in excluded[:5]:
                print(f"  - {e['asin']}: {e['reason']} ({e['image_url'][:80]})")
    else:
        print("[Filter] DISABLED -- all assets will be downloaded including reviews/ads (not recommended)")

    if not products:
        raise SystemExit("No assets remain after filtering. Check your manifest or use --no-filter.")

    root = args.output.resolve()
    if root.exists():
        raise SystemExit(f"Output already exists: {root}. Choose a new folder.")
    root.mkdir(parents=True)

    # Save excluded assets report
    if excluded:
        excluded_report = root / "excluded_assets_report.csv"
        with excluded_report.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=["asin", "image_url", "section", "module", "asset_type", "reason"])
            writer.writeheader()
            writer.writerows(excluded)
        print(f"[Filter] Excluded assets report saved to: {excluded_report}")

    jobs = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
        for product in products:
            for asset in product["assets"]:
                is_main_image = asset.get("asset_type") == "product_main_image" or asset.get("section") == "商品主图"
                image_group = "竞品主图图库" if is_main_image else "竞品A+图库"
                target = root / image_group / product["asin"]
                target.mkdir(parents=True, exist_ok=True)
                jobs.append(executor.submit(fetch, asset, product, target, image_group))
        rows = [future.result() for future in as_completed(jobs)]
    rows.sort(key=lambda r: (r["asin"], str(r["page_order"]), r["source_image_url"]))
    with (root / "all_asins_manifest.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS); writer.writeheader(); writer.writerows(rows)
    for group, asin in {(r["image_group"], r["asin"]) for r in rows}:
        with (root / group / asin / "manifest.csv").open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS); writer.writeheader(); writer.writerows(r for r in rows if r["asin"] == asin and r["image_group"] == group)
    downloaded = sum(r["status"] == "downloaded" for r in rows)
    failed = len(rows) - downloaded
    main_count = sum(r["asset_type"] == "product_main_image" or r["section"] == "商品主图" for r in rows)
    aplus_count = len(rows) - main_count
    filter_note = f"\nReview/ad/buyer-show assets excluded: {len(excluded)} (see excluded_assets_report.csv)\n" if excluded and not args.no_filter else "\nFiltering: disabled (--no-filter)\n" if args.no_filter else "\nReview/ad/buyer-show filtering: active, 0 assets excluded\n"
    (root / "README.md").write_text(f"# Amazon image export\n\nProducts processed: {len(products)}  \nA+ assets discovered: {aplus_count}  \nProduct main images discovered: {main_count}  \nDownloaded: {downloaded}  \nFailed: {failed}{filter_note}\n`竞品A+图库` contains A+ assets and `竞品主图图库` contains product-page gallery images. Open `web_preview.html` to browse and download grouped images or the complete ZIP. See `all_asins_manifest.csv` for source URLs, labels, ordering, and failures.\n", encoding="utf-8")
    archive = root.with_suffix(".zip")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for item in root.rglob("*"):
                if item.is_file(): bundle.write(item, item.relative_to(root.parent))
    write_preview_v3(root, rows, archive)
    with zipfile.ZipFile(archive, "a", zipfile.ZIP_DEFLATED) as bundle:
        bundle.write(root / "web_preview.html", (root / "web_preview.html").relative_to(root.parent))
    print(json.dumps({"output": str(root), "zip": str(archive), "products_processed": len(products), "discovered": len(rows), "downloaded": downloaded, "failed": failed, "excluded_by_filter": len(excluded), "filter_active": not args.no_filter}, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
