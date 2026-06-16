---
name: wanfang-advanced-search
description: Wanfang advanced search with field filters (title, author, journal, year range, resource type). Use when the user wants precise field-scoped search instead of free keywords.
argument-hint: "[field=value field=value ... e.g. 题名=深度学习 作者=张三 年份=2020-2025 类型=期刊]"
---

# Wanfang Advanced Search

> selectors-verified: pending — first-draft selectors.

Run a field-scoped query on Wanfang's advanced-search page. Supports title / author / keyword / journal / abstract / fulltext / year range / resource type.

## Arguments

`$ARGUMENTS` is a list of `field=value` pairs separated by spaces. Recognized fields:

| 中文 / 别名 | API field | 说明 |
|-------------|-----------|------|
| `题名` / `标题` / `title` | `Title` | 论文题名 |
| `作者` / `author` | `Creator` | 作者 |
| `关键词` / `keyword` | `KeyWords` | 关键词 |
| `摘要` / `abstract` | `Abstract` | 摘要 |
| `刊名` / `期刊` / `journal` | `PerioTitle` | 期刊名 |
| `机构` / `单位` / `affiliation` | `Organ` | 作者单位 |
| `基金` / `fund` | `Fund` | 基金资助 |
| `分类号` / `clc` | `ClassCode` | 中图分类号 |
| `全文` / `fulltext` | `Fulltext` | 全文 |
| `年份` / `year` | `PublishYear` | 单年 (`2024`) 或区间 (`2020-2025`) |
| `类型` / `type` | resource type | 期刊/学位/会议/专利/标准/法规/成果/视频/方志 |

Multiple `field=value` pairs are AND-joined.

Resource type values map to URL params (Wanfang uses separate routes per type):

| 中文类型 | URL path |
|---------|----------|
| 期刊 | `/paper` |
| 学位 | `/thesis` |
| 会议 | `/conference` |
| 专利 | `/patent` |
| 标准 | `/standard` |
| 法规 | `/claw` |
| 成果 | `/cstad` |
| 报告 | `/nstr` |
| 方志 | `/localchronicle` |

If `类型=` is omitted, default to `/paper` (期刊).

## Steps

### 1. Build query expression

Convert `$ARGUMENTS` to Wanfang's advanced-search PQ expression:

```
Title:深度学习 AND Creator:张三 AND PublishYear:[2020 TO 2025]
```

Rules:
- Multi-word values: wrap in parentheses, AND-join the terms: `Title:(深度学习 AND 图像识别)`
- Year ranges: `PublishYear:[2020 TO 2025]`. Single year: `PublishYear:2024`
- Author with multiple names: AND each: `Creator:(张三 AND 李四)`

### 2. Navigate

URL-encode the expression and navigate to `https://s.wanfangdata.com.cn/{path}?q={encoded}&searchType=all` (path from the type-table above).

### 3. Wait + extract (single evaluate_script)

Same extraction logic as `wanfang-search` SKILL.md → see its `Step 2` script. Substitute `YOUR_KEYWORDS` with the rendered PQ expression so the report shows what was actually queried.

### 4. Report

Show the resolved PQ expression first, then the table:

```
高级检索：{pq_expression}
共 {total} 条（{page}）。

1. [{type}] {title}
   作者：{authors} | 来源：{source} | 日期：{date}
   ...
```

If `total` is 0, suggest dropping a constraint (most common: too-narrow year range, or `刊名=` typo).

## Verified selectors (first-draft)

| Element | Selector candidates |
|---------|---------------------|
| Advanced search input | Most paths support a plain `?q=` PQ query — no DOM manipulation needed |
| Same as wanfang-search | Result selectors are shared across paper/thesis/conference routes |

## Notes

- Wanfang's advanced page also has a form-based UI (`https://s.wanfangdata.com.cn/AdvanceSearch`), but the URL-param path is simpler and survives more redesigns. Use the form only if a feature (e.g. truncation flags) requires it.
- Some advanced fields (`分类号`, `基金`) only apply to specific resource types; if the result is 0 and the field doesn't match the chosen type, fall back to free-text search.

## Tool calls: 2 (navigate + evaluate_script)
