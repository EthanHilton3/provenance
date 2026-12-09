## Purchase history from every store and email (D1 parts 4 and 5, D5): one log row for overlapping sessions

A record that ties the purchase-history work together. Ten sessions, all on 2026-12-04, no app code, no paid runs.
Each one's own record says what it did; this one explains the hours.

### The sessions

| Session | Record | Its own measured time |
|---|---|---|
| Parents' store account matched to the demo photos (D1, part 4) | [d1-order-match](d1-order-match.md) | 127 min |
| Email (D5a) | [d5a-gmail-purchases](d5a-gmail-purchases.md) | 138 min |
| Nintendo account (D5-Nintendo) | [d5-nintendo](d5-nintendo.md) | 18 min |
| Campus bookstore (D5-bookstore) | [d5-bookstore](d5-bookstore.md) | 35 min |
| eBay account (D5-eBay) | [d5-ebay](d5-ebay.md) | 23 min |
| Walmart account (D5-Walmart) | [d5-walmart](d5-walmart.md) | 29 min |
| My own store account (D5-Amazon) | [d5-amazon](d5-amazon.md) | 50 min |
| One merged list (D5-merge) | [d5-merge](d5-merge.md) | 87 min |
| Photo review (D1, part 5) | [d1-photo-review](d1-photo-review.md) | 70 min |
| Coordinating them (this record) | this record | about 55 min |

### Hours: 2.75 in the log, one row

- The sessions ran side by side, so their own times (about 10.5 h added up) count the same clock time several times.
  With that overlap taken out they cover **6.8 h** of clock time.
- Of that, **4.15 h** ran while other work was running too: batch run C (unattended), its plan session, plan G1, and
  the release-database batch run (RDB 1, to be logged with its own time).
- **The log row counts only the 2.67 h when nothing else was running, rounded up to 2.75 h**, so every clock hour in
  PROJECT_LOG is counted once. It replaces the eight separate rows the D1 part 4 and D5 sessions had added (9.5 h).
- Measured from the session timestamps, pauses over 15 minutes removed (CLAUDE.md G5). The hours lines in the
  sessions' own records are their own measured times and are left as they were.

### Decided here (tell me if you want it the other way)

- **Overlapping time goes to the rows already logged** (batch C, plan G1) or to be logged (RDB 1), not to this one.
- **The session records stay separate;** only the log row is combined.
- **The photo review's "Later" list goes into PROGRESS.md "Later",** except several givers and groups, which plan G1
  now covers.

### For Ethan to check

1. The photo review's three checks, before D1's import ([record](d1-photo-review.md#for-ethan-to-check)).
2. The source-file checks listed in PROGRESS.md "Waiting for Ethan's check".

**Model:** Claude Opus 5.5 (coordinating). **Hours:** 2.75 for all ten sessions, as above. **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 1.0 in the log (was 2.75). Measured again against every other row: the time when nothing else logged was running is 52 minutes, not 2.67 h (the batch C parts, plan sessions, B2 answers and the release-database batch covered the rest). The rule here stays: shared time goes to the other rows. If the release-database PRs (#59 to #62) are closed without merging, this row is 1.75. See [the overlap audit](log-overlap-audit.md).
