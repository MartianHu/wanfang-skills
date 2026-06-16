---
name: wanfang-navigate-pages
description: Paginate or change sort order on a Wanfang search results page. Supports next / previous / specific page N, and sort by 相关度 / 出版时间 / 被引频次 in asc or desc direction. Use when the user wants to navigate within an existing search instead of issuing a new one.
argument-hint: "[next|previous|page N|sort by relevance|sort by date asc|sort by date desc|sort by citations]"
---

# Wanfang Navigate Pages

> selectors-verified: 2026-06-16. Confirmed both URL-driven and click-driven control work; URL-driven is the preferred path (deterministic, no click-timing).

Move within a Wanfang search results page set, or change sort order, **without re-issuing the query**.

## How Wanfang represents page / sort in the URL

| Concern | Param | Format | Notes |
|---------|-------|--------|-------|
| Page | `p=N` | Plain integer (1-based) | Default `p=1` if absent |
| Sort | `o={"field":"...","order":0|1}` | URL-encoded JSON object | `field` is Chinese name (相关度/出版时间/被引频次); `order` 0=asc, 1=desc |

So the entire navigation state is in the URL — `mcp__chrome-devtools__navigate_page` is the most reliable control.

## Arguments

`$ARGUMENTS` is one of:

| 输入 | 行为 | 实现 |
|------|------|------|
| `next` / `下一页` | 下一页 | `p` += 1 |
| `previous` / `上一页` | 上一页 | `p` −= 1, floor at 1 |
| `page N` / `第 N 页` | 跳到第 N 页 | `p` = N |
| `sort by relevance` / `相关度` | 按相关度 | `o={"field":"相关度","order":1}` |
| `sort by date` / `时间` / `出版时间` | 按出版时间倒序 | `o={"field":"出版时间","order":1}` |
| `sort by date asc` / `时间正序` | 按出版时间正序 | `o={"field":"出版时间","order":0}` |
| `sort by citations` / `被引` | 按被引频次倒序 | `o={"field":"被引频次","order":1}` |

Wanfang does **NOT** expose a "sort by downloads" tab on most routes (unlike CNKI). If asked, say so honestly.

## Steps

### 1. Verify

Same precondition as `wanfang-parse-results` Step 1 — current URL must be on a Wanfang search route.

### 2. Build the target URL

```javascript
const u = new URL(location.href);
switch (action) {
  case 'next':
    u.searchParams.set('p', String((parseInt(u.searchParams.get('p') || '1', 10)) + 1));
    break;
  case 'previous':
    u.searchParams.set('p', String(Math.max(1, (parseInt(u.searchParams.get('p') || '1', 10)) - 1)));
    break;
  case 'page:N':
    u.searchParams.set('p', String(N));
    break;
  case 'sort:relevance':
    u.searchParams.set('o', JSON.stringify({field: '相关度', order: 1}));
    u.searchParams.set('p', '1');
    break;
  case 'sort:date':
    u.searchParams.set('o', JSON.stringify({field: '出版时间', order: 1}));
    u.searchParams.set('p', '1');
    break;
  case 'sort:date_asc':
    u.searchParams.set('o', JSON.stringify({field: '出版时间', order: 0}));
    u.searchParams.set('p', '1');
    break;
  case 'sort:citations':
    u.searchParams.set('o', JSON.stringify({field: '被引频次', order: 1}));
    u.searchParams.set('p', '1');
    break;
}
const targetUrl = u.toString();
```

Sort changes reset to `p=1` (otherwise the user might land past the last page after re-ordering).

### 3. Navigate

`mcp__chrome-devtools__navigate_page` → `targetUrl`.

### 4. Re-extract

Immediately invoke `wanfang-parse-results` to get the new page's structured results.

### 5. Report

Identify what changed first, then the new table:

```
已切换：出版时间倒序 + 第 2 页。
共 {total} 条。
1. ...
```

## Click-driven fallback

If for some reason URL-driven navigation fails (rare, but might happen if Wanfang adds CSRF tokens), fall back to clicking the in-page controls. Click selectors:

| Action | Click target | Notes |
|--------|--------------|-------|
| Next page | `.bottom-pagination .next` | Empty-text span with an arrow icon |
| Previous page | `.bottom-pagination .prev` | Same |
| Page N | `.bottom-pagination .pager` with `innerText === 'N'` | Only N=current±3 visible at once (Wanfang shows 7 page links); if N is out of visible range, prefer URL |
| Sort tab | `.sort-area .sort-item` with `innerText === '相关度' / '出版时间' / '被引频次'` | **Clicking the already-active tab toggles direction** (asc ↔ desc) |

`.sort-item.down` = currently active, descending direction (Wanfang uses `.down` to mean "active+desc"; an `.up` modifier appears when ascending).

## Captcha detection

Same as `wanfang-search`. After navigation, the parse-results extractor runs the same Geetest guard.

## Verified selectors (2026-06-16)

| Element | Selector | Notes |
|---------|----------|-------|
| Pagination wrapper | `.bottom-pagination` | innerText is concatenated page numbers (e.g. "1234567") — don't try to parse, use the children |
| Prev / next | `.bottom-pagination .prev` / `.next` | Plain spans; clickable |
| Page number | `.bottom-pagination .pager` | `innerText` is the page number; visible range capped at 7 |
| Active page | `.bottom-pagination .pager.active` | |
| Sort wrapper | `.sort-area` | |
| Sort tab | `.sort-area .sort-item` | Each contains `<span>label</span><i class="sort-icon"></i>` |
| Active sort | `.sort-area .sort-item.down` (desc) or `.up` (asc) | |

## Tool calls: 2 (navigate + wanfang-parse-results)
