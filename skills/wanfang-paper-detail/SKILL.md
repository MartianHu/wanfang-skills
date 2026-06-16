---
name: wanfang-paper-detail
description: Extract full metadata of a Wanfang paper (title, authors with affiliations, abstract, keywords, fund, classification, DOI, citations, references). Use when the user asks for details of a specific paper or for content needed to write a literature review.
argument-hint: "[paper URL — optional if already on the detail page]"
---

# Wanfang Paper Detail

> selectors-verified: pending — first-draft selectors.

Pull the complete metadata of one paper from its Wanfang detail page.

## Arguments

`$ARGUMENTS` is optional:
- If a URL is given (e.g. `https://d.wanfangdata.com.cn/periodical/abc202401001`), navigate there.
- If empty, assume the current tab is already a Wanfang detail page.

URL pattern: `https://d.wanfangdata.com.cn/{type}/{id}` where `type ∈ {periodical, thesis, conference, patent, standard, claw, ...}`.

## Steps

### 1. Navigate (if URL given)

`navigate_page` → the supplied URL. Otherwise skip.

### 2. Extract (single evaluate_script)

```javascript
async () => {
  // Wait for detail content
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('.detailTitle, .detail-title, [class*="detailTitle"], h1.title')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  // Captcha check (same as wanfang-search)
  const gt = document.querySelector('.geetest_panel_box, .geetest_holder, #captcha-wrap');
  if (gt && gt.getBoundingClientRect().top >= 0 && gt.offsetParent !== null) {
    return { error: 'captcha' };
  }

  // Helper: pull text by label. Wanfang detail uses a definition-list pattern with
  // .detailListUnit / .item / .detailField rows containing a label + value pair.
  const pickByLabel = (labelText) => {
    const rows = document.querySelectorAll(
      '.detailListUnit, .detail-item, .item, [class*="detailField"], [class*="meta-item"]'
    );
    for (const row of rows) {
      const label = row.querySelector('[class*="label"], [class*="title"], dt');
      if (label && label.innerText.replace(/[:：\s]/g, '').includes(labelText)) {
        const val = row.querySelector('[class*="value"], [class*="content"], dd') || row;
        return val.innerText.replace(label.innerText, '').replace(/^[:：\s]+/, '').trim();
      }
    }
    return '';
  };

  const title =
    document.querySelector('.detailTitle, .detail-title, h1.title, [class*="detailTitle"]')
      ?.innerText?.trim() || '';

  // Author block — Wanfang separates author from affiliation with sup numbers
  const authors = Array.from(document.querySelectorAll(
    '.author a, .authorList a, [class*="author"] a, [class*="creator"] a'
  )).map(a => a.innerText.trim()).filter(Boolean);

  const affiliations = Array.from(document.querySelectorAll(
    '.organ, [class*="organ"], [class*="affiliation"]'
  )).map(a => a.innerText.trim()).filter(Boolean);

  const abstract =
    document.querySelector('.summary, .abstract, [class*="summary"], [class*="abstract"]')
      ?.innerText?.trim() || '';

  const keywords = Array.from(document.querySelectorAll(
    '.keyword a, .keywords a, [class*="keyword"] a, [class*="keywords"] span'
  )).map(k => k.innerText.trim()).filter(Boolean);

  const source = pickByLabel('来源') || pickByLabel('刊名') || pickByLabel('期刊');
  const date = pickByLabel('日期') || pickByLabel('年') || pickByLabel('期');
  const fund = pickByLabel('基金');
  const classification = pickByLabel('分类号') || pickByLabel('中图');
  const doi = pickByLabel('DOI');
  const issn = pickByLabel('ISSN');
  const cn = pickByLabel('CN');
  const pages = pickByLabel('页码') || pickByLabel('页');
  const citations = pickByLabel('被引') || pickByLabel('引用');
  const downloads = pickByLabel('下载');

  // Wanfang detail page sometimes carries the export id as a hidden input or data attr
  const exportId =
    document.querySelector('[data-paperid], [data-id], #export-id')?.getAttribute('data-paperid')
    || document.querySelector('[data-paperid], [data-id], #export-id')?.getAttribute('data-id')
    || document.querySelector('#export-id')?.value
    || (location.pathname.match(/\/([^\/]+)$/) || [])[1] || '';

  return {
    url: location.href,
    exportId,
    title,
    authors: authors.join('; '),
    affiliations: affiliations.join('; '),
    source, date, pages,
    abstract,
    keywords: keywords.join('; '),
    fund, classification,
    doi, issn, cn,
    citations, downloads
  };
}
```

### 3. Report

Use the cnki-paper-detail style:

```
## {title}

**作者：** {authors}
{若有} **单位：** {affiliations}
**来源：** {source} | **日期：** {date} | **页码：** {pages}
{若有} **DOI:** {doi} | **ISSN:** {issn} | **CN:** {cn}
**摘要：** {abstract}
**关键词：** {keywords}
{若有} **基金：** {fund}
{若有} **分类号：** {classification}
**被引：** {citations} | **下载：** {downloads}

URL: {url}
```

Skip empty fields silently instead of showing `**字段：**`.

### 4. Follow-up

- "下载这篇" → `/wanfang-download`
- "导出到 Zotero" → `/wanfang-export zotero`
- "看这本期刊的级别" → extract journal name from `source`, then `/wanfang-journal-index {name}`

## Captcha detection

Same as `wanfang-search`.

## Verified selectors (first-draft)

| Element | Selector candidates |
|---------|---------------------|
| Title | `.detailTitle`, `.detail-title`, `h1.title`, `[class*="detailTitle"]` |
| Authors | `.author a`, `.authorList a`, `[class*="author"] a`, `[class*="creator"] a` |
| Affiliations | `.organ`, `[class*="organ"]`, `[class*="affiliation"]` |
| Abstract | `.summary`, `.abstract`, `[class*="summary"]`, `[class*="abstract"]` |
| Keywords | `.keyword a`, `.keywords a`, `[class*="keyword"] a` |
| Label-value rows | `.detailListUnit`, `.detail-item`, `.item`, `[class*="detailField"]`, `[class*="meta-item"]` |
| Export id | data attribute `data-paperid` / `data-id`, or hidden `#export-id`, or path tail |

## Tool calls: 1-2 (optional navigate + evaluate_script)
