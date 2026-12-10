## Plan: consistency audit (done, waits for Ethan's read)

Branch `plan-consistency-audit`, from main at 71c4b44. Plan session (no app code): the app against itself, for
consistency, scale, clarity and accessibility. Migration: none. Intake prompt: unchanged.

### What was written

- **[docs/CONSISTENCY_AUDIT.md](../docs/CONSISTENCY_AUDIT.md):** 21 findings by payoff, each with file:line, the
  pattern to keep and the fix. Findings that a part of batch E touches carry an [E1] to [E6] tag; fixes that change the
  look are marked. It also has a table of the one way to do each recurring job, and the browser walk still to do.

**The top five:**

1. Items searches and groups only the 50 things loaded so far (E1 fixes it).
2. The tick lists stop at 1,000 and draw every row (add this to E1).
3. Picking one from a list is done five ways, with long native selects that have no search (decide the one picker in
   E4's mockups).
4. Foldable groups are copied three times and have drifted (extract `FoldGroup` at the start of E2).
5. An item's occasion can't be changed after it is saved.

### Decided here (tell me if you want it the other way)

- **"Things" for what you own**, "Items" only as the tab's name and "Add items". This is the spec's own usage, made
  the rule.
- **The single-pick pattern is left to E4's mockups**, not chosen here, since places are the first new user of it.
- **Colour fixes are proposals only.** The non-text edges and the tile overlay are palette or look changes.

### How it was done

- Three subagents read the code in slices: the frame and list pages, the item page and sheets, intake and the front
  door.
- Their line numbers were not reliable: several pointed past the end of short files. Every line kept in the doc was
  found again with a search.
- The colour check passes. A small script measured the pairs it doesn't cover: non-text edges and tinted rows. The
  tile overlay's contrast was worked out from its CSS, not measured on screen.

### Not checked, and not done

- **The browser walk at 375 px and 1280 px.** After one look at Collections on the laptop, the session was
  interrupted. When it resumed, the servers the agent started (in its sandbox, then outside it) were not reachable
  from Chrome, which goes through a local proxy ("connection refused" at 127.0.0.1:5174). The scale findings are from
  the code, not from 2,000 real things.
  - The checklist at the end of the audit is what to walk before E2's and E4's mockups.
- No real phone, no screen reader, no cloud.
- Docker Desktop and local Supabase were started for the walk and left running. The backend and frontend the agent
  started were stopped.

**Hours:** 0.25 (Dec 9 17:41 to 17:44 and 18:04 to 18:16 MST, from session timestamps; the 20-minute interruption between is removed, and the 12 minutes shared with the batch E plan session are split evenly between the two rows, so about 9 minutes, rounded up. First logged as 0.75, re-measured when the two were committed together). **OpenAI spend:** $0.
