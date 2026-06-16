---
name: wanfang-journal-index
description: Pull a Wanfang journal's core-indexing status (北大核心/CSSCI/CSCD/CSTPCD/SCI/EI/AMI...) and key metrics (中信所影响因子 / 篇均被引次数 / 文献量) plus publisher/sponsor/ISSN/CN. Use when the user asks whether a journal is core, asks for its impact factor, or asks about its publishing status.
argument-hint: "[journal name or journal detail URL]"
---

# Wanfang Journal Indexing & Metrics

> selectors-verified: 2026-06-16 against `c.wanfangdata.com.cn/magazine/{id}`. The page is a Vue SPA; values land in `.details .detail-item` (label-value pairs) and `.metric-item` (numeric metrics).

Open a Wanfang journal detail page and pull its indexing + impact section.

## Arguments

`$ARGUMENTS`:
- Journal name → resolve via `wanfang-journal-search` first (call it; pick top exact match by name or by ISSN if supplied).
- A direct journal URL (e.g. `https://c.wanfangdata.com.cn/magazine/jsjxb`) → navigate directly.

## Steps

### 1. Resolve URL

- If `$ARGUMENTS` already starts with `https://c.wanfangdata.com.cn/magazine/` → use it.
- Otherwise call `wanfang-journal-search "$ARGUMENTS"`, take the top result's URL.

### 2. Navigate

`navigate_page` → resolved URL.

### 3. Extract (single evaluate_script)

```javascript
async () => {
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('h1') && document.querySelector('.details .detail-item')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  const gt = document.querySelector('.geetest_panel_box, .geetest_holder, #captcha-wrap');
  if (gt && gt.getBoundingClientRect().top >= 0 && gt.offsetParent !== null) {
    return { error: 'captcha' };
  }

  // Title — <h1> contains "{name} {tag1}{tag2}..." with tags concatenated and no spaces.
  // Strip the tag concat to recover the plain name.
  const h1 = document.querySelector('h1')?.innerText?.trim() || '';
  const tagsText = Array.from(document.querySelectorAll('.tag'))
    .map(t => t.innerText.trim()).filter(Boolean);
  const tagsConcat = tagsText.join('');
  const name = tagsConcat && h1.endsWith(tagsConcat) ? h1.slice(0, -tagsConcat.length).trim() : h1;

  // Alt names — first .info-section direct child whose text starts with ASCII letter
  // (covers English / Korean / Japanese journal names).
  const altNameEl = Array.from(document.querySelectorAll('.info-section > div, .info-section > p, .info-section > span'))
    .find(el => /^[A-Za-z]/.test(el.innerText.trim()) && el.innerText.trim().length < 200);
  const altNames = altNameEl?.innerText?.trim() || '';

  // Detail items: <div class="detail-item"><span class="label">主管单位：</span><span class="value" title="...">...</span>
  // .value has a `title` attribute holding the FULL untruncated text when displayed string is truncated.
  const details = {};
  document.querySelectorAll('.details .detail-item').forEach(it => {
    const lbl = it.querySelector('.label')?.innerText?.trim().replace(/[:：]/g, '').trim();
    const valEl = it.querySelector('.value');
    if (lbl && valEl) {
      const val = valEl.getAttribute('title') || valEl.innerText.trim();
      details[lbl] = val.replace(/\s+/g, ' ').trim();
    }
  });

  // Metrics — .metric-item with .number (value) + .desc (label).
  const metrics = {};
  document.querySelectorAll('.metric-item').forEach(m => {
    const num = m.querySelector('.number')?.innerText?.trim();
    const desc = m.querySelector('.desc')?.innerText?.trim();
    if (num && desc) metrics[desc] = num;
  });

  return {
    url: location.href,
    id: (location.pathname.match(/\/([^\/]+)$/) || [])[1] || '',
    name,
    altNames,
    indexing: tagsText,
    sponsor: details['主管单位'] || '',
    publisher: details['主办单位'] || '',
    publisherOrg: details['出版单位'] || '',
    issn: details['国际刊号'] || details['ISSN'] || '',
    cn: details['国内刊号'] || details['CN'] || '',
    frequency: details['出版周期'] || details['刊期'] || '',
    paperCount: metrics['文献量'] || '',
    avgCitations: metrics['篇均被引次数'] || '',
    citicImpact: metrics['中信所影响因子'] || '',
    // Whatever else surfaced — pass through so the agent can mention unrecognized fields.
    allDetails: details,
    allMetrics: metrics
  };
}
```

### 4. Report

```
## {name} ({altNames})

**收录：** {indexing 用 " | " 连接}
**主管：** {sponsor}
**主办：** {publisher}
{若有} **出版：** {publisherOrg}
**ISSN:** {issn} | **CN:** {cn} | **刊期：** {frequency}

**文献量：** {paperCount}
**篇均被引：** {avgCitations}
**中信所影响因子：** {citicImpact}

URL: {url}
```

Skip empty fields silently.

If the user asked specifically "是不是 SCI / SSCI / CSSCI", check whether the matching short tag appears in `indexing`. Be precise: Wanfang lists `SCI` for SCI-indexed, `CSSCI` for CSSCI, `CSCD核心` for CSCD core. A journal labeled `CSCD核心` is in CSCD's core list (not the extended list). Do NOT fabricate ranks (Q1/Q2/T1/T2) — those don't appear on this page.

Also: **Wanfang does NOT publish CCF ranking**. If the user asks "is this CCF A/B/C", say so and point to https://www.ccf.org.cn/ccftj/ instead of guessing.

### 5. Follow-up

- `/wanfang-journal-toc {name} {year} {issue}` — browse a specific issue's TOC.
- `/wanfang-advanced-search 刊名={name}` — search papers in this journal.

## Captcha detection

Same as `wanfang-search`.

## Resource-type note

This SKILL.md targets `c.wanfangdata.com.cn/magazine/*`. The `/thesis/*` (学位论文) and `/conference/*` (会议) detail pages on the same `c.` host use a different layout — they don't have a "core indexing" concept, so this skill doesn't apply there.

## Verified selectors (2026-06-16, `/magazine` route)

| Field | Selector | Notes |
|-------|----------|-------|
| Title | `h1` (strip trailing concatenated tags) | Form: `{name}{tag1}{tag2}...` — strip via `endsWith(tagsConcat)` |
| Alt names | `.info-section > * ` filtered by `^[A-Za-z]` | English + Korean glued together |
| Indexing tags | `.tag` (non-empty innerText) | `.tags` (plural) is a wrapper; ignore. Also: the `tag-wrap` group containing the heading-h1 tags has empty-innerText siblings — skip those |
| Detail rows | `.details .detail-item` | Each has `.label` + `.value`; **use `.value.title` attr** for untruncated text |
| Metric cards | `.metric-item` | Each has `.number` (value) + `.desc` (label) — note: label is BELOW number visually |
| 主管单位 | detail label "主管单位" | Single string, multiple orgs separated by `,` in title attr |
| 主办单位 | detail label "主办单位" | Same as above |
| 出版单位 | detail label "出版单位" | May be hidden behind "查看更多"; absent on some pages |
| 国际刊号 / ISSN | detail label "国际刊号" | |
| 国内刊号 / CN | detail label "国内刊号" | |
| 出版周期 | detail label "出版周期" | 月刊 / 双月刊 / 季刊 / 半月刊 etc |
| 文献量 | metric desc "文献量" | Total published count |
| 篇均被引次数 | metric desc "篇均被引次数" | Average citations per article |
| 中信所影响因子 | metric desc "中信所影响因子" | Format `3.205 (1/60)` — value (rank/total in subject) |
| Geetest captcha | `.geetest_panel_box`, `.geetest_holder` | |

## Tool calls: 2-3 (optional journal-search + navigate + evaluate_script)
