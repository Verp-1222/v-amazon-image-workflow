# Amazon creative research and image briefs

**[V · Verp Skills](https://github.com/Verp-1222/v-amazon-image-workflow)**  
Created by Verp · *Turn Experience into Intelligence.*

[中文](README.md) · [English](README.en.md)

Amazon creative research and image briefs — Shortlist comparable ASINs by query and document exclusions; compare gallery and A+ modules to populate the brief template with gaps; approve evidence, copy and composition per slot before generating original visuals

## Audience

For commerce designers. A poor fit if you cannot provide the inputs for step one.

## Problem and deliverables

compare gallery and A+ modules to populate the brief template with gaps → approve evidence, copy and composition per slot before generating original visuals

## Preview

![Illustrative example](preview.png)

Illustrative example · Fictional scenario. Original preview in Chinese.

## Installation

Download and extract the repository ZIP. Copy the entire [en/amazon-image-workflow-en](./en/amazon-image-workflow-en/SKILL.md) folder to ~/.agents/skills/ and restart Codex.

Requires a SKILL.md-compatible agent.  Python 3.10+ · From the installed folder run `python -m pip install -r requirements.txt`. Live research requires authorized browser access. Workbook delivery requires XLSX editing.

## Try it

> $amazon-image-workflow-en Demonstrate the relevant step offline with this fictional input. A flat travel bag photo hides capacity

Expected takeaway · Add an overhead packing shot with verified contents

## Workflow

1. Shortlist comparable ASINs by query and document exclusions
2. compare gallery and A+ modules to populate the brief template with gaps
3. approve evidence, copy and composition per slot before generating original visuals

## Files

`agents/` · `assets/` · `example.md` · `LICENSE.md` · `references/` · `requirements.txt` · `scripts/` · `SKILL.md` · `workflow.md`

## Limitations

Use authorized inputs only. Verify outputs and keep credentials and personal data private.

## Author and license

[Verp](https://github.com/Verp-1222) · [LICENSE](LICENSE.md) · Free personal use. Team deployment and redistribution require permission.
