

# Amazon Image Workflow (ASIN搜索 → 竞品采集 → 图需 → 出图)

A three-stage pipeline that turns product category criteria into executable image requirements and final visuals. **Stage 0 (ASIN discovery) always runs before Stage 1 (competitor asset collection), which always runs before Stage 2 (image-requirements building).** Do not skip Stage 0 unless the user already supplies an ASIN list; do not skip Stage 1 unless the user already supplies their own competitor references.

---

## Stage 0 — ASIN Discovery & Search

Find qualifying competitor ASINs based on the user's search criteria before any asset collection begins. This stage produces a validated ASIN list that feeds directly into Stage 1.

### Route the request

1. **ASIN discovery by criteria.** If the user gives search criteria, find the requested number of qualifying ASINs. If no criteria are supplied, ask for the following before searching:
   - Amazon marketplace (default: US)
   - Target product category or keywords
   - Desired competitor count
   - Competitor range or positioning (e.g., price tier, Best Sellers rank range, brand type)
   - Any inclusion/exclusion requirements (e.g., exclude certain brands, require specific features)
   
   Do not assume a category, price range, or product attributes.

2. **User-supplied ASINs.** If the user already provides ASINs, validate them only against criteria the user states. If no filters are given, accept the ASINs as supplied and proceed directly to Stage 1.

3. **Sales proxy limitation.** Amazon does not disclose actual sales. Use current Best Sellers Rank, category placement, review volume/rating, availability, and price as sales proxies, and explicitly state this limitation when presenting results.

### Discovery workflow

1. Clarify and confirm the search criteria with the user before searching.
2. Search Amazon using the specified category, keywords, and filters.
3. Evaluate each candidate against the inclusion/exclusion criteria.
4. Record for each selected ASIN: ASIN, product title, brand, price, category, Best Sellers Rank (if visible), review count and rating, and the reason it was selected.
5. Deduplicate ASINs and retain the source/search order.
6. Present the ASIN list to the user for confirmation before proceeding to Stage 1. The user may add, remove, or replace ASINs.
7. After user confirmation, pass the finalized ASIN list to Stage 1.

### Outputs of Stage 0

- A confirmed ASIN list (with title, brand, price, and selection rationale for each)
- A note on any ASINs that were excluded and why
- The sales-proxy limitation disclosure

---

## Stage 1 — Competitor A+ & Main-Image Collection

Turn an ASIN list into a downloaded competitor library, Excel analysis workbooks, and a design teardown report.

### Inputs

- Accept `.xlsx`, `.xls`, `.csv`, or pasted ASINs / Amazon URLs.
- Read the first non-empty column that contains valid ASINs; retain source-row order, deduplicate, and list malformed or duplicate entries in the final workbook instead of silently discarding them.

### Outputs

- One delivery folder containing `竞品A+图库` and `竞品主图图库`, each organized by ASIN, plus the final image ZIP and `web_preview.html`.
- `竞品图片对比表.xlsx` — visual comparison workbook with embedded images (two sheets: `竞品主图` and `竞品A+`), each row = one competitor with link, brand, and horizontally-arranged images.
- `竞品A+分析表.xlsx`, `竞品主图分析表.xlsx`, and `设计拆解报告.md`.

### Collection rules

- Normalize each input to a US Amazon product URL unless the user specifies another marketplace.
- Collect **only** Premium/standard A+ modules, comparison-module images, Brand Story assets, and product-page gallery images. Tag gallery images as `asset_type: product_main_image`, section `商品主图`, and retain gallery order.

- **STRICT EXCLUSION RULES — never collect the following (the download script also filters these, but you must exclude them at URL discovery stage):**

  | Excluded type | How to identify on page | URL/section clues |
  |---|---|---|
  | **Review photos / 评论图** | Images in the "Customer reviews" section, "Review images" carousel, photos attached to user reviews | section contains "Review", "Customer Reviews", "评论"; URL contains `/review/`, `review-image` |
  | **Buyer show / 买家秀** | "Customers who bought this also bought" photos, user-generated lifestyle photos, "晒单" images | section contains "User Generated", "UGC", "买家秀", "晒单"; module contains "customer photo", "user photo" |
  | **Ads / Sponsored / 广告** | "Sponsored" labeled products, "Customers also viewed" ad slots, promotional banners | section/module contains "Sponsored", "Ad", "Advertisement", "广告", "Promo"; URL contains `/sponsored/`, `/ad/` |
  | **Recommendation thumbnails / 推荐位** | "Customers also bought", "Customers also viewed", "Compare with similar items", "猜你喜欢" product thumbnails | section contains "Recommendation", "Also Bought", "Also Viewed", "Similar Products", "推荐", "相关推荐" |
  | **Video thumbnails** | Video play button overlays in gallery (unless user explicitly wants videos) | URL ends with `.mp4`, `.webm`, or has `video` in path |

  When in doubt about whether an image is a review/buyer-show/ad, **exclude it**. It is better to miss a borderline A+ image than to include customer photos.

- Preserve page order and label every asset with its source area and module type. Deduplicate by final resolved image URL or identical downloaded bytes.
- Prefer the largest original Amazon media variant. If it cannot be retrieved, retain the page-rendered image and record the fallback in the manifest.
- Deliver one folder per ASIN, plus one combined `all_asins_manifest.csv`, `README.md`, and ZIP archive. The manifest must include ASIN, product title, source URL, section, module, page order, original URL, downloaded filename, dimensions, and download result.
- Tell the user the count downloaded, count skipped/failed, count excluded by filter, and the reason for each failure. Never claim every image was captured if Amazon blocked or omitted content.

### Collection and analysis workflow

**CRITICAL RULES — read before starting:**
- **Do NOT write custom download scripts.** Always use the bundled `scripts/build_aplus_package.py` for downloading images. Writing separate Playwright/Selenium download scripts is prohibited.
- **Do NOT repeatedly check the same environment.** Run the environment check once at the start, record the result, and proceed. Do not loop between "already installed" and "needs installation."
- **Playwright is for URL discovery only.** Use Playwright (or the built-in browser automation) to load pages and extract image URLs. The actual file download must be handled by `build_aplus_package.py`.

#### Step 0: Environment check (run ONCE before collection)

Before processing any ASIN, verify the following in a single check:

1. **Python 3.8+** is available (`python --version`).
2. **The packager script exists** at `scripts/build_aplus_package.py` relative to this skill directory.
3. **Playwright** is installed (`python -c "import playwright; print('ok')"`). If not installed, install it with `pip install playwright` — do this once.
4. **Playwright Chromium browser** is installed (`python -m playwright install chromium`). If not installed, run the install command once — do not re-check after installing.

Record the check result (all pass / what was installed) and proceed immediately. Do not revisit these checks later in the workflow.

#### Step 1: Validate ASIN list

Read and validate the source list, retain source order, and process every unique valid ASIN. List malformed or duplicate entries explicitly.

#### Step 2: Discover image URLs with browser automation

Use Playwright (or the environment's built-in browser automation) to load each product page and extract image URLs. This is the **only** purpose of browser automation in this stage.

- Load each product page and inspect its A+ area. Use browser interaction to expand carousels or obtain dynamically loaded module assets. Do not rely on search-result images.
- Extract image URLs for: Premium/standard A+ modules, comparison-module images, Brand Story assets, and product-page gallery images.
- For each discovered image, record: `asset_type`, `section`, `module`, `order`, and `image_url`.
- Tag gallery images as `asset_type: product_main_image`, section `商品主图`, and retain gallery order.
- Exclude review photos, ads, and recommendation thumbnails unless the user explicitly asks for them.
- Prefer the largest original Amazon media variant URL.

**Do NOT download images in this step.** Only collect URLs.

#### Step 3: Build the JSON manifest

Build a JSON manifest file (`manifest.json`) for `scripts/build_aplus_package.py`. Include A+ records and product-page gallery records in visual order.

- Product main-image records must use `asset_type: product_main_image` and `section: 商品主图`.
- Do not invent alt text, titles, or module names that are not observable; use a neutral structural label when necessary.
- Save the manifest to a working directory (e.g., the output folder).

See the [Manifest format](#manifest-format) section below for the exact schema.

#### Step 4: Download images with the packager (MANDATORY — do not write custom scripts)

Run the bundled packager script:

```bash
python <skill_dir>/scripts/build_aplus_package.py manifest.json --output 竞品A+图库
```

Replace `<skill_dir>` with the actual path to this skill's directory.

**The packager has built-in automatic filtering (enabled by default):**
- Automatically excludes review photos, buyer shows (买家秀), ads/sponsored content, and recommendation thumbnails
- Filtering works on three levels: `asset_type`, `section`/`module` keywords, and URL pattern matching
- Generates an `excluded_assets_report.csv` listing every excluded image and the reason
- Prints a summary of how many assets were excluded vs kept
- Use `--no-filter` flag only if the user explicitly requests review/advertisement images (NOT recommended)

The packager:
- Downloads all discovered image URLs concurrently (after filtering)
- Writes individual and combined CSV manifests (`all_asins_manifest.csv`)
- Creates `excluded_assets_report.csv` (if any assets were filtered out)
- Creates a concise `README.md` with filter statistics
- Generates `web_preview.html` with filtering and download buttons
- Packages everything into a ZIP archive

**If the packager fails:**
1. Read the error message carefully.
2. If it is a network/timeout issue, retry **once** with the same command.
3. If it is a missing dependency, install it **once** and retry.
4. If it persists after one retry, report the failure with the exact error message and the list of affected URLs. Do not write a custom download script as a workaround.
5. Partial downloads are valid — the packager records per-file status in the manifest.
6. If "No assets remain after filtering" error appears, it means the manifest only contained review/ad images — go back to Step 2 and re-extract URLs from the correct A+ and gallery sections.

#### Step 5: Spot-check with web_preview.html

Open `web_preview.html` from the completed folder to spot-check asset grouping and image availability.

It must provide five action buttons: `下载全部并打包 ZIP`, `只下载 Premium A+`, `只下载 Brand Story`, `只下载商品主图`, and `打开商品页面`.

The module filter must include `商品主图`; it must support ASIN/section/status filters and work from the downloaded folder without relying on live Amazon page availability.

#### Step 6: Generate image-comparison Excel with embedded images

Create a visual comparison Excel workbook with images embedded directly in cells, using the bundled script `scripts/build_image_excel.py`.

**Output file:** `竞品图片对比表.xlsx`

**Two sheets:**

| Sheet | Content |
|-------|---------|
| `竞品主图` | Each competitor = one row. Column A = product link, Column B = brand, Column C+ = main images embedded horizontally |
| `竞品A+` | Each competitor = one row. Column A = product link, Column B = brand, Column C+ = A+ images embedded horizontally |

**Format rules (matching the reference template):**
- Header row: blue fill (`#4472C4`), white bold font, columns A="链接", B="品牌"
- Link column: blue underlined hyperlink font, width ~45
- Brand column: bold font, width ~18
- Image columns: uniform width (~22), each image resized to fit ~180×180px box maintaining aspect ratio
- Row height: auto-adjust to tallest image in the row
- Freeze panes at C2 (so link and brand stay visible while scrolling images)
- Images sorted by their original page/gallery order

**Command:**
```bash
python <skill_dir>/scripts/build_image_excel.py <output_folder> <output_folder>/竞品图片对比表.xlsx --manifest <output_folder>/manifest.json
```

Replace `<skill_dir>` with the actual path to this skill's directory, and `<output_folder>` with the folder containing the downloaded `竞品A+图库` and `竞品主图图库`.

**Dependencies:** The script requires `openpyxl` and `Pillow`. If missing, install once with `pip install openpyxl pillow`.

**If the script fails:** Report the error. Do not attempt to manually insert images one by one as a workaround — fix the script invocation or dependency issue.

#### Step 7: Analyze assets

Analyze A+ modules and product main images separately.

For product main images, assess: first-frame hierarchy, product scale, scene/background, text treatment, claim clarity, color system, and thumbnail differentiation.

Keep observations factual and separate them from recommendations.

#### Step 8: Create analysis workbooks and report

Create `竞品A+分析表.xlsx`, `竞品主图分析表.xlsx`, and `设计拆解报告.md` using the schema in [references/design_teardown_schema.md](references/design_teardown_schema.md). Include every failure/omission.

#### Step 9: Final verification

Inspect the generated manifests, preview page, image-comparison Excel, a small sample of images, and the analysis workbooks.

- Verify downloaded count matches the manifest (accounting for failures).
- Confirm `web_preview.html` loads and filters work.
- Open `竞品图片对比表.xlsx` and verify both sheets have images embedded, links are clickable, and row/column sizing is correct.
- Spot-check 3-5 images for correctness.
- Report any persistent failures with specific ASINs and URLs.

#### Step 10: Deliver

Save the final folder, ZIP, and `竞品图片对比表.xlsx` as user-facing artifacts and provide their links. Tell the user the count downloaded, count skipped/failed, and the reason for each failure. Never claim every image was captured if Amazon blocked or omitted content.

### Manifest format

The packager accepts either a list of product objects or an object containing `products`:

```json
{
  "products": [
    {
      "asin": "B0EXAMPLE",
      "title": "Observed product title",
      "product_url": "https://www.amazon.com/dp/B0EXAMPLE",
      "assets": [
        {
          "asset_type": "aplus_image",
          "section": "Premium A+",
          "module": "hero banner",
          "order": 1,
          "image_url": "https://m.media-amazon.com/images/..."
        }
      ]
    }
  ]
}
```

Product main-image example:
```json
{"asset_type":"product_main_image","section":"商品主图","module":"product gallery","order":1,"image_url":"https://m.media-amazon.com/images/..."}
```

---

## Stage 2 — Image-Requirements Workbook & Generation

Use the competitor assets from Stage 1 (or user-supplied references) to build an executable image-requirements workbook, then generate the approved visuals.

### Required workflow (gates in order — do not skip confirmation)

1. **Provide the blank template.** Give the user [assets/产品图需表空白模板.xlsx](assets/产品图需表空白模板.xlsx). The template follows the familiar six-column 图需 format and contains no product-specific content. If Stage 1 was run, point the user to the downloaded competitor library as reference material for filling in the 竞品参考图 column.
2. **Receive the user's initial workbook and source assets.** Treat the returned workbook as the initial version. Inspect all embedded images and every separately attached product photo, model render, texture image, packaging image, logo, certification mark, and competitor reference before writing requirements. Competitor references from Stage 1 may be used directly.
3. **Check only the minimum inputs.** The user only needs to provide: planned image counts and the purpose of each image; the corresponding competitor image in each row; real product photos/model renders; brand-tone requirements; and main-visual requirements. Do not ask the user to pre-write composition, lighting, copy, translation, typography, color values, or designer instructions. Ask only for a missing item from this minimum set when it materially blocks improvement. Never invent product structure, dimensions, certifications, performance data, warranty, trial period, or other factual claims.
4. **Produce the improved version.** Preserve the user's workbook structure, embedded images, ordering, and confirmed facts. Complete the three professional columns—requirements, English copy, and Chinese translation—so every row is executable by a designer or image model. Derive concrete composition, angle, proportion, scene, lighting, palette, typography, text placement, retained/replaced elements, and cautions from the references and brand direction. If the user marks an image as text-free, do not add copy.
5. **Invite revision or confirmation.** Return the improved workbook with a concise summary of what was completed and what remains unverified. The user may edit it or explicitly approve it. If the user returns changes, update the same workbook into the next improved version and preserve unchanged decisions.
6. **Create the confirmed version.** After explicit approval, save a clearly named final/confirmed workbook. Freeze the approved count, order, purpose, copy, assets, visual direction, and variant requirements. Do not silently reinterpret them during generation.
7. **Generate the images.** Read the image-generation skill before generating. Generate from the confirmed workbook row by row or in clearly identified batches. Use the row's competitor image only for composition/style guidance and preserve the user's real product characteristics from the product assets. Keep the whole set visually consistent. If a reference must be changed, change only what the row specifies. Present each output with its workbook image number and purpose.

### Template defaults and workbook rules

Read [references/workbook-schema.md](references/workbook-schema.md) when creating, validating, or improving a workbook.

- The initial template has only three tabs: `项目与素材`, `主图图需`, and `A+图需`.
- Main-image and A+ dimensions are optional overrides. If the user leaves them blank, use the defaults shown in the template. If the user supplied an existing workbook with its own default dimensions, preserve those defaults.
- Fonts are optional. If blank, choose commercially usable fonts that fit the brand tone. Do not send the user back merely to choose fonts.
- The planned count must reconcile to rows that contain an image purpose. Add desktop/mobile or alternate versions only when the user requests them.
- Keep competitor references distinct from product assets. Do not mistake a competitor's product construction, appearance, or claim for the user's product.
- Prefer the competitor image embedded in its corresponding row. Product photos and model renders may be placed once in `项目与素材` and apply globally unless the user specifies otherwise.
- Requirements describe how the reference should be modified to fit the user's product and brand, not merely what appears in the reference.
- Brand tone and main-visual direction apply across the set. Per-image deviations must be intentional and recorded.
- Use visual hierarchy and restrained copy. Main image 1 and other text-free images follow the user's selection; do not assume fixed no-text rows across projects.
- Preserve the user's language and naming. Default copy output is English with Chinese translation when the project targets North America and the user has not requested another language pair.

### Improvement standard

An improved row is ready for a designer or image model without requiring hidden context. It should answer:

- Why this image exists and which customer question it answers.
- Which product/reference assets are authoritative.
- What to retain, replace, remove, and emphasize.
- How the product is framed, scaled, lit, and integrated into the scene.
- Which factual selling points may appear and which remain unverified.
- Whether text is allowed, the final copy, translation, and placement.
- The required dimensions, aspect ratio, device variant, and number of versions.

Do not fill space with generic adjectives. Translate brand words such as elegant, premium, minimal, warm, or subtly vintage into concrete decisions about palette, materials, light, typography, negative space, and decoration.

### Generation checks

Before accepting each generated image, compare it against the confirmed row:

- correct product, surface pattern, side panel, thickness impression, label treatment, packaging, and orientation;
- correct scene, camera angle, product-to-person/room proportion, lighting, palette, and text/no-text state;
- exact approved copy with no misspellings, extra punctuation, invented badges, or unsupported claims;
- correct output ratio and device version;
- no drift from the shared brand system or neighboring images.

If image generation cannot reliably render required long text, generate a clean text-free base visual and explain that typography should be applied in a layout tool. Do not claim an image is final when its approved text is incorrect.

### File naming

Use clear version names:

- `品牌_产品_图需_初版.xlsx`
- `品牌_产品_图需_完善版_vN.xlsx`
- `品牌_产品_图需_确定版.xlsx`
- generated images: `序号_类型_图片目的_设备或版本.png`

---

## Stage Handoff

### Stage 0 → Stage 1 (ASIN list → asset collection)

When Stage 0 completes and the user has confirmed the ASIN list, before moving to Stage 1:

1. Present the confirmed ASIN list with title, brand, price, and selection rationale for each.
2. State the total number of ASINs that will be processed in Stage 1.
3. Disclose the sales-proxy limitation (BSR, reviews, price, and availability are proxies, not actual sales data).
4. Ask the user to confirm they want to proceed with asset collection for these ASINs, or allow them to adjust the list.
5. Upon confirmation, pass the ASIN list to Stage 1 and begin collection.

If the user supplied their own ASINs at the start, skip Stage 0 and begin Stage 1 directly.

### Stage 1 → Stage 2 (asset collection → image requirements)

When Stage 1 completes, before moving to Stage 2:

1. Summarize what was collected: number of ASINs processed, A+ images downloaded, main images downloaded, and any failures.
2. Present the `设计拆解报告.md` key findings: cross-competitor patterns, top 5 design directions, and notable gaps.
3. Point the user to the `竞品A+图库` and `竞品主图图库` folders as reference material for the 图需表.
4. Deliver the blank 图需 template and explain that they can use the downloaded competitor images as the 竞品参考图 in each row.
5. Ask the user to fill in the minimum inputs (image counts/purposes, competitor references, product assets, brand tone, main visual) and return the workbook.

Do not proceed to generate improved 图需 rows until the user has returned a filled workbook.
