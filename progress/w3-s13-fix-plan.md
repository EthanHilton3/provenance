## W3: S13 fix list into plan parts (done, defaults wait for Ethan)

Branch `s13-fix-plan`, from main at af4047b. Plan session for [00-SYNTHESIS](../docs/sister-app/00-SYNTHESIS.md) W3
([01 §6](../docs/sister-app/01-workflow-and-docs.md) "W3"). Migration: none. Intake prompt: unchanged. No code.
Commits on branch `s13-fix-plan`; the PR is linked from PROJECT_LOG.

### What was built

- **The plan:** [docs/S13_FIXES_PLAN.md](../docs/S13_FIXES_PLAN.md) turns EVALUATION's fixes 1 to 7 into five parts:
  F1 (fixes 1, 7, 4), F2 (fix 2), F3 (eval of the new prompt and 1,024 px, fix 6), F4 (fix 5), F5 (fix 3). Each has
  its causes found in the code (file and function), the work, a "Done when", plan hours, a model and a build prompt.
- **Order:** F1 to F3 on Dec 4–5, before D1's import; F4 and F5 after Dec 10. Added to PROGRESS.md "Next" and the cut
  order, DESIGN.md "Order from here" and the build plan, and CLAUDE.md's doc table.

### Decided here (tell me if you want it the other way)

- **A plan file, not a DESIGN.md section.** The causes and defaults table would double the build plan's length;
  DESIGN.md gets two checklist lines that link to it.
- **F1 to F3 before D1's import.** D1 and D2 write Ethan's collection into the shared catalog through `/api/releases`
  ([02](../docs/sister-app/02-demo-account-and-data.md), "Demo rows in the shared catalog are seen by every user"), and
  there is no merge tool. T3 and T4 polish gives way first if Dec 4–5 runs over.
- **Fixes 7 and 4 join fix 1 in F1**, not fix 6 as 01 §6 suggested: 7 and 4 change the same mapping code and prompt,
  while fix 6 is a measurement, so it joins the paid eval in F3.
- **The other defaults** are in the plan's section 1 table (pick-list rule, contains-one-option, cleaned work titles,
  new shelf kinds, a prompt version, F4 and F5 after Dec 10).

### Where it differs from the plan

- 01 §6 said fix 5 would be a 1-cent eval; by EVALUATION's numbers that is fix 6 (01's numbering is older). Fix 5 is the
  edition question, F4.
- The session prompt said to keep an uncommitted CLAUDE.md §J edit; it was already committed on main (af4047b).

### Checks

- No code, so no suites run. Every cause was read in the code at af4047b: `lib/intake.js` (`fitValue`, `place`,
  `choiceHolding`, `cardToDraft`, `followUps`, `KIND_CATEGORY`), `lib/catalog.js` (`releaseBody`, `catalogQuery`),
  `lib/barcode.js` (`editionQuestion`), `ai.py` (`SINGLE_SYSTEM`, `KINDS`, `MODES`), `catalog.py` (`loosen`,
  `Tmdb.search`, `REF_RE`), `releases.py` (`create_release`), `category_tree.json`.
- Paid runs: none.

### Not checked, and not done

- Whether the cloud already holds works made from search strings (F2 adds a read-only check before D2).
- Whether `PLATFORM_RE` catches a bare "GameCube" (F2 checks).

### For Ethan to check

1. The plan's section 1 defaults, especially 1 (F1 to F3 before D1's import) and 4 (cleaned title, or no work).
2. Whether the Dec 4–5 room for F1 to F3 (about 1.5 real hours) is right, or T3 and T4 should keep it.

### Later

- F4 and F5 after Dec 10.

**Model:** Opus. **Hours:** 0.25 (Ethan's figure). **OpenAI spend:** $0.
