---
name: wanfang-export
description: Export a Wanfang paper's citation in 9 formats (GB/T 7714 / MLA / APA / EndNote / BibTeX / RefWorks / NoteExpress / XML / GB/T 7714 long-form with abstract), or push to a locally-running Zotero. Use when the user wants to "save this to Zotero", "give me the citation", or "导出引用".
argument-hint: "[zotero|gbt7714|mla|apa|endnote|bibtex|refworks|noteexpress|xml]  (default: zotero)"
---

# Wanfang Export

> selectors-verified: 2026-06-16 against `d.wanfangdata.com.cn/periodical/*`. Single-paper export only; **batch export from search results is NOT yet verified** — call it out if user asks for it.

The "引用" panel on a Wanfang detail page is **rendered in-place** (not a modal popup) and shows all 9 formats stacked. No tab switching needed — open the panel once, read whichever format(s) you want.

## Arguments

`$ARGUMENTS` selects a target format:

| Value | What you get |
|-------|--------------|
| `zotero` (default) | Push to local Zotero via the EndNote text format (most complete metadata: Chinese + transliterated authors, English journal title, keywords, abstract) |
| `gbt7714` | Clean GB/T 7714-2015 plain-text citation (no `[1]` prefix, no abstract) |
| `mla` | MLA-style citation |
| `apa` | APA-style citation |
| `endnote` | Raw EndNote text format (`%0/%A/%T/...`) — paste into Zotero/Mendeley/EndNote |
| `bibtex` | BibTeX (`@article{...}`) — see caveat below |
| `refworks` | RefWorks/NoteExpress tagged format (`RT Journal / T1 / ...`) |
| `noteexpress` | NoteExpress curly format (`{Reference Type}: Journal Article / {Title}: ...`) |
| `xml` | Wanfang Bibliographies XML (custom, not standard EndNote XML) |
| `gbt7714_long` | GB/T 7714 with `[1]` prefix + author institution + abstract (good for inserting into a literature-review draft) |

## Steps

### 1. Verify we're on a detail page

The current Chrome tab must be on `d.wanfangdata.com.cn/{type}/{id}`. If not, navigate first using the URL passed in (or fail with an error pointing the user at `wanfang-paper-detail`).

### 2. Open the 引用 panel (single evaluate_script)

```javascript
async () => {
  // The panel may already be open from a prior call. Skip if so.
  if (document.querySelector('.export-page')) return { ok: true, already_open: true };

  // Find the 引用 button — it's a <span class="last-btn-text"> whose innerText is exactly "引用"
  const btn = Array.from(document.querySelectorAll('span.last-btn-text'))
    .find(s => s.innerText.trim() === '引用');
  if (!btn) return { error: 'no 引用 button — not on a detail page?' };

  btn.scrollIntoView({ block: 'center' });
  btn.click();

  // Wait for the export panel to render
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('.export-page .export-tab-pane')) r();
      else if (++n > 30) j('timeout opening 引用 panel');
      else setTimeout(c, 300);
    };
    c();
  });

  return { ok: true, opened: true };
}
```

### 3. Read formats (second evaluate_script)

```javascript
async () => {
  const out = { citations: {}, formats: {} };

  // The 3 "复制" cards above the format dumps:
  // each .export-reference-title (the header) is followed by its content as nextElementSibling.
  document.querySelectorAll('.export-reference-title').forEach(title => {
    const txt = title.innerText;
    const key = txt.includes('GB/T 7714') ? 'gbt7714'
              : txt.includes('MLA') ? 'mla'
              : txt.includes('APA') ? 'apa'
              : null;
    if (!key) return;
    const content = title.nextElementSibling;
    if (content) out.citations[key] = content.innerText.trim();
  });

  // The 6 .export-tab-pane blocks — identify by content prefix (no stable labels).
  document.querySelectorAll('.export-tab-pane').forEach(p => {
    const txt = p.innerText.trim();
    if (txt.startsWith('[1]')) out.formats.gbt7714_long = txt;
    else if (txt.startsWith('{Reference Type}')) out.formats.noteexpress = txt;
    else if (/^RT \S/.test(txt)) out.formats.refworks = txt;
    else if (txt.startsWith('<?xml')) out.formats.xml = txt;
    else if (txt.startsWith('%0 ')) out.formats.endnote = txt;
    else if (/^@\w+\s*\{/.test(txt)) out.formats.bibtex = txt;
  });

  return out;
}
```

### 4. Dispatch on target format

- For `gbt7714` / `mla` / `apa` → return `out.citations[format]`.
- For `endnote` / `bibtex` / `refworks` / `noteexpress` / `xml` / `gbt7714_long` → return `out.formats[format]`.
- For `zotero` → take `out.formats.endnote` (preferred — has the richest metadata) and pipe to the Zotero connector:

```bash
# Path differs per OS — adjust to your skills install root.
python "$HOME/.claude/skills/wanfang-export/scripts/push_to_zotero.py" \
    --endnote-file /tmp/citation.enw
```

Or pipe via stdin if your platform's shell supports it. The Python script supports `--ris`/`--ris-file`, `--bibtex`/`--bibtex-file`, `--endnote-file`. EndNote is recommended for Wanfang because:
- Wanfang's BibTeX has **spaces in the citation key** (`@article{张鹏 2024 跨摄像头多目标跟踪方法综述 ,`) — non-conformant; some parsers will choke.
- Wanfang's BibTeX `author={}` field carries only the transliterated English names; Chinese names are lost.
- EndNote keeps both `%A 张鹏` (original) AND `%H ZHANG Peng` (transliteration), plus `%K` keywords, `%X` abstract, `%R` DOI.

### 5. Report

For text formats — wrap in a fenced code block so the user can copy:

```
GB/T 7714 引用：

\`\`\`
{citation text}
\`\`\`
```

For Zotero — confirm the push and link to Zotero:

```
已推送到 Zotero ✅
在 Zotero 桌面端打开：zotero://select/library
```

Skip silently if Zotero returned an error — the Python script exits non-zero and prints diagnostics to stderr.

## Batch export from search results (UNVERIFIED)

The original cnki-skills flow checks N result-page checkboxes and clicks a batch-export bar. This SKILL.md describes the single-paper flow only; batch hasn't been verified on Wanfang yet. If the user asks to batch-export from search results, either:
- Loop through individual paper URLs (use `wanfang-search` → take top N → for each, navigate + run this skill).
- Or tell the user the batch path is pending verification and offer the loop fallback.

## Known caveats

1. **BibTeX cite-key has spaces** — non-standard; works in Zotero (forgiving) but breaks `bibtex`/`biblatex` directly without manual cleanup. The Python helper can be extended to rewrite the key before posting if this becomes a pain point.
2. **`%H` in EndNote text is non-standard** — it's the field Wanfang uses for "translated author". Standard EndNote uses `%H` for "header date" or similar. Zotero ignores unknown tags silently.
3. **Wanfang's XML is NOT EndNote XML** — don't try to feed it to a generic EndNote XML importer; it's a Wanfang-custom Bibliographies XML schema.
4. **Abstract is included in all formats** — if the user wants citation only, trim by line or use the `mla` / `apa` / clean `gbt7714` (no `_long`).

## Verified selectors (2026-06-16, `/periodical/*` detail page)

| Element | Selector | Notes |
|---------|----------|-------|
| 引用 button | `span.last-btn-text` filtered by `innerText === '引用'` | Triggers in-page panel render (not modal) |
| Export panel root | `.export-page` | Presence = panel is open |
| Per-format dump | `.export-tab-pane` | 6 blocks, all visible at once — identify by content prefix |
| "复制" citation cards | `.export-reference-title` | 3 cards: GB/T 7714 / MLA / APA. Content is `nextElementSibling`. |
| Citation content | `.export-reference-title + *` | Plain text in the next sibling |

## Tool calls

- 1 evaluate_script to open the panel (if needed)
- 1 evaluate_script to read formats
- 1 Bash to invoke `push_to_zotero.py` (if target is zotero)
