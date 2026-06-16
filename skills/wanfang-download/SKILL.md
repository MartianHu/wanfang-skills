---
name: wanfang-download
description: Download a Wanfang paper's full-text file (PDF or CAJ — Wanfang picks one based on what's available). Requires the user to be logged in to Wanfang individually or via institutional IP. **User-trigger only — never auto-download from the researcher agent.**
argument-hint: "[paper URL — optional if already on a detail page]"
---

# Wanfang Paper Download

> selectors-verified: 2026-06-16 against `d.wanfangdata.com.cn/periodical/*`. The download button is a real `<a href="...">` element — no click needed, the href can be read directly and navigated to.

Trigger the download of a Wanfang paper's full-text. Wanfang serves it as PDF or CAJ depending on what the publisher uploaded; you don't get to choose per-call.

## Preconditions

1. Logged into Wanfang individually OR on an institutional IP. Check: visit `https://d.wanfangdata.com.cn/periodical/{any-id}` and confirm the top-right shows a user name (e.g. `martianhu` or `{机构}图书馆`) rather than a `登录` link.
2. The paper offers a download (open-access or institution-subscribed). Wanfang renders the `<a class="download buttonItem">` regardless of access, but the resulting URL serves an error page when access is denied.
3. **The user explicitly said "下载" / "download" / "save the PDF".** Never auto-trigger.

## Arguments

`$ARGUMENTS` is optional:
- URL → navigate there first.
- Empty → assume the current Chrome tab is already a detail page.

## Steps

### 1. Navigate (if URL given)

`mcp__chrome-devtools__navigate_page` → supplied URL. Otherwise skip.

### 2. Read the download URL (single evaluate_script)

```javascript
async () => {
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('.download.buttonItem, .onlineRead.buttonItem')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  // Captcha
  const gt = document.querySelector('.geetest_panel_box, .geetest_holder, #captcha-wrap');
  if (gt && gt.getBoundingClientRect().top >= 0 && gt.offsetParent !== null) {
    return { status: 'captcha' };
  }

  // Login indicator — a 登录 link visible means not logged in (institution session expired)
  const loginLink = Array.from(document.querySelectorAll('a, span'))
    .find(el => el.innerText?.trim() === '登录' && el.offsetParent !== null);
  if (loginLink) {
    return { status: 'not_logged_in', hint: '请在 Chrome 里登录万方或确认机构 IP 有效后重试' };
  }

  // The download button is <a class="download buttonItem" href="https://oss.wanfangdata.com.cn/file/download/{shortType}_{id}.aspx" target="_blank">
  const dlAnchor = document.querySelector('a.download.buttonItem');
  if (!dlAnchor) {
    return { status: 'no_download', hint: '本文未提供下载按钮（可能不开放、付费或仅在线阅读）' };
  }

  const href = dlAnchor.href || dlAnchor.getAttribute('href');
  if (!href) {
    return { status: 'no_href', hint: '下载按钮存在但 href 为空——通常意味着需要付费或登录验证' };
  }

  return {
    status: 'ready',
    downloadUrl: href,
    title: document.querySelector('.detailTitle')?.innerText?.trim() || '',
    paperId: (location.pathname.match(/\/([^\/]+)$/) || [])[1] || ''
  };
}
```

### 3. Confirm with user before triggering

If `status === 'ready'`, show the URL and ask: "确认下载到默认下载目录吗？"

Only after explicit confirmation:

### 4. Trigger the download

`mcp__chrome-devtools__navigate_page` with `url: downloadUrl`.

Wanfang's `oss.wanfangdata.com.cn/file/download/*.aspx` responds with `Content-Disposition: attachment`, so Chrome will save the file to its default download folder rather than render it. The current tab navigates to the download URL but the page itself stays whatever the last loaded URL was (downloads don't replace page content).

### 5. Verify + report

Wait 2 seconds. Then:

- The file should appear in Chrome's default download folder:
  - Windows: `%USERPROFILE%\Downloads`
  - macOS: `~/Downloads`
  - Linux: `~/Downloads`
- The file name is `{shortType}_{id}.pdf` or `{shortType}_{id}.caj` depending on what Wanfang served.

Report to the user with the expected filename:

```
已触发下载：{title}
预期文件名：perio_jsjxb202402003.pdf 或 perio_jsjxb202402003.caj
默认目录：%USERPROFILE%\Downloads
URL: {downloadUrl}
```

If you have shell access on the user's machine and want to confirm, list the Downloads folder for files modified in the last minute:

```bash
# Windows PowerShell
Get-ChildItem "$env:USERPROFILE\Downloads" | Where-Object { $_.LastWriteTime -gt (Get-Date).AddMinutes(-1) }
```

## Status semantics

| Status | Meaning | Action |
|--------|---------|--------|
| `ready` | Logged in + download anchor has href | Confirm with user, then trigger |
| `not_logged_in` | 登录 link visible | Stop. Tell user how to log in. |
| `captcha` | Geetest panel up | Stop. Wait for user to solve. |
| `no_download` | No `.download.buttonItem` at all | Tell user the paper offers no download (may be online-read only or 原文传递). |
| `no_href` | Anchor exists but href empty | Likely paywall / sub-only. Tell user; suggest checking institution access. |

## URL pattern

Verified for periodicals:

```
https://oss.wanfangdata.com.cn/file/download/perio_{paperId}.aspx
```

Where:
- `perio` is the short-type prefix for periodical (NOT `periodical_` — Wanfang abbreviates here while keeping `periodical_` in `.title-id-hidden`).
- `paperId` is the magazine-prefixed id (e.g. `jsjxb202402003`).

For other resource types (thesis / conference / patent / standard), the prefix likely follows a similar shorthand (`thesis`, `conf`, `patent`, `std`) but **has not been verified yet**. **Always read the URL from the DOM** (`a.download.buttonItem[href]`) rather than synthesizing — it's a one-element read and survives whatever shorthand Wanfang uses internally.

## Captcha detection

Same as `wanfang-search`.

## Verified selectors (2026-06-16, `/periodical/*` detail page)

| Element | Selector | Notes |
|---------|----------|-------|
| 下载按钮 | `a.download.buttonItem` | Real anchor with `href` to oss.wanfangdata.com.cn — read href directly |
| 在线阅读按钮 | `a.onlineRead.buttonItem` | Has no href; JS handler. Different skill if needed. |
| 登录链接 | any `a`/`span` with `innerText === '登录'` and `offsetParent !== null` | Indicates not logged in |
| Logged-in identity | top bar contains user name + institution | Bonus signal for the "ready" path |
| Geetest captcha | `.geetest_panel_box`, `.geetest_holder` | |

## Tool calls

- 1 evaluate_script to read the download URL + status
- 1 navigate_page to trigger the download (after user confirms)
- Optional 1 Bash to verify the downloaded file landed
