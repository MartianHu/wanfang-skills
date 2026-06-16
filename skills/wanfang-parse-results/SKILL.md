---
name: wanfang-parse-results
description: Re-parse the current Wanfang search results page into structured data, without re-issuing the query. Invoked automatically after a page-state change (sort, page, filter chip) that may have refreshed the list. Not usually invoked directly by the user.
---

# Wanfang Parse Results

> selectors-verified: 2026-06-16 (inherited from `wanfang-search` — this skill is a no-navigate extractor using the same selectors).

Re-extract the result list from whichever Wanfang search results page is currently active. Use after `wanfang-navigate-pages` (sort / page change), after a sidebar filter chip is toggled, or any time the agent is unsure whether a cached list is still current.

## When to call

- The agent navigated within search results (page / sort / filter) but did not yet re-extract.
- The user asks a follow-up indexed against "the current list" (e.g. "tell me about #3") and the cached list might be stale.

Do **not** call this if you just ran `wanfang-search` or `wanfang-advanced-search` — those already extract.

## Steps

### 1. Verify page

Check current URL contains `s.wanfangdata.com.cn` and the path is a search route (`/paper`, `/thesis`, `/conference`, `/patent`, `/standard`, `/claw`, `/cstad`, `/nstr`, `/localchronicle`, `/magazine`). If not, return `{ error: 'not on a Wanfang search results page' }` and stop.

### 2. Extract (single evaluate_script)

Reuse the verified extraction script from `wanfang-search` SKILL.md Step 2. Two minimal substitutions:

1. **Read the query from the URL** instead of taking it as an argument:
   ```javascript
   const query = new URL(location.href).searchParams.get('q') || '';
   ```
2. **Detect route type** to pick the right "source field" fallback chain:
   ```javascript
   const route = location.pathname.split('/').filter(Boolean)[0] || 'paper';
   ```
   For most routes the `wanfang-search` selectors work as-is. The `/magazine` (journal search) layout is materially different — if `route === 'magazine'`, delegate to `wanfang-journal-search` SKILL.md's extractor instead.

Otherwise, the full extraction block (`.normal-list` iteration with title / id / type / authors / source / date / abstract / stats + total + page) is identical.

### 3. Report

```
当前页解析结果：
查询：{query}     路由：/{route}
共 {total} 条（第 {page} 页）。

1. [{type}] {title}
   ...
```

If `results` is empty but `total > 0`, the list probably hasn't finished rendering — let the user know and suggest retrying in 1-2 seconds.

If `results.length === 20` but `total < 20`, something's stale (probably 'Wanfang showing a different query than ours'); re-check the URL.

## Verified selectors

Same as `wanfang-search` SKILL.md `Verified selectors (2026-06-16, /paper route)` table. The selectors apply identically across `/paper`, `/thesis`, `/conference`, `/patent`, `/standard`, `/claw`, `/cstad`, `/nstr`, `/localchronicle`. The `/magazine` route uses a different layout — see `wanfang-journal-search` SKILL.md.

## Tool calls: 1 (evaluate_script only; no navigation)
