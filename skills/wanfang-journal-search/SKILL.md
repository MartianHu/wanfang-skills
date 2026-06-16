---
name: wanfang-journal-search
description: Find journals on Wanfang by name, ISSN, or CN number. Returns basic info (publisher, frequency, ISSN/CN, detail URL).
argument-hint: "[journal name or ISSN or CN]"
---

# Wanfang Journal Search

> selectors-verified: pending — first-draft selectors.

Locate journals indexed by Wanfang. Useful as the entry point for `wanfang-journal-index` (核心收录) and `wanfang-journal-toc` (期刊目录).

## Arguments

`$ARGUMENTS`:
- Journal name (Chinese / English): `计算机学报`
- ISSN: `0254-4164`
- CN: `11-1826/TP`

## Steps

### 1. Navigate

Use `https://s.wanfangdata.com.cn/perio?q={encoded}` (Wanfang's journal-search route). If `q` is an ISSN or CN, prefix accordingly:

- ISSN: `q=ISSN:0254-4164`
- CN: `q=CN:11-1826/TP`
- Name: `q={name}`

### 2. Extract (single evaluate_script)

```javascript
async () => {
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('.normal-list, .ResultListItem, [class*="result-item"], [class*="journal-item"]')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  const items = document.querySelectorAll(
    '.normal-list, .ResultListItem, [class*="journal-item"], [class*="result-item"]'
  );

  const journals = Array.from(items).map((row, i) => {
    const titleEl = row.querySelector('.title a, h3 a, [class*="title"] a');
    const englishName = row.querySelector('[class*="english-name"], [class*="enName"]')?.innerText?.trim() || '';
    const issn = (row.innerText.match(/ISSN[::\s]*([\dX-]+)/) || [])[1] || '';
    const cn = (row.innerText.match(/CN[::\s]*([\d\-\/A-Z]+)/) || [])[1] || '';
    const sponsor = (row.innerText.match(/主办[::\s]*([^\n\r]+)/) || [])[1]?.trim() || '';
    const freq = (row.innerText.match(/周期[::\s]*([^\n\r]+)/) || [])[1]?.trim() || '';
    const tags = Array.from(row.querySelectorAll('.tag, [class*="tag"], [class*="badge"]'))
      .map(t => t.innerText.trim()).filter(Boolean);
    return {
      n: i + 1,
      name: titleEl?.innerText?.trim() || '',
      englishName,
      url: titleEl?.href || '',
      issn, cn, sponsor, freq,
      indexing: tags.join(' | ')
    };
  });

  const totalText = document.querySelector(
    '.search-result-total, .total-num, [class*="result-count"]'
  )?.innerText || '';
  const totalMatch = totalText.match(/([\d,]+)/);

  return {
    total: totalMatch ? totalMatch[1] : journals.length.toString(),
    journals
  };
}
```

### 3. Report

```
查到 {total} 本期刊：

1. {name} ({englishName})
   ISSN: {issn} | CN: {cn}
   主办：{sponsor} | 周期：{freq}
   收录：{indexing}
   URL: {url}
```

If only one match, follow up with the indexing detail automatically: `/wanfang-journal-index {name}` is a natural next step.

## Verified selectors (first-draft)

| Element | Selector candidates |
|---------|---------------------|
| Result item | `.normal-list`, `.ResultListItem`, `[class*="journal-item"]`, `[class*="result-item"]` |
| Title link | `.title a`, `h3 a`, `[class*="title"] a` — href to `c.wanfangdata.com.cn/perio/...` |
| English name | `[class*="english-name"]`, `[class*="enName"]` |
| ISSN / CN / sponsor / freq | Wanfang renders these inline as text — use innerText regex |
| Indexing tags | `.tag`, `[class*="tag"]`, `[class*="badge"]` |

## Tool calls: 2 (navigate + evaluate_script)
