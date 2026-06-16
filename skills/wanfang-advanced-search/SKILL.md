---
name: wanfang-advanced-search
description: Wanfang advanced search with field filters (title, author, journal, year range, abstract, fund, classification, fulltext) using Solr/PQ syntax in the URL. Use when the user wants precise field-scoped search instead of free keywords. Resource types — periodical / thesis / conference / patent / standard / claw / cstad / nstr / localchronicle — each have their own URL path.
argument-hint: "[field=value field=value ... e.g. 题名=深度学习 作者=张三 年份=2020-2025 类型=期刊]"
---

# Wanfang Advanced Search

> selectors-verified: 2026-06-16. URL path + PQ expression syntax confirmed by live navigation to `s.wanfangdata.com.cn/paper?q=Title:深度学习 AND PublishYear:[2024 TO 2025]` returning 55,051 results — 10× narrower than the bare `?q=深度学习` (550,904), confirming the title scope is actually being applied. Result-list selectors are inherited from `wanfang-search` (verified separately).

Run a field-scoped query on Wanfang via the search URL with a Solr/PQ expression. No UI form interaction needed — the URL alone carries the full query.

## Arguments

`$ARGUMENTS` is a list of `field=value` pairs separated by spaces. Recognized fields:

| 中文 / 别名 | PQ field | Solr range example |
|-------------|----------|---------------------|
| `题名` / `标题` / `title` | `Title` | `Title:深度学习` |
| `作者` / `author` | `Creator` | `Creator:张三` |
| `关键词` / `keyword` | `KeyWords` | `KeyWords:卷积神经网络` |
| `摘要` / `abstract` | `Abstract` | `Abstract:transformer` |
| `刊名` / `期刊` / `journal` | `PerioTitle` | `PerioTitle:计算机学报` |
| `机构` / `单位` / `affiliation` | `Organ` | `Organ:清华大学` |
| `基金` / `fund` | `Fund` | `Fund:国家自然科学基金` |
| `分类号` / `clc` | `ClassCode` | `ClassCode:TP391` |
| `全文` / `fulltext` | `Fulltext` | `Fulltext:对抗样本` |
| `年份` / `year` | `PublishYear` | single `PublishYear:2024` or range `PublishYear:[2020 TO 2025]` |
| `类型` / `type` | resource type | maps to URL path (see table below); NOT a PQ field |
| `DOI` | `DOI` | `DOI:10.11897/SP.J.1016.2024.00287` |

Multiple `field=value` pairs are AND-joined.

Resource type maps to URL path (each type has its own search route):

| 中文类型 | URL path |
|---------|----------|
| 期刊 / 期刊论文 | `/paper` (default) |
| 学位 / 学位论文 | `/thesis` |
| 会议 / 会议论文 | `/conference` |
| 专利 | `/patent` |
| 标准 | `/standard` |
| 法规 | `/claw` |
| 成果 | `/cstad` |
| 报告 / 科技报告 | `/nstr` |
| 方志 | `/localchronicle` |

If `类型=` is omitted, default to `/paper`. **All other clauses still go in `q=`** — there is no separate path for, say, "author search"; routes are by resource type only.

## Steps

### 1. Build the PQ expression

Convert each `field=value` to `{PQfield}:{value}`. Rules:

- **Single-word value**: `Title:深度学习`.
- **Multi-word value**: AND-join words inside parens: `Title:(深度学习 AND 图像识别)`. Without parens the AND would apply at the top level and rebind weirdly.
- **Year range**: `PublishYear:[2020 TO 2025]` (Solr range, `TO` is keyword, both bounds inclusive). Open-ended: `PublishYear:[2020 TO *]`.
- **Single year**: `PublishYear:2024`.
- **Multi-author**: AND each: `Creator:(张三 AND 李四)`.
- **OR within a field**: `Title:(深度学习 OR 神经网络)`.
- **Phrase with quotes**: `Title:"卷积神经网络"` — wraps the literal phrase (Solr standard). Use when the term has internal punctuation or you don't want token-level matching.

Concatenate field clauses with `AND`:

```
Title:(深度学习 AND 图像识别) AND Creator:张三 AND PublishYear:[2020 TO 2025]
```

### 2. Pick the URL path

From `类型=` argument → URL path. Default `/paper`.

### 3. Navigate

`mcp__chrome-devtools__navigate_page` → `https://s.wanfangdata.com.cn/{path}?q={encodeURIComponent(pq)}&p=1`.

Always URL-encode the whole PQ string with `encodeURIComponent` — the `:` `[` `]` `(` `)` and Chinese all need it.

### 4. Wait + extract

Use the same extraction code as `wanfang-search` Step 2 — copy the entire script from `wanfang-search` SKILL.md (the verified selectors `.normal-list` / `.title` / `.title-id-hidden` / `.essay-type` / `.authors` / `.periodical-title` / `.abstract-area` / `.stat-item` / `[class*="total"]` are identical across all resource-type routes).

When substituting the `const query = ...` line, use the original `$ARGUMENTS` (the human-readable field=value form) so the report shows what the user asked for, not the rendered Solr PQ.

### 5. Report

Show the resolved PQ expression first so the user can sanity-check, then the table:

```
高级检索：{pq_expression}
路由：/{path}
共 {total} 条（第 {page} 页）。

1. [{type}] {title}
   作者：{authors} | 来源：{source} | 日期：{date}
   ...
```

If `total` is 0, suggest:
1. **Year too narrow** — the most common cause. Try widening the range or dropping `PublishYear`.
2. **`刊名=` typo** — Wanfang matches journal names exactly. Use `/wanfang-journal-search` first to confirm spelling.
3. **`分类号=` mismatch** — `ClassCode` applies only to journal papers and some theses; absent on conferences/patents/standards.

## Field-vs-route compatibility

Not every PQ field applies to every URL path:

| Field | `/paper` | `/thesis` | `/conference` | `/patent` | `/standard` |
|-------|:--------:|:----------:|:--------------:|:----------:|:------------:|
| `Title` | ✅ | ✅ | ✅ | ✅ (专利名) | ✅ |
| `Creator` | ✅ | ✅ (作者+导师) | ✅ | replaced by `Inventor` | usually empty |
| `KeyWords` | ✅ | ✅ | ✅ | ⚠️ partial | ✅ |
| `Abstract` | ✅ | ✅ | ✅ | ✅ (摘要 / 说明书) | ✅ |
| `PerioTitle` | ✅ | n/a | n/a | n/a | n/a |
| `Organ` | ✅ | ✅ (授位单位) | ✅ | replaced by `Applicant` | ⚠️ partial |
| `Fund` | ✅ | ✅ | ✅ | n/a | n/a |
| `ClassCode` | ✅ | ✅ | ⚠️ | n/a | uses 标准号 |
| `PublishYear` | ✅ | year only (no issue) | year only | use `ApplyDate` | `PubDate` |
| `Fulltext` | ✅ | ✅ | ✅ | ✅ | ✅ |
| `DOI` | ✅ | rare | rare | n/a | n/a |

For patents, also accept `专利号=` → `PatentNo`, `申请人=` → `Applicant`, `发明人=` → `Inventor`.

If a clause is silently ignored, results sometimes look "right" but are not actually scoped. When the user's intent is patent/standard-specific, push them to add `类型=` explicitly.

## URL encoding sample

Input:
```
题名=深度学习 作者=张三 年份=2020-2025 类型=期刊
```

PQ expression:
```
Title:深度学习 AND Creator:张三 AND PublishYear:[2020 TO 2025]
```

Final URL:
```
https://s.wanfangdata.com.cn/paper?q=Title%3A%E6%B7%B1%E5%BA%A6%E5%AD%A6%E4%B9%A0%20AND%20Creator%3A%E5%BC%A0%E4%B8%89%20AND%20PublishYear%3A%5B2020%20TO%202025%5D&p=1
```

## Captcha detection

Same as `wanfang-search`.

## Verified selectors

The result-page selectors are inherited from `wanfang-search` — see that SKILL.md's `Verified selectors` table. This skill verifies only the URL-routing + PQ-syntax side.

| Aspect | Verified value | Notes |
|--------|----------------|-------|
| Base URL | `https://s.wanfangdata.com.cn/{path}` | path from type table |
| Query param | `q={encoded PQ}` | URL-encode the full string |
| Page param | `p=1` (omitable, default) | for navigation, increment |
| PQ syntax | Solr-like: `Field:value AND Field:value`, range `[a TO b]`, paren grouping, OR, phrase quotes | Confirmed `Title:` + `PublishYear:[]` both apply |
| Live test | `Title:深度学习 AND PublishYear:[2024 TO 2025]` → 55,051 (vs 550,904 bare keyword) | 10× narrower, scope is real |

## Tool calls: 2 (navigate + evaluate_script — same as wanfang-search)
