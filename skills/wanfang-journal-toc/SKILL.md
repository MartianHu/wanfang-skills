---
name: wanfang-journal-toc
description: Browse the table of contents of a specific Wanfang journal issue. Use when the user wants to see what was published in a given year/issue of a journal.
argument-hint: "[journal name] [year] [issue]    e.g. 计算机学报 2025 01"
---

# Wanfang Journal Table of Contents

> selectors-verified: pending — first-draft selectors.

Open a Wanfang journal's specific year/issue and return the article list.

## Arguments

`$ARGUMENTS` = `{journal_name} {year} {issue}`. All three required.

- `journal_name`: Chinese name; if you only have an English title, resolve via `wanfang-journal-search` first.
- `year`: 4-digit year.
- `issue`: zero-padded issue number (`01`, `02`, …, `12`).

## Steps

### 1. Resolve journal URL

If the agent doesn't already have the journal detail URL, call `wanfang-journal-search "$journal_name"` and pick the top match.

### 2. Navigate to issue

Wanfang journal pages have a sidebar with year/issue selectors. Two strategies:

- **Direct URL** (preferred when known): `https://c.wanfangdata.com.cn/perio/{cnki_id}/{year}/{issue}`. The `{cnki_id}` is the path tail of the journal URL (e.g. `jsjxb` for 计算机学报).
- **In-page navigation**: navigate to journal URL, then click year then issue via evaluate_script.

Try direct URL first; if the page shows "未找到" or the article list is empty, fall back to in-page navigation.

### 3. Extract (single evaluate_script)

```javascript
async () => {
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('[class*="paper-list"], [class*="issue-papers"], [class*="article-list"], .normal-list')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  // Issue meta — try to read the header that names the current year/issue
  const issueHeader =
    document.querySelector('[class*="issue-title"], [class*="current-issue"], .issue-info')?.innerText?.trim() || '';

  const items = document.querySelectorAll(
    '[class*="paper-list"] [class*="item"], [class*="article-item"], .normal-list, [class*="result-item"]'
  );

  const papers = Array.from(items).map((row, i) => {
    const titleEl = row.querySelector('.title a, h3 a, [class*="title"] a');
    const authors = Array.from(row.querySelectorAll('.author a, [class*="author"] a, [class*="author"] span'))
      .map(a => a.innerText.trim()).filter(Boolean);
    const pages = (row.innerText.match(/页码[::\s]*([\d\-–]+)/) || [])[1] || '';
    return {
      n: i + 1,
      title: titleEl?.innerText?.trim() || '',
      href: titleEl?.href || '',
      authors: authors.join('; '),
      pages
    };
  });

  return {
    issueHeader,
    url: location.href,
    count: papers.length,
    papers
  };
}
```

### 4. Report

```
## {journal_name} {year}年第{issue}期 — 目录（{count} 篇）

1. {title}
   作者：{authors} | 页码：{pages}

2. ...

URL: {url}
```

## Verified selectors (first-draft)

| Element | Selector candidates |
|---------|---------------------|
| Issue header | `[class*="issue-title"]`, `[class*="current-issue"]`, `.issue-info` |
| Article items | `[class*="paper-list"] [class*="item"]`, `[class*="article-item"]`, `.normal-list`, `[class*="result-item"]` |
| Title link | `.title a`, `h3 a`, `[class*="title"] a` |
| Authors | `.author a`, `[class*="author"] a/span` |

## Tool calls: 2-3 (optional journal-search + navigate + evaluate_script)
