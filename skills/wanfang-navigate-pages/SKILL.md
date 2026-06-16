---
name: wanfang-navigate-pages
description: Paginate or change sort order on a Wanfang search results page. Use when the user wants the next page, a specific page number, or to re-sort results by date / downloads / citations.
argument-hint: "[next|previous|page N|sort by date|relevance|citations|downloads]"
---

# Wanfang Navigate Pages

> selectors-verified: pending — first-draft selectors.

Move within a Wanfang search results page set, or change sort order, without re-running the original query.

## Arguments

`$ARGUMENTS` is one of:

| 输入 | 行为 |
|------|------|
| `next` / `下一页` | 下一页 |
| `previous` / `上一页` | 上一页 |
| `page N` / `第 N 页` | 跳到第 N 页 |
| `sort by relevance` / `相关度` | 按相关度排序 |
| `sort by date` / `时间` / `日期` | 按发表时间倒序 |
| `sort by citations` / `被引` | 按被引次数倒序 |
| `sort by downloads` / `下载` | 按下载次数倒序 |

## Steps

### 1. Verify

Same precondition as `wanfang-parse-results` Step 1.

### 2. Act (single evaluate_script)

```javascript
async () => {
  const action = "YOUR_ACTION"; // one of: next | previous | page:N | sort:relevance | sort:date | sort:cite | sort:download

  const click = (sel) => {
    const el = document.querySelector(sel);
    if (!el) return false;
    el.scrollIntoView({ block: 'center' });
    el.click();
    return true;
  };

  if (action === 'next') {
    if (!click('.el-pagination .btn-next, .pagination .next')) return { error: 'next button not found' };
  } else if (action === 'previous') {
    if (!click('.el-pagination .btn-prev, .pagination .prev')) return { error: 'prev button not found' };
  } else if (action.startsWith('page:')) {
    const n = action.slice(5);
    const btns = document.querySelectorAll('.el-pagination .number, .pagination li');
    const target = Array.from(btns).find(b => b.innerText.trim() === n);
    if (!target) {
      // Fallback: use the jumper input if present
      const jumper = document.querySelector('.el-pagination__jump input, .pagination-jumper input');
      if (!jumper) return { error: `page ${n} not in visible range and no jumper` };
      jumper.value = n;
      jumper.dispatchEvent(new Event('input', { bubbles: true }));
      jumper.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    } else {
      target.click();
    }
  } else if (action.startsWith('sort:')) {
    const key = action.slice(5);
    // Wanfang sort row uses tabs/labels: 相关度 / 时间 / 被引 / 下载
    const labelMap = { relevance: '相关度', date: '时间', cite: '被引', download: '下载' };
    const wanted = labelMap[key];
    const tabs = document.querySelectorAll('.sort-list a, .sort-bar li, [class*="sort"] [class*="item"]');
    const target = Array.from(tabs).find(t => t.innerText.trim().includes(wanted));
    if (!target) return { error: `sort tab "${wanted}" not found` };
    target.click();
  } else {
    return { error: `unknown action: ${action}` };
  }

  // Wait for the result list to re-render
  await new Promise(r => setTimeout(r, 800));
  await new Promise((r, j) => {
    let n = 0;
    const c = () => {
      if (document.querySelector('.normal-list, .ResultListItem, [class*="result-item"]')) r();
      else if (++n > 40) j('timeout');
      else setTimeout(c, 500);
    };
    c();
  });

  return { ok: true, url: location.href };
}
```

### 3. Re-extract

Immediately invoke `wanfang-parse-results` to return the new page's structured results.

### 4. Report

Identify what changed first, then show the new table:

```
已切换到「时间倒序」并加载第 2 页。
...
```

## Verified selectors (first-draft)

| Element | Selector candidates | Notes |
|---------|---------------------|-------|
| Next page button | `.el-pagination .btn-next`, `.pagination .next` | Element UI default |
| Prev page button | `.el-pagination .btn-prev`, `.pagination .prev` | |
| Page number buttons | `.el-pagination .number`, `.pagination li` | innerText is the page number |
| Page jumper input | `.el-pagination__jump input`, `.pagination-jumper input` | For pages outside visible range |
| Sort tabs | `.sort-list a`, `.sort-bar li`, `[class*="sort"] [class*="item"]` | innerText includes 相关度/时间/被引/下载 |

## Tool calls: 2-3 (evaluate_script for action, then wanfang-parse-results)
