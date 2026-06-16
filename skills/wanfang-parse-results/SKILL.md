---
name: wanfang-parse-results
description: Re-parse the current Wanfang search results page into structured data. Invoked automatically after a navigation that may have changed the result list (sort, page, filter). Not usually invoked directly by the user.
---

# Wanfang Parse Results

> selectors-verified: pending — shares selectors with wanfang-search SKILL.md.

Re-extract the result list from whichever Wanfang search results page is currently active in the selected Chrome tab. Use after `wanfang-navigate-pages`, after a filter chip is toggled, or any time the agent is unsure whether the previous extraction is still current.

## When to call

- The agent navigated (page / sort / filter) but did not yet re-extract.
- The user asked a follow-up question that needs an index into the current results (e.g. "tell me about #3") and the cached list may be stale.

Do **not** call this if you just ran `wanfang-search` or `wanfang-advanced-search` — those already extract.

## Steps

### 1. Verify page

Check current URL contains `s.wanfangdata.com.cn` and the path is a search route (`/paper`, `/thesis`, `/conference`, …). If not, return `error: 'not on a search results page'`.

### 2. Extract (single evaluate_script)

Use the same extraction block as `wanfang-search` Step 2 — copy starting from the `// Wait for result list` line through the final `return`. Drop the `const query = "..."` line and instead read it from the URL:

```javascript
const url = new URL(location.href);
const query = url.searchParams.get('q') || '';
```

### 3. Report

```
当前页解析结果：
查询：{query}
共 {total} 条（{page}）。

1. ...
```

If the results array is empty but `total > 0`, the list probably hasn't finished rendering — the user should ask again in 1-2 seconds.

## Verified selectors

Same table as `wanfang-search` SKILL.md.

## Tool calls: 1 (evaluate_script only; no navigation)
