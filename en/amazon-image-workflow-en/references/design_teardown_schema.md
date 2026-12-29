# Competitor A+ analysis schema

Use one consistent analysis framework for every processed ASIN. Describe only what is visible on the product page or downloaded A+ assets; label recommendations as recommendations.

## Excel workbook

| Sheet | Required content |
| --- | --- |
| Summary | Source filename, processed count, invalid/duplicate input count, assets discovered/downloaded/failed, and a link to the image-library folder. |
| ASIN Input | Original source row, raw input, normalized ASIN, product URL, validation status, processing status, and stop reason when applicable. |
| A+ Asset Index | ASIN, title, section, module, page order, image filename, dimensions, relative file path, source URL, and download status. |
| Module Analysis | ASIN, module order, module type, layout, primary message, key selling point, proof element, visual hierarchy, palette, typography treatment, and observed design cue. |
| Design Takeaways | ASIN, overall positioning, recurring visual pattern, strongest design choice, weak/missing element, and an actionable recommendation for the user's own A+ page. |

Use a clear title row, freeze the header row, enable filters on data tables, and wrap long analysis fields. Treat ASINs as text. Do not create formulas merely to imitate analysis; formulas may calculate counts and summary metrics from the index sheets.

## Product main-image workbook

Create a separate `竞品主图分析表.xlsx` with the following sheets:

| Sheet | Required content |
| --- | --- |
| Summary | Processed ASIN count, product-main-image count, unavailable images, and a link to `竞品主图图库`. |
| Main Image Index | ASIN, gallery order, image filename, dimensions, relative file path, source URL, and download status. |
| Main Image Analysis | ASIN, gallery order, image role, product scale, background/scene, text and badge treatment, primary claim, color system, visual hierarchy, and thumbnail differentiation. |
| Main Image Takeaways | ASIN, strongest image choice, repeated market pattern, weakness or risk, and a specific non-copying design direction. |

Use the same formatting rules as the A+ workbook. Do not embed all images; link to their local relative paths.

## Design teardown report

Begin with processing scope. Then provide a short comparison summary followed by one section per processed ASIN:

1. A+ module sequence and purpose
2. Visual system: composition, palette, type treatment, product-to-lifestyle balance
3. Conversion system: claim, proof, comparison, reassurance, and CTA if observable
4. Design cues worth adapting, with specific but non-copying suggestions
5. Gaps or risks in the competitor's presentation

Finish with cross-competitor patterns, a prioritized list of five design directions, and the source limitation that pages/assets may be unavailable or change over time.

## Product main-image teardown

Add a dedicated `竞品主图设计拆解` section before the cross-competitor conclusion. Compare the visible product-gallery images by first-frame hierarchy, product scale, background/scene, text treatment, primary claim, color system, and thumbnail differentiation. State which choices are observations and which are recommendations.
