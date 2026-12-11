## S17: final report (done)

Branch `final-report`, from main. Builds DESIGN.md "Build plan" S17. Migration: none. Intake prompt: unchanged.
Commits 93e41c2, 0807092, 7d58b45; PR #77, merged 2026-12-10.

### What was built

- **The final report:** [FINAL_REPORT.md](../FINAL_REPORT.md) at the repo root, with the class's required sections
  (summary, demo, diagrams, learnings, AI integration, how AI built it, why it interests me, failover, scaling,
  performance, authentication and concurrency, links).
- **Demo GIFs:** four phone-size recordings in `docs/images/demo/` (add by photo, a shelf in one photo, a barcode I
  already own, organizing), recorded locally with Playwright on two demo accounts, the real AI and the real catalogs.
  The AI's waits are sped up 8x and labelled. Five laptop-width screenshots of the intake steps sit beside them.
- **Diagrams:** `docs/images/two-kinds-of-things.png` (shared catalog versus one-of-a-kind items) and
  `docs/images/photo-intake.png` (photo to saved item), rendered from `docs/images/diagrams-source.html`.
- **Outside the repo:** the class channel post (linked from the report) and the Collaboration and Reviews PDF, both
  submitted by Ethan.

### Decided here (tell me if you want it the other way)

- **Data export is listed as planned, not built.** DESIGN.md describes it, but the code has none.
- **Older laptop-width GIFs kept as a backup** outside the repo, not committed.

### Checks

- No app code changed, so no test runs. Every image the report links to was checked to exist, and the report's main
  link loads after the merge.
- Paid runs: two demo recordings with GPT-6 Luna and Sol, about $0.05 of OpenAI in total.

### Not checked, and not done

- The three bugs below were seen while recording and not fixed; they are in PROGRESS.md "Open bugs".
- The demo accounts and their items are still in the local Supabase.

### Later

- Bugs found while recording: a book with no Open Library match offered as a new shared title; a barcode card's name
  is the raw store listing; a novel filed under Books › Textbooks.

**Model:** Opus. **Hours:** 1 (Ethan's figure). **OpenAI spend:** about $0.05.
