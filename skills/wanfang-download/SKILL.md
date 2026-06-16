---
name: wanfang-download
description: Download a Wanfang paper's PDF or CAJ. Requires the user to be logged in to Wanfang (个人账号 or 机构 IP). Use when the user explicitly asks to download a paper. This skill is manual-trigger only — do NOT call it autonomously from the researcher agent.
argument-hint: "[paper URL — optional if already on the detail page]"
---

# Wanfang Paper Download

> selectors-verified: pending — first-draft selectors.

Click the PDF (or CAJ) download button on a Wanfang paper detail page. The actual file lands in Chrome's default download folder; this skill does not control where it goes — that's a Chrome setting.

## Preconditions

1. User must be logged in to Wanfang, OR the browser must be on an institutional IP that gives access.
2. The detail page must offer a download button — open-access papers always do; some require a subscription tier.
3. Only invoke when the user explicitly says "下载" / "download" / "save the PDF". Never auto-trigger.

## Arguments

`$ARGUMENTS` is optional:
- URL → navigate there first.
- Empty → assume already on detail page.

## Steps

### 1. Navigate (if URL given)

### 2. Check login + access (single evaluate_script)

```javascript
async () => {
  await new Promise(r => setTimeout(r, 600));

  // Login indicator — Wanfang shows 登录 link when logged out
  const loginLink = Array.from(document.querySelectorAll('a, [class*="login"]'))
    .find(a => a.innerText && a.innerText.trim() === '登录');
  if (loginLink && loginLink.offsetParent !== null) {
    return { status: 'not_logged_in', hint: '请在 Chrome 中登录万方或切到机构 IP 后重试' };
  }

  // Captcha check
  const gt = document.querySelector('.geetest_panel_box, .geetest_holder, #captcha-wrap');
  if (gt && gt.getBoundingClientRect().top >= 0 && gt.offsetParent !== null) {
    return { status: 'captcha' };
  }

  // Find PDF / CAJ buttons. Wanfang labels them with text 在线阅读 / 下载 / PDF下载 / CAJ下载
  const buttons = Array.from(document.querySelectorAll('a, button'));
  const findBtn = (label) =>
    buttons.find(b => b.innerText && b.innerText.replace(/\s/g, '').includes(label) && b.offsetParent !== null);

  const pdfBtn = findBtn('PDF下载') || findBtn('PDF') || findBtn('下载');
  const cajBtn = findBtn('CAJ下载') || findBtn('CAJ');
  const onlineBtn = findBtn('在线阅读');

  return {
    status: 'ready',
    hasPdf: !!pdfBtn,
    hasCaj: !!cajBtn,
    hasOnline: !!onlineBtn,
    title: document.querySelector('h1, [class*="title"]')?.innerText?.trim() || ''
  };
}
```

If status is `not_logged_in` or `captcha`, stop and tell the user — do **not** keep clicking.

### 3. Click download (second evaluate_script)

```javascript
async () => {
  const format = "YOUR_FORMAT"; // "pdf" (default) or "caj"
  const buttons = Array.from(document.querySelectorAll('a, button'));
  const findBtn = (label) =>
    buttons.find(b => b.innerText && b.innerText.replace(/\s/g, '').includes(label) && b.offsetParent !== null);

  let btn;
  if (format === 'caj') {
    btn = findBtn('CAJ下载') || findBtn('CAJ');
  } else {
    btn = findBtn('PDF下载') || findBtn('PDF') || findBtn('下载');
  }

  if (!btn) return { error: `${format.toUpperCase()} 下载按钮未找到，可能本文不提供该格式` };

  btn.scrollIntoView({ block: 'center' });
  btn.click();

  return { ok: true, clicked: btn.innerText.trim() };
}
```

### 4. Wait + report

After click, wait ~3 seconds. Wanfang may either:
- Start direct download (Chrome download bar appears) — best case.
- Open a popup window asking for membership / pay — alert the user.
- Show a "您今天的下载次数已达上限" toast — alert the user.

Either way, report what happened. If a new tab opens (downloads sometimes do), use `list_pages` to find and inspect it.

```
已点击 PDF 下载。请在 Chrome 下载栏 / 下载文件夹中确认 "{title}.pdf"。
```

## Default download folder

Chrome's default download path is OS-specific:

- Windows: `%USERPROFILE%\Downloads`
- macOS: `~/Downloads`
- Linux: `~/Downloads`

You can override it in `chrome://settings/downloads`. The skill does **not** read this setting — just remind the user.

## Verified selectors (first-draft)

| Element | Heuristic |
|---------|-----------|
| Login indicator | An `<a>` or `[class*="login"]` whose visible text equals "登录" |
| Download buttons | Any visible `<a>` or `<button>` whose innerText contains "PDF下载", "CAJ下载", "下载", "在线阅读" |
| Captcha | Same as wanfang-search |

## Tool calls: 2-3 (optional navigate + check + click)
