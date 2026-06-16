---
name: wanfang-export
description: Export Wanfang paper(s) to Zotero, or output GB/T 7714 citation text / RIS / EndNote. Use when the user wants to "save this to Zotero", "give me the citation", or batch-export search results.
argument-hint: "[zotero|ris|endnote|gbt7714]  (default: zotero)"
---

# Wanfang Export

> selectors-verified: pending — first-draft selectors.

Two modes:

- **Single paper** (on detail page) — export by clicking Wanfang's 导出 button and choosing format.
- **Batch from results** — pick checkboxes on the search results page and use the batch-export bar.

Then either push to Zotero via the Zotero Connector HTTP API or just return the citation text.

## Arguments

`$ARGUMENTS` is a target format:
- `zotero` (default) — push to running Zotero Standalone via local API
- `ris` — return RIS text (can be pasted into any reference manager)
- `endnote` — return EndNote XML / .enw
- `gbt7714` — return GB/T 7714 plain-text citation

## Step 1A: single-paper export (detail page)

```javascript
async () => {
  // Find the 导出 / 引用 button. Wanfang detail page surfaces it as a button or dropdown menu item.
  const buttons = Array.from(document.querySelectorAll('a, button'));
  const exportBtn = buttons.find(b =>
    b.innerText && b.innerText.replace(/\s/g, '').match(/导出|引用|参考文献/) && b.offsetParent !== null
  );
  if (!exportBtn) return { error: '导出按钮未找到' };
  exportBtn.scrollIntoView({ block: 'center' });
  exportBtn.click();
  await new Promise(r => setTimeout(r, 500));

  return { ok: true, openedExportPanel: true };
}
```

Then a popup or dropdown appears with format options. Use a follow-up `evaluate_script` to click the desired option:

```javascript
async () => {
  const fmt = "YOUR_FORMAT"; // "RIS" | "EndNote" | "GB/T 7714" | "BibTeX" ...
  const tabs = Array.from(document.querySelectorAll('a, button, li, [class*="tab"]'));
  const target = tabs.find(t => t.innerText && t.innerText.includes(fmt) && t.offsetParent !== null);
  if (!target) return { error: `format tab ${fmt} not found` };
  target.click();
  await new Promise(r => setTimeout(r, 400));

  // Read the rendered citation text — Wanfang usually fills a textarea or pre
  const text =
    document.querySelector('textarea, pre, [class*="export-content"], [class*="cite-content"]')?.value ||
    document.querySelector('textarea, pre, [class*="export-content"], [class*="cite-content"]')?.innerText ||
    '';

  return { ok: true, format: fmt, text: text.trim() };
}
```

## Step 1B: batch export from results page

When called from a results page (URL on `/paper`, `/thesis`, etc.) and the user said "导出前 N 条" or "导出选中":

```javascript
async () => {
  const n = YOUR_N; // how many top results to export, or null = use existing checkbox state

  if (n) {
    // Check top-N checkboxes
    const boxes = document.querySelectorAll('.normal-list input[type=checkbox], [class*="result-item"] input[type=checkbox]');
    Array.from(boxes).slice(0, n).forEach(b => { if (!b.checked) b.click(); });
  }

  // Click the floating batch-export bar
  const batchBtn = Array.from(document.querySelectorAll('a, button')).find(
    b => b.innerText && b.innerText.replace(/\s/g, '').match(/批量导出|导出|参考文献/) && b.offsetParent !== null
  );
  if (!batchBtn) return { error: '批量导出按钮未找到（也许还没勾选任何条目）' };
  batchBtn.click();
  await new Promise(r => setTimeout(r, 800));

  return { ok: true };
}
```

Then the same format-tab click + textarea read as in Step 1A.

## Step 2: push to Zotero

Zotero Standalone listens on `http://127.0.0.1:23119/connector/` when running. The script `scripts/push_to_zotero.py` posts an RIS payload to `/connector/saveItems` (the same endpoint the Zotero Connector browser extension uses).

Pre-conditions:
- Zotero desktop is open
- Better-BibTeX add-on optional (but recommended for stable citekeys)

Invoke:

```bash
python scripts/push_to_zotero.py --ris "$(cat result.ris)" --collection "Wanfang"
```

The script returns the created itemKey or an error. Pass `--collection` to drop the item into a specific Zotero collection (created on the fly if it doesn't exist).

## Step 3: report

- For `zotero`: confirm with item key, link to local Zotero (`zotero://select/library/items/{key}`).
- For `ris` / `endnote` / `gbt7714`: print the citation text in a fenced code block; the user can copy.

## Verified selectors (first-draft)

| Element | Heuristic |
|---------|-----------|
| Export / cite button | Visible `<a>`/`<button>` whose text contains 导出 / 引用 / 参考文献 |
| Format tabs | Click target whose innerText includes RIS / EndNote / GB/T 7714 / BibTeX |
| Citation text container | `<textarea>` (most common), `<pre>`, `[class*="export-content"]`, `[class*="cite-content"]` |
| Result checkbox | `.normal-list input[type=checkbox]`, `[class*="result-item"] input[type=checkbox]` |

## Files

- `scripts/push_to_zotero.py` — small helper for Zotero Connector API. Pure stdlib (urllib), no extra dependencies. Run `python scripts/push_to_zotero.py --help`.

## Tool calls: 2-4 (export click + format click + optional batch checkboxes, then Bash for Zotero push)
