---
name: wanfang-search
description: Search Wanfang Data (万方数据) for papers by keyword. Use when the user wants to find Chinese academic papers / theses / conference proceedings on a topic.
argument-hint: "[search keywords]"
---

# Wanfang Basic Search

> selectors-verified: pending — first-draft selectors based on the current s.wanfangdata.com.cn layout. Open Chrome DevTools and cross-check the table at the end of this file before relying on results in bulk.

Search Wanfang for papers using keyword(s). Returns result count and structured result list (titles, URLs, authors, journal/source, date, type) in a single call.

## Arguments

$ARGUMENTS contains the search keyword(s) in Chinese or English.

## Steps

### 1. Navigate

Use `mcp__chrome-devtools__navigate_page` → `https://s.wanfangdata.com.cn/paper?q={encoded keywords}`

URL-encode the query (`encodeURIComponent`). You can also navigate to the bare `https://s.wanfangdata.com.cn/paper` and fill the input, but direct URL is faster and avoids one captcha trigger.

### 2. Wait + extract results (single evaluate_script, NO wait_for)

Replace `YOUR_KEYWORDS` with the actual search terms:

```javascript
async () => {
  const query = "YOUR_KEYWORDS";

  // Wait for result list (Vue SPA — DOM appears asynchronously)
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('.normal-list, .ResultListItem, [class*="result-item"]')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  // Captcha check: Wanfang uses Geetest slider (id=geetest_panel_box) or char captcha
  const gt = document.querySelector('.geetest_panel_box, .geetest_holder, #captcha-wrap');
  if (gt && gt.getBoundingClientRect().top >= 0 && gt.offsetParent !== null) {
    return { error: 'captcha', hint: '万方滑块/字符验证码出现，请在 Chrome 中手动完成' };
  }

  // Extract results — Wanfang result item carries either .normal-list or .ResultListItem
  const items = document.querySelectorAll('.normal-list, .ResultListItem, [class*="result-item"]');
  const results = Array.from(items).map((row, i) => {
    const titleEl = row.querySelector('.title a, h3 a, [class*="title"] a');
    const authors = Array.from(row.querySelectorAll('.author a, [class*="author"] a, [class*="author"] span'))
      .map(a => a.innerText?.trim()).filter(Boolean);
    const source = row.querySelector('.source a, [class*="source"] a, [class*="journal"] a')?.innerText?.trim() || '';
    const date = row.querySelector('.date, [class*="date"], [class*="year"]')?.innerText?.trim() || '';
    const summary = row.querySelector('.summary, [class*="abstract"], [class*="summary"]')?.innerText?.trim() || '';
    const typeLabel = row.querySelector('.type, [class*="resource-type"], [class*="doc-type"]')?.innerText?.trim() || '';
    const cite = row.querySelector('[class*="cite"], [class*="quoted"]')?.innerText?.trim() || '';
    const dl = row.querySelector('[class*="download"]')?.innerText?.trim() || '';
    return {
      n: i + 1,
      title: titleEl?.innerText?.trim() || '',
      href: titleEl?.href || '',
      authors: authors.join('; '),
      source,
      date,
      type: typeLabel,
      summary: summary.slice(0, 300),
      citations: cite,
      downloads: dl
    };
  });

  // Total / pagination — Wanfang shows count in .search-result-total or .total-num
  const totalText =
    document.querySelector('.search-result-total, .total-num, [class*="result-count"]')?.innerText || '';
  const totalMatch = totalText.match(/([\d,]+)/);

  const pageMark =
    document.querySelector('.el-pagination .number.active, .pagination .active, .current-page')?.innerText
    || '1';
  const pageTotal =
    document.querySelector('.el-pagination .number:last-of-type, .pagination .last-page')?.innerText
    || '';

  return {
    query,
    total: totalMatch ? totalMatch[1] : '0',
    page: pageTotal ? `${pageMark}/${pageTotal}` : pageMark,
    results
  };
}
```

### 3. Report

```
搜索万方 "$ARGUMENTS"：共 {total} 条（{page}）。

1. [{type}] {title}
   作者：{authors} | 来源：{source} | 日期：{date}
   摘要：{summary}
   被引：{citations} | 下载：{downloads}

2. ...
```

If `total` is 0, suggest the user switch to `/wanfang-advanced-search` for field-scoped search (Wanfang's relevance ranking is sensitive to exact terms).

### 4. Follow-up: open a paper

When the user wants the detail or PDF of paper N, use `navigate_page` with `results[N-1].href` directly. Do **not** click — Wanfang opens links in new tabs (the agent then has to do `list_pages` + `select_page`).

## Captcha detection

Wanfang uses Geetest (滑块拼图). Check `.geetest_panel_box` (and `.geetest_holder` / `#captcha-wrap` for char captchas).
Only return `error: 'captcha'` when the element is on-screen (`top >= 0`) AND attached to layout (`offsetParent !== null`) — Geetest preloads its DOM offscreen.

## Verified selectors (first-draft, please verify)

| Element | Selector candidates | Notes |
|---------|---------------------|-------|
| Result item | `.normal-list`, `.ResultListItem`, `[class*="result-item"]` | One per paper; pick whichever the current page uses |
| Title link | `.title a`, `h3 a`, `[class*="title"] a` | href goes to `d.wanfangdata.com.cn/{type}/{id}` |
| Authors | `.author a`, `[class*="author"] a/span` | Multiple |
| Source/journal | `.source a`, `[class*="source"] a`, `[class*="journal"] a` | Journal name |
| Date / year | `.date`, `[class*="date"]`, `[class*="year"]` | |
| Abstract preview | `.summary`, `[class*="abstract"]`, `[class*="summary"]` | Truncated |
| Resource type tag | `.type`, `[class*="resource-type"]`, `[class*="doc-type"]` | 期刊/学位/会议/专利/标准… |
| Total count | `.search-result-total`, `.total-num`, `[class*="result-count"]` | text "共 X 条" |
| Pagination | `.el-pagination .number.active` (Element UI) | Wanfang frontend uses Element UI / Element Plus |
| Geetest captcha | `.geetest_panel_box`, `.geetest_holder` | Only active when `getBoundingClientRect().top >= 0 && offsetParent` |

## Tool calls: 2 (navigate + evaluate_script)
