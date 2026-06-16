---
name: wanfang-journal-toc
description: Browse the table of contents of a specific Wanfang journal issue (titles, authors, page ranges, section headers, synthesized detail URLs). Use when the user wants to see what was published in a given year/issue of a journal.
argument-hint: "[journal name] [year] [issue]    e.g. 计算机学报 2024 02"
---

# Wanfang Journal Table of Contents

> selectors-verified: 2026-06-16 against `c.wanfangdata.com.cn/magazine/{id}?publishYear=&issueNum=`. Articles live in `.magazine-paper-box > .magazine-paper-row > .periodical-list-item`; section headers in `.magazine-paper-box > .magazine-paper-column`.

Open a Wanfang journal's specific year/issue and return the article list with synthesized detail URLs (so each article is one click away via `/wanfang-paper-detail`).

## Arguments

`$ARGUMENTS` = `{journal_name_or_id} {year} {issue}`. All three required.

- `journal_name_or_id`:
  - Chinese name → resolve via `wanfang-journal-search` first to get the magazine id.
  - Or pass the magazine id directly (e.g. `jsjxb` for 计算机学报).
- `year`: 4-digit (e.g. `2024`).
- `issue`: 1-2 digit issue number (`1`/`01` → both accepted; zero-padded to 2 chars internally).

## Steps

### 1. Resolve magazine id

If the input is the Chinese name, call `wanfang-journal-search "{name}"` first and pull `id` from the top result. Otherwise use the input as-is.

### 2. Navigate

`mcp__chrome-devtools__navigate_page` → `https://c.wanfangdata.com.cn/magazine/{id}?publishYear={year}&issueNum={issue:02d}&page=1&isSync=0`.

Year goes in `publishYear`, issue goes in `issueNum` zero-padded to 2 digits. The `isSync=0` is required (omitting it sometimes shows the latest issue instead).

### 3. Extract (single evaluate_script)

```javascript
async () => {
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('.periodical-list-item')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  const gt = document.querySelector('.geetest_panel_box, .geetest_holder, #captcha-wrap');
  if (gt && gt.getBoundingClientRect().top >= 0 && gt.offsetParent !== null) {
    return { error: 'captcha' };
  }

  const url = new URL(location.href);
  const magazineId = location.pathname.split('/').filter(Boolean).pop() || '';
  const year = url.searchParams.get('publishYear') || '';
  const issue = (url.searchParams.get('issueNum') || '').padStart(2, '0');
  const pageNum = parseInt(url.searchParams.get('page') || '1', 10);

  // Iterate the issue layout — alternates between .magazine-paper-column (section heading)
  // and .magazine-paper-row (article). Carry the section heading forward.
  const articles = [];
  let currentSection = '';
  let seqOffset = (pageNum - 1) * 10; // page 1 starts at 1, page 2 starts at 11, etc.
  let pageLocalSeq = 0;
  document.querySelectorAll('.magazine-paper-box > *').forEach(node => {
    if (node.classList.contains('magazine-paper-column')) {
      const t = node.innerText.trim();
      if (t) currentSection = t;
    } else if (node.classList.contains('magazine-paper-row')) {
      const item = node.querySelector('.periodical-list-item');
      if (!item) return;
      pageLocalSeq += 1;
      const globalSeq = seqOffset + pageLocalSeq;

      const title = item.querySelector('.periotitle')?.innerText?.trim() || '';
      const authors = item.querySelector('.author')?.innerText?.trim() || '';
      const page = item.querySelector('.page')?.innerText?.trim() || '';

      // Paper id pattern: {magazine_id}{yyyy}{mm}{seq:03d}. Confirmed for 期刊 routes;
      // does NOT apply to thesis/conference/patent — those use their own id systems.
      const paperId = magazineId && year && issue
        ? `${magazineId}${year}${issue}${String(globalSeq).padStart(3, '0')}`
        : '';
      const paperUrl = paperId ? `https://d.wanfangdata.com.cn/periodical/${paperId}` : '';

      const stat = (lbl) => {
        const el = Array.from(item.querySelectorAll('.stat-item')).find(s => s.innerText.startsWith(lbl));
        return el ? (el.innerText.match(/([\d,]+)/) || [])[1] || '' : '';
      };

      articles.push({
        n: globalSeq,
        section: currentSection,
        title,
        authors,
        page,
        paperId,
        paperUrl,
        reads: stat('文摘阅读'),
        downloads: stat('下载'),
        citations: stat('被引'),
        exports: stat('导出题录')
      });
    }
  });

  // Issue header + total — both live in body text
  const bodyText = document.body.innerText;
  const issueHeader = (bodyText.match(/\d{4}年\s*\d+\s*期/) || [])[0] || `${year}年${parseInt(issue,10)}期`;
  const total = (bodyText.match(/共\s*(\d+)\s*条文献/) || [])[1] || String(articles.length);

  return {
    url: location.href,
    magazine: magazineId,
    year, issue,
    issueHeader,
    totalArticles: parseInt(total, 10),
    page: pageNum,
    articlesOnPage: articles.length,
    hasMorePages: articles.length === 10 && parseInt(total, 10) > seqOffset + articles.length,
    articles
  };
}
```

### 4. Multi-page handling

The issue page shows **10 articles per page** by default. If `hasMorePages` is true, navigate to `&page=2` (and 3, …) and concatenate. Always wait for `.periodical-list-item` between pages.

Don't auto-paginate beyond 5 pages without asking the user — some issues (yearbook-style) have 100+ articles.

### 5. Report

Group by section heading when sections exist:

```
## {magazine} {issueHeader} 目录（共 {totalArticles} 篇）

{若有 section} === {section} ===
N. {title}
   作者：{authors} | 页码：{page}
   阅读：{reads} | 下载：{downloads} | 被引：{citations}
   URL: {paperUrl}

...
```

### 6. Follow-up

- "看第 N 篇的详情" → `/wanfang-paper-detail {articles[N-1].paperUrl}`
- "把整期推到 Zotero" → `/wanfang-export zotero` (batch from this page)

## Paper id synthesis — caveats

The `{magazine_id}{yyyy}{mm}{seq:03d}` pattern is verified for **periodical** issues with normal 1-2 digit issue numbers and < 1000 articles per issue. Known edge cases that may break the formula:

- **Yearbook-only periodicals** with no issueNum (annual journals) — try `issueNum=01`.
- **Magazine ids with internal hyphens** (e.g. `jsjkxjsxb-e`) — still concatenate without separator: `jsjkxjsxb-e202401001`.
- **Older issues** (pre-2000) — some have 2-digit seq instead of 3-digit. If `/wanfang-paper-detail` 404s on the synthesized URL, fall back to clicking the title in Chrome and reading the detail URL from the new tab.

If a synthesized URL hits "很遗憾，没有找到您要的资源", report the failure with the attempted URL — don't silently swap it.

## Captcha detection

Same as `wanfang-search`.

## Verified selectors (2026-06-16, `/magazine/{id}?publishYear=&issueNum=` route)

| Element | Selector | Notes |
|---------|----------|-------|
| Outer wrapper | `.normal-list.periodical-list` | One wrapper per issue page (not per article) |
| Per-issue box | `.magazine-paper-box` | Direct children alternate header / row |
| Section header | `.magazine-paper-box > .magazine-paper-column` | Non-empty innerText = section title (e.g. "高性能计算"); empty span = no section |
| Article row | `.magazine-paper-box > .magazine-paper-row > .periodical-list-item` | One per article |
| Title | `.periotitle` | **Different from search results** — search uses `.title`, TOC uses `.periotitle` |
| Authors | `.author` | Comma-separated |
| Page range | `.page` | Format `251-265` |
| Stats | `.stat-item` filtered by prefix (`文摘阅读`/`下载`/`被引`/`导出题录`) | Hidden tooltip — uses standard prefix dispatch |
| Issue header | body regex `/\d{4}年\s*\d+\s*期/` | Not in a stable class |
| Total count | body regex `/共\s*(\d+)\s*条文献/` | |
| Pagination | `.bottom-pagination .pager` | 10 articles per page; `&page=N` URL controls |
| Paper id | **synthesized** `{magazine}{yyyy}{mm}{seq:03d}` | Not exposed in DOM — verified working for 期刊 route |
| Geetest captcha | `.geetest_panel_box`, `.geetest_holder` | |

## Tool calls: 2-4 (optional journal-search + navigate + evaluate_script; +1 per extra page)
