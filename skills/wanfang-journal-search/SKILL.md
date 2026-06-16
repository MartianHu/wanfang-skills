---
name: wanfang-journal-search
description: Find journals on Wanfang by name, ISSN, or CN number. Returns the journal name, detail URL (c.wanfangdata.com.cn/magazine/{id}), publisher, sponsor, ISSN, CN, core-indexing tags (北大核心/CSCD核心/CSSCI/CSTPCD/EI/SCI/AMI), and a short description.
argument-hint: "[journal name or ISSN or CN]"
---

# Wanfang Journal Search

> selectors-verified: 2026-06-16 against `s.wanfangdata.com.cn/magazine?q=`. The result list reuses the `.normal-list` container from `/paper` but its internal fields (sponsor / publisher / ISSN / CN / core-indexing tags) are completely different — do not copy the paper extraction.

Locate journals indexed by Wanfang. Output is the natural entry point for `wanfang-journal-index` (more impact-factor / publication-volume detail) and `wanfang-journal-toc` (per-issue article list).

## Arguments

`$ARGUMENTS`:
- Journal name (Chinese or English): `计算机学报`
- ISSN: `0254-4164`
- CN: `11-1826/TP`

Wanfang's `q=` accepts free text — no need to prefix with `ISSN:` or `CN:`. The journal title is matched if `q` is the name; ISSN/CN are matched as free text.

## Steps

### 1. Navigate

`mcp__chrome-devtools__navigate_page` → `https://s.wanfangdata.com.cn/magazine?q={encodeURIComponent(query)}&p=1`.

The `&p=1` is optional (defaults to 1) but explicit so pagination follow-ups know what to increment.

**Common trap**: `s.wanfangdata.com.cn/perio?q=...` returns "很遗憾，没有找到您要的资源" (not the right route). `c.wanfangdata.com.cn/periodical?q=...` ignores `q` and shows the journal-directory landing page. Only `/magazine` on the `s.` subdomain accepts the search query.

### 2. Wait + extract (single evaluate_script)

```javascript
async () => {
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('.normal-list')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  const gt = document.querySelector('.geetest_panel_box, .geetest_holder, #captcha-wrap');
  if (gt && gt.getBoundingClientRect().top >= 0 && gt.offsetParent !== null) {
    return { error: 'captcha' };
  }

  const items = document.querySelectorAll('.normal-list');

  const results = Array.from(items).map((row, i) => {
    // ID has a leading underscore in journal search ("_jsjxb"); paper search has "type_tail" (no leading underscore)
    const idRaw = row.querySelector('.title-id-hidden')?.innerText?.trim() || '';
    const id = idRaw.replace(/^_/, '');
    const url = id ? `https://c.wanfangdata.com.cn/magazine/${id}` : '';
    const name = row.querySelector('.title')?.innerText?.trim() || '';

    // Indexing badges — one .core-periodical-item per index. innerText is the short tag
    // (CSCD核心, EI, CSTPCD, 北大核心, CSSCI, SCI, AMI, ...).
    // The `title` attribute on each badge lists historical inclusion years.
    const indexing = Array.from(row.querySelectorAll('.core-periodical-item'))
      .map(b => b.innerText.trim()).filter(Boolean);

    // Sponsors (主办单位): one .authors per sponsor
    const sponsors = Array.from(row.querySelectorAll('.author-area .authors'))
      .map(a => a.innerText.trim()).filter(Boolean);

    // Publisher / ISSN both ride .t-MR15 spans, prefixed by label text
    const mr15 = Array.from(row.querySelectorAll('.author-area .t-MR15'))
      .map(s => s.innerText.trim());
    const publisher = (mr15.find(t => t.startsWith('出版单位')) || '')
      .replace(/^出版单位\s*[:：]\s*/, '');
    const issn = (mr15.find(t => t.startsWith('ISSN')) || '')
      .replace(/^ISSN\s*[:：]\s*/, '');

    // CN is the last span in .author-area, no class — fall back to scanning direct children
    const cnSpan = Array.from(row.querySelectorAll('.author-area > span'))
      .find(s => s.innerText.trim().startsWith('CN'));
    const cn = (cnSpan?.innerText.trim() || '').replace(/^CN\s*[:：]\s*/, '');

    // Description — .abstract-area, label "期刊简介："
    const descEl = row.querySelector('.abstract-area');
    let description = '';
    if (descEl) {
      const lbl = descEl.querySelector('span');
      description = descEl.innerText;
      if (lbl) description = description.replace(lbl.innerText, '');
      description = description.replace(/^[:：\s\n]+/, '').replace(/^期刊简介[:：]?\s*/, '').trim();
    }

    return {
      n: i + 1,
      id, url, name,
      indexing: indexing.join(' | '),
      sponsors: sponsors.join('; '),
      publisher,
      issn, cn,
      description: description.slice(0, 300)
    };
  });

  const totalText = document.querySelector('[class*="total"]')?.innerText || '';
  const totalMatch = totalText.match(/([\d,]+)/);

  return {
    total: totalMatch ? totalMatch[1] : '0',
    page: document.querySelector('.pager.active')?.innerText?.trim() || '1',
    results
  };
}
```

### 3. Report

```
找到 {total} 本期刊（第 {page} 页）：

1. {name}
   收录：{indexing}
   主办：{sponsors} | 出版：{publisher}
   ISSN: {issn} | CN: {cn}
   简介：{description}
   URL: {url}

2. ...
```

If only one result and it matches the query exactly, follow up automatically with `/wanfang-journal-index {name}` for impact factors / publication-volume / 总被引 detail (the search-result indexing tags are short-form; the journal page has the full data).

### 4. Follow-up

- `/wanfang-journal-index {name}` — 收录情况、影响因子、出版量等更详细的核心数据。
- `/wanfang-journal-toc {name} {year} {issue}` — 浏览某一期的目录。
- For paper search restricted to this journal: `/wanfang-advanced-search 刊名={name}`.

## Captcha detection

Same as `wanfang-search`.

## Verified selectors (2026-06-16, `/magazine` route)

| Field | Selector | Notes |
|-------|----------|-------|
| Result item | `.normal-list` | Same container as `/paper`, different field layout |
| Title | `.title` | Plain `<span>`, no link |
| Journal id | `.title-id-hidden` | Format `_{id}` — **strip leading underscore** (paper search uses `type_tail` without leading underscore) |
| Detail URL | synthesized `https://c.wanfangdata.com.cn/magazine/{id}` | |
| Indexing tags | `.core-periodical-item` | One badge per index; innerText is short tag (北大核心/CSCD核心/CSSCI/CSTPCD/EI/SCI/AMI); `title` attr lists historical years |
| Sponsors (主办单位) | `.author-area .authors` | One span per sponsor; preceded by literal text "主办单位：" |
| Publisher (出版单位) | `.author-area .t-MR15` filtered by `startsWith("出版单位")` | Strip label |
| ISSN | `.author-area .t-MR15` filtered by `startsWith("ISSN")` | Strip label |
| CN | `.author-area > span` filtered by `startsWith("CN")` | No specific class; scan direct children |
| Description | `.abstract-area` (strip child label span, then `^期刊简介：?`) | Label is "期刊简介：" |
| Total count | `[class*="total"]` | innerText "找到N本期刊" |
| Current page | `.pager.active` | |
| Geetest captcha | `.geetest_panel_box`, `.geetest_holder` | |

## Tool calls: 2 (navigate + evaluate_script)
