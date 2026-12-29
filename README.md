# 亚马逊图片工作流

**[V · Verp Skills](https://github.com/Verp-1222/v-amazon-image-workflow)**  
作者 Verp · *Turn Experience into Intelligence.*

[中文](README.md) · [English](README.en.md)

亚马逊图片工作流 — 按关键词筛选同类 ASIN，记录排除原因；对照主图与 A+ 模块提炼缺口，填入图需模板；逐图确认构图、证据和文案后才生成原创素材

## 适用场景

适合电商设计团队。不适合希望跳过「按关键词筛选同类 ASIN，记录排除原因」直接拿到可靠结论的人。

## 解决的问题与输出

对照主图与 A+ 模块提炼缺口，填入图需模板 → 逐图确认构图、证据和文案后才生成原创素材

## 示例效果

![模拟示例](preview.png)

模拟示例 · 模拟场景，原图为中文。

## 安装

下载并解压仓库 ZIP，将完整的 [zh/amazon-image-workflow-zh](./zh/amazon-image-workflow-zh/SKILL.md) 文件夹复制到个人技能目录 ~/.agents/skills/，重启 Codex。

需要支持 SKILL.md 的助手。 Python 3.10+ · 进入安装目录后运行 `python -m pip install -r requirements.txt`. 实时调研需要浏览器及站点访问权限。 工作簿需 XLSX 编辑能力。

## 使用示例

> $amazon-image-workflow-zh 用以下模拟信息演示相关环节，不联网。旅行包平铺图看不出容量

预期要点 · 补一张开包俯拍，核实实装物品

## 工作流程

1. 按关键词筛选同类 ASIN，记录排除原因
2. 对照主图与 A+ 模块提炼缺口，填入图需模板
3. 逐图确认构图、证据和文案后才生成原创素材

## 目录

`agents/` · `assets/` · `example.md` · `LICENSE.md` · `references/` · `requirements.txt` · `scripts/` · `SKILL.md` · `workflow.md`

## 注意事项

仅使用有权处理的材料。示例已模拟，真实输出须人工复核，勿上传凭证或个人资料。

## 作者与许可

[Verp](https://github.com/Verp-1222) · [LICENSE](LICENSE.md) · 个人自用免费，团队部署与再分发须另获许可。
