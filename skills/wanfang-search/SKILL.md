---
name: wanfang-search
description: Search Wanfang Data (万方数据) for papers by keyword. Use when the user wants to find Chinese academic papers / theses / conference proceedings on a topic.
argument-hint: "[search keywords]"
---

# Wanfang Basic Search

> selectors-verified: 2026-06-16 against `s.wanfangdata.com.cn/paper` SPA. Verified on the `期刊论文` route; the same `.normal-list` container is reused for `/thesis`, `/conference`, etc., but per-row fields (`.periodical-title` becomes `.thesis-title` / `.conference-title`) may need a small tweak — see the `Resource-type variant` note below.

Search Wanfang for papers using keyword(s). Returns result count and structured result list (titles, synthesized detail URLs, authors, journal/source, date, type, abstract, stats) in a single call.

## Arguments

$ARGUMENTS contains the search keyword(s) in Chinese or English.

## Steps

### 1. Navigate

Use `mcp__chrome-devtools__navigate_page` → `https://s.wanfangdata.com.cn/paper?q={encodeURIComponent(keywords)}`.

The bare `https://s.wanfangdata.com.cn/paper` + fill-input path also works but adds one navigation and one captcha-trigger opportunity. Direct URL is faster.

### 2. Wait + extract (single evaluate_script, NO wait_for)

Replace `YOUR_KEYWORDS` with the actual search terms (use `JSON.stringify` if it contains quotes):

```javascript
async () => {
  const query = "YOUR_KEYWORDS";

  // Wait for result list (Vue SPA — DOM appears asynchronously)
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('.normal-list')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  // Geetest slider — only fires if attached to layout
  const gt = document.querySelector('.geetest_panel_box, .geetest_holder, #captcha-wrap');
  if (gt && gt.getBoundingClientRect().top >= 0 && gt.offsetParent !== null) {
    return { error: 'captcha', hint: '万方滑块/字符验证码出现，请在 Chrome 中手动完成' };
  }

  // Detail URL is not rendered as an <a> — synthesize from .title-id-hidden ("periodical_xxx")
  const buildUrl = (id) => {
    if (!id) return '';
    const idx = id.indexOf('_');
    if (idx < 0) return '';
    return `https://d.wanfangdata.com.cn/${id.slice(0, idx)}/${id.slice(idx + 1)}`;
  };

  // .stat-item is duplicated — disambiguate by innerText prefix
  const statByLabel = (row, labels) => {
    const sis = row.querySelectorAll('.stat-item');
    for (const si of sis) {
      for (const lab of labels) {
        if (si.innerText.startsWith(lab)) {
          const m = si.innerText.match(/([\d,]+)/);
          return m ? m[1] : '';
        }
      }
    }
    return '';
  };

  const dateRe = /^\d{4}年/;
  const items = document.querySelectorAll('.normal-list');
  const results = Array.from(items).map((row, i) => {
    const id = row.querySelector('.title-id-hidden')?.innerText?.trim() || '';
    const title = row.querySelector('.title')?.innerText?.trim() || '';
    const typeLabel = row.querySelector('.essay-type')?.innerText?.trim() || '';

    // .authors is overloaded — same class for author names AND for "2019年6期" date.
    // Filter by date regex.
    const authorEls = Array.from(row.querySelectorAll('.author-area .authors'));
    const authors = authorEls.map(a => a.innerText.trim()).filter(t => t && !dateRe.test(t));
    const dateText = authorEls.map(a => a.innerText.trim()).find(t => dateRe.test(t)) || '';

    // Source = journal title for periodicals. For thesis use .thesis-uni, for conference use .conference-name.
    const journalRaw =
      row.querySelector('.periodical-title')?.innerText?.trim()
      || row.querySelector('.thesis-uni, [class*="thesis-title"]')?.innerText?.trim()
      || row.querySelector('.conference-name, [class*="conference-title"]')?.innerText?.trim()
      || '';
    const source = journalRaw.replace(/[《》]/g, '');

    const abstractEl = row.querySelector('.abstract-area');
    const summary = abstractEl
      ? abstractEl.innerText.replace(/^摘要[:：]?\s*/, '').trim()
      : '';

    return {
      n: i + 1,
      id,
      url: buildUrl(id),
      type: typeLabel,
      title,
      authors: authors.join('; '),
      source,
      date: dateText,
      summary: summary.slice(0, 300),
      reads: statByLabel(row, ['文摘阅读', '阅读']),
      downloads: statByLabel(row, ['下载']),
      citations: statByLabel(row, ['被引']),
      exports: statByLabel(row, ['导出题录'])
    };
  });

  // Total count: "[class*='total']" → "找到550,904条文献"
  const totalText = document.querySelector('[class*="total"]')?.innerText || '';
  const totalMatch = totalText.match(/([\d,]+)/);

  const activePage = document.querySelector('.pager.active')?.innerText?.trim() || '1';
  const pagerEls = Array.from(document.querySelectorAll('.bottom-pagination .pager'));
  const lastNum = pagerEls.map(p => parseInt(p.innerText, 10)).filter(n => !isNaN(n)).pop();

  return {
    query,
    total: totalMatch ? totalMatch[1] : '0',
    page: lastNum ? `${activePage}/${lastNum}+` : activePage,
    results
  };
}
```

### 3. Report

```
搜索万方 "$ARGUMENTS"：共 {total} 条（第 {page} 页）。

1. [{type}] {title}
   作者：{authors} | 来源：{source} | 日期：{date}
   摘要：{summary}
   阅读：{reads} | 下载：{downloads} | 被引：{citations} | 导出：{exports}
   URL: {url}

2. ...
```

If `total` is 0, suggest `/wanfang-advanced-search` for field-scoped search (Wanfang's relevance ranking penalizes free-text mismatches more than CNKI's).

If the top results look like introductory / popular-science articles (common for broad terms like "深度学习" / "区块链"), proactively offer an advanced-search refinement (e.g. add `年份=2020-2025` and `刊名=` a known core journal).

### 4. Follow-up: open a paper

The title is a `<span>`, not an anchor, so clicking won't navigate predictably. Use `mcp__chrome-devtools__navigate_page` with `results[N-1].url` (already synthesized from the paper id) directly.

## Resource-type variant

The same `.normal-list` container is reused across `/paper`, `/thesis`, `/conference`, `/patent`, `/standard`. Per-row fields that may differ:

| Field | `/paper` (期刊) | `/thesis` (学位) | `/conference` (会议) |
|-------|------------------|--------------------|------------------------|
| Source | `.periodical-title` | `.thesis-uni` (授位单位) | `.conference-name` |
| Date format | `2019年6期` | `2024` (单年份) | `2024-05-12` 或会议名内嵌 |
| `.essay-type` | `期刊论文` | `学位论文` | `会议论文` |

The script above tries periodical → thesis → conference selectors in order; works for all three. If you add a new route, append to the OR chain.

## Captcha detection

Wanfang uses Geetest (滑块拼图) and occasionally a character captcha. Check `.geetest_panel_box` / `.geetest_holder` / `#captcha-wrap`. Only treat as a real block when `getBoundingClientRect().top >= 0 && offsetParent !== null` — Geetest preloads its DOM offscreen.

## Verified selectors (2026-06-16, `/paper` route)

| Element | Selector | Notes |
|---------|----------|-------|
| Result item | `.normal-list` | One per paper |
| Title | `.title` | Plain `<span>`, no link |
| Paper id | `.title-id-hidden` | Format `{type}_{tail}` e.g. `periodical_szyxsj201906017` |
| Detail URL | synthesized `https://d.wanfangdata.com.cn/{type}/{tail}` | Not in DOM |
| Resource type tag | `.essay-type` | 期刊论文 / 学位论文 / 会议论文 / 专利 / 标准 |
| Authors | `.author-area .authors` (filter out `^\d{4}年`) | Same class is overloaded with date |
| Journal | `.periodical-title` (strip `《》`) | Periodical route |
| Date | `.author-area .authors` matching `^\d{4}年` | E.g. "2019年6期" |
| Abstract | `.abstract-area` (strip `^摘要：?`) | First child label says "摘要：" |
| Stats | `.stat-item` filtered by text prefix | `下载` / `文摘阅读` / `被引` / `导出题录`; note `.stat-item.download` appears twice (下载 / 第三方链接) |
| Total count | `[class*="total"]` | innerText "找到550,904条文献" |
| Current page | `.pager.active` | |
| Pagination range | `.bottom-pagination .pager` | innerText is page number; Wanfang caps visible pagers around 7 |
| Geetest captcha | `.geetest_panel_box`, `.geetest_holder` | gated by `top>=0 && offsetParent` |
| Checkbox | `.wf-checkbox input[type=checkbox]` | For batch-export selection (see wanfang-export) |

## Tool calls: 2 (navigate + evaluate_script)
