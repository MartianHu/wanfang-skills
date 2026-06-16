---
name: wanfang-journal-index
description: Check journal core indexing status and impact metrics on Wanfang (北大核心 / CSSCI / CSCD / SCI / EI 收录情况，影响因子，h-index 等). Use when the user asks whether a journal is "core" or asks for level / impact factor.
argument-hint: "[journal name or journal detail URL]"
---

# Wanfang Journal Indexing & Impact

> selectors-verified: pending — first-draft selectors.

Open a Wanfang journal detail page and pull its indexing/impact section: 收录数据库列表（北大核心 / CSSCI / CSCD / SCI / EI / Scopus / ...）、复合 / 综合影响因子、被引数据、出版文献量等。

## Arguments

`$ARGUMENTS`:
- Journal name → first resolve via `wanfang-journal-search` (call it if not already on detail page).
- A direct journal detail URL (e.g. `https://c.wanfangdata.com.cn/perio/jsjxb`) → navigate directly.

## Steps

### 1. Resolve URL

- If `$ARGUMENTS` is a URL on `c.wanfangdata.com.cn/perio/...` → use it.
- Otherwise call `wanfang-journal-search "$ARGUMENTS"`, pick the top exact match by name (or by ISSN if user supplied one), and use its `url`.

### 2. Navigate

`navigate_page` → resolved URL.

### 3. Extract (single evaluate_script)

```javascript
async () => {
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('[class*="journal-info"], [class*="perio-info"], h1, .title')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  const cnName = document.querySelector('h1, [class*="title"]')?.innerText?.trim() || '';
  const enName = document.querySelector('[class*="english"], [class*="enName"]')?.innerText?.trim() || '';

  // Indexing tags: 北大核心 / CSSCI / CSCD / SCI / EI / Scopus / ...
  // Wanfang renders these as colored badges in a row labeled "收录" or in a tag cluster.
  const tagEls = document.querySelectorAll(
    '[class*="indexing"] [class*="tag"], [class*="collect"] [class*="tag"], .source-tag, [class*="badge"]'
  );
  const indexing = Array.from(tagEls).map(t => t.innerText.trim()).filter(Boolean);

  // Fallback: scan label-value rows for 收录
  const pickRowText = (label) => {
    const rows = document.querySelectorAll(
      '[class*="info-item"], [class*="detailField"], [class*="meta-item"], .item'
    );
    for (const row of rows) {
      const l = row.querySelector('[class*="label"], dt, [class*="title"]');
      if (l && l.innerText.replace(/[:：\s]/g, '').includes(label)) {
        const v = row.querySelector('[class*="value"], [class*="content"], dd') || row;
        return v.innerText.replace(l.innerText, '').replace(/^[:：\s]+/, '').trim();
      }
    }
    return '';
  };

  if (indexing.length === 0) {
    const txt = pickRowText('收录');
    if (txt) txt.split(/[、,，;；\s]+/).forEach(s => { if (s) indexing.push(s.trim()); });
  }

  return {
    name: cnName,
    englishName: enName,
    indexing: Array.from(new Set(indexing)),
    issn: pickRowText('ISSN'),
    cn: pickRowText('CN'),
    sponsor: pickRowText('主办'),
    frequency: pickRowText('周期') || pickRowText('刊期'),
    impactComposite: pickRowText('复合影响因子'),
    impactComprehensive: pickRowText('综合影响因子'),
    jcrImpact: pickRowText('JCR影响因子') || pickRowText('影响因子'),
    paperCount: pickRowText('出版文献量') || pickRowText('文献量'),
    totalCitations: pickRowText('总被引') || pickRowText('被引'),
    immediacy: pickRowText('立即指数'),
    halfLife: pickRowText('半衰期'),
    url: location.href
  };
}
```

### 4. Report

```
## {name} ({englishName})

**收录：** {indexing 用 " | " 连接}
**ISSN:** {issn} | **CN:** {cn}
**主办：** {sponsor} | **周期：** {frequency}
**复合影响因子：** {impactComposite}
**综合影响因子：** {impactComprehensive}
{若有} **JCR 影响因子：** {jcrImpact}
**出版文献量：** {paperCount}
**总被引：** {totalCitations}
{若有} **立即指数：** {immediacy} | **半衰期：** {halfLife}

URL: {url}
```

If `indexing` is empty, say so explicitly (`收录信息未在页面展示`) rather than reporting "未收录" — Wanfang sometimes hides the row when the journal has no listed indexing.

## Verified selectors (first-draft)

| Element | Selector candidates |
|---------|---------------------|
| Title | `h1`, `[class*="title"]` |
| Indexing badges | `[class*="indexing"] [class*="tag"]`, `[class*="collect"] [class*="tag"]`, `.source-tag`, `[class*="badge"]` |
| Label-value rows | `[class*="info-item"]`, `[class*="detailField"]`, `[class*="meta-item"]`, `.item` |

## Tool calls: 2-3 (optional journal-search + navigate + evaluate_script)
