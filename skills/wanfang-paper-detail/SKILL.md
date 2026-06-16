---
name: wanfang-paper-detail
description: Extract full metadata of a Wanfang paper (title, authors, affiliation, abstract, keywords, classification, DOI, journal/ISSN/year/volume/issue/page, publish & online dates, column). Use when the user asks for details of a specific paper or for content needed to write a literature review.
argument-hint: "[paper URL — optional if already on the detail page]"
---

# Wanfang Paper Detail

> selectors-verified: 2026-06-16 against `d.wanfangdata.com.cn/periodical/*`. The same layout (`.detailTitle` + a series of `.{name} list` blocks each holding one `.item` label + value) is used for `/thesis`, `/conference`, `/patent`, etc., but the periodical-specific blocks (`.periodicalName`, `.publishData.MCD`) are replaced by `/thesis`-specific ones — see the `Resource-type variant` note.

Pull the complete metadata of one paper from its Wanfang detail page.

## Arguments

`$ARGUMENTS` is optional:
- URL → navigate there first.
- Empty → assume the current tab is already a Wanfang detail page.

URL pattern: `https://d.wanfangdata.com.cn/{type}/{id}` where `type ∈ {periodical, thesis, conference, patent, standard, claw, ...}`. The same `{type}_{id}` string appears in search results as `.title-id-hidden`.

## Steps

### 1. Navigate (if URL given)

`mcp__chrome-devtools__navigate_page` → supplied URL. Otherwise skip.

### 2. Extract (single evaluate_script)

```javascript
async () => {
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('.detailTitle')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  const gt = document.querySelector('.geetest_panel_box, .geetest_holder, #captcha-wrap');
  if (gt && gt.getBoundingClientRect().top >= 0 && gt.offsetParent !== null) {
    return { error: 'captcha' };
  }

  // Generic helper: for a wrapper of class "{root} list" containing
  //   <span class="item">label：</span> ...value...
  // returns the value with label stripped and whitespace normalized.
  // Used by .summary.list / .classify.list / .pages.list (single block each).
  const pickListValue = (rootClass) => {
    const wrap = document.querySelector('.' + rootClass + '.list') || document.querySelector('.' + rootClass);
    if (!wrap) return '';
    const lbl = wrap.querySelector('.item');
    let txt = wrap.innerText || '';
    if (lbl) txt = txt.replace(lbl.innerText, '');
    return txt.replace(/^[:：\s\n]+/, '').trim();
  };

  // Title
  const title = document.querySelector('.detailTitle')?.innerText?.trim() || '';

  // Authors — first .author wraps all authors. Prefer <a> children when present.
  const authorWrap = document.querySelector('.author');
  let authors = '';
  if (authorWrap) {
    const links = authorWrap.querySelectorAll('a');
    authors = (links.length
      ? Array.from(links).map(a => a.innerText.trim()).filter(Boolean)
      : authorWrap.innerText.trim().split(/[;；\s]+/).filter(Boolean)
    ).join('; ');
  }

  // Author affiliation — Wanfang puts it right under the author row
  const affiliation =
    document.querySelector('.organization.detailOrganization')?.innerText?.trim() ||
    document.querySelector('.organization')?.innerText?.trim() || '';

  // Abstract — .summary.list with label "摘要：" then prose
  const summaryWrap = document.querySelector('.summary.list') || document.querySelector('.summary');
  let abstract = '';
  if (summaryWrap) {
    const lbl = summaryWrap.querySelector('.item');
    abstract = summaryWrap.innerText;
    if (lbl) abstract = abstract.replace(lbl.innerText, '');
    abstract = abstract.replace(/^[:：\s\n]+/, '').replace(/^摘要[:：]?\s*/, '').trim();
  }

  // Keywords — structured as <a> per keyword inside .itemKeyword
  const keywords = Array.from(document.querySelectorAll('.keyword .itemKeyword a, .itemKeyword a'))
    .map(a => a.innerText.trim()).filter(Boolean);

  const classification = pickListValue('classify');

  // Publish / online date — multiple .publish.list blocks, one per date.
  // querySelectorAll + dispatch by label.
  const dates = { publish: '', online: '' };
  document.querySelectorAll('.publish.list').forEach(b => {
    const lbl = (b.querySelector('.item')?.innerText || '').replace(/[:：\s]/g, '');
    const val = (b.querySelector('.itemUrl')?.innerText || '').trim();
    if (lbl === '文献发表日期') dates.publish = val;
    else if (lbl === '在线出版日期') dates.online = val;
  });

  // Pages — format "1 ( 75 )" = 1 total page, starts at p.75
  const pagesRaw = pickListValue('pages');
  const pageMatch = pagesRaw.match(/(\d+(?:\s*\(\s*\d+(?:\s*-\s*\d+)?\s*\))?)/);
  const pages = pageMatch?.[1]?.replace(/\s+/g, '') || pagesRaw;

  // Journal info block (.periodicalInformation)
  const journalName =
    document.querySelector('.periodicalName a')?.innerText?.trim() ||
    document.querySelector('.periodicalName')?.innerText?.trim() || '';
  const issn = Array.from(document.querySelectorAll('.periodicalDataItem'))
    .find(el => el.innerText.includes('ISSN'))?.innerText
    ?.replace(/^ISSN\s*[:：]\s*/, '').trim() || '';

  // Year/Volume/Issue — .publishData.MCD a innerText e.g. "2024,33(1)"
  const yvi = document.querySelector('.publishData.MCD a')?.innerText?.replace(/\s+/g, '') || '';
  const yviMatch = yvi.match(/(\d{4}),?(\d+)\((\d+)\)/);
  const year = yviMatch?.[1] || '';
  const volume = yviMatch?.[2] || '';
  const issue = yviMatch?.[3] || '';

  const doi = document.querySelector('.doiStyle')?.innerText
    ?.replace(/^DOI\s*[:：]\s*/, '').trim() || '';

  const column =
    document.querySelector('.column.list .itemColumnList')?.innerText?.trim() ||
    document.querySelector('.column.list a')?.innerText?.trim() || '';

  return {
    url: location.href,
    id: (location.pathname.match(/\/([^\/]+)$/) || [])[1] || '',
    title,
    authors,
    affiliation,
    abstract,
    keywords: keywords.join('; '),
    classification,
    doi,
    journal: journalName,
    issn,
    year, volume, issue,
    pages,
    publishDate: dates.publish,
    onlineDate: dates.online,
    column
  };
}
```

### 3. Report

Skip empty fields silently rather than printing `**字段：**` with no value.

```
## {title}

**作者：** {authors}
{若有} **单位：** {affiliation}
**来源：** {journal} ({year},{volume}({issue})) | **页码：** {pages}
{若有} **栏目：** {column}
{若有} **DOI:** {doi} | **ISSN:** {issn}
**发表日期：** {publishDate}
{若有} **在线出版：** {onlineDate}
**摘要：** {abstract}
**关键词：** {keywords}
{若有} **分类号：** {classification}

URL: {url}
```

Stats (downloads / citations) **are not on the detail page** — Wanfang renders them only on the search results page. If the user wants them and you don't have them cached from a prior `/wanfang-search`, say so honestly. Don't guess.

### 4. Follow-up

- "下载这篇" → `/wanfang-download`
- "导出到 Zotero" → `/wanfang-export zotero`
- "看这本期刊的级别" → `/wanfang-journal-index {journal}`
- "看这一期的其他文章" → `/wanfang-journal-toc {journal} {year} {issue}`

## Resource-type variant

The page skeleton is shared but per-resource blocks differ:

| Field | `/periodical` | `/thesis` | `/conference` | `/patent` |
|-------|----------------|------------|------------------|------------|
| Source name | `.periodicalName a` | `.thesisInformation .thesisName` (授位单位) | `.conferenceName` | `.patentNo` |
| Year/Vol/Issue | `.publishData.MCD a` text `2024,33(1)` | single year only | conference date | grant date |
| Authors | `.author` | `.author` + `.tutor` (导师) | `.author` | `.inventor` |

The script above optimizes for `/periodical` (the dominant route). For other types, the `.detailTitle`, `.author`, `.organization`, `.summary.list`, `.keyword .itemKeyword a`, `.classify.list`, `.doiStyle`, `.publish.list` selectors still apply; only journal-specific selectors fall back to empty (which the report rule already skips).

## Captcha detection

Same as `wanfang-search`.

## Verified selectors (2026-06-16, `/periodical` route)

| Field | Selector | Notes |
|-------|----------|-------|
| Title | `.detailTitle` | First match is the heading; other matches appear in related-article cards |
| Authors | `.author` (first instance) | Wraps all authors; use `<a>` children if present, else split innerText on whitespace |
| Affiliation | `.organization.detailOrganization` | Plain text, may include `(zipcode)` suffix |
| Abstract | `.summary.list` (strip child `.item` label, then `^摘要：?`) | Wrapped in `<span class="item">摘要：</span>` + prose |
| Keywords | `.keyword .itemKeyword a` | One `<a>` per keyword — DO NOT use `.keyword` innerText (no separators) |
| Classification | `.classify.list` (strip child `.item`) | E.g. "R541.7(...)R540.4+1(...)" — multiple concatenated |
| Publish dates | `.publish.list` querySelectorAll, dispatch by `.item` label | Two separate blocks: 文献发表日期 / 在线出版日期 |
| Pages | `.pages.list` (strip child `.item`) | Format "N(start-end)" or "N(start)" |
| Journal name | `.periodicalName a` | Links to journal detail page |
| ISSN | `.periodicalDataItem` whose text includes "ISSN" | Strip `^ISSN：` |
| Year/Vol/Issue | `.publishData.MCD a` innerText | Format "2024,33(1)" → regex `(\d{4}),?(\d+)\((\d+)\)` |
| DOI | `.doiStyle` (strip `^DOI: ?`) | Located in `#essential` header block |
| Column | `.column.list .itemColumnList` | E.g. "一词一图" |
| Geetest captcha | `.geetest_panel_box`, `.geetest_holder` | Gated by `top>=0 && offsetParent` |

## Tool calls: 1-2 (optional navigate + evaluate_script)
