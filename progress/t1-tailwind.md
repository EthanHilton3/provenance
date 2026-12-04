# T1: Tailwind, the Ledger schemes, the variable sweep, fonts, the colour check and the bell jar (built, waits for Ethan's check)

Branch `t1-tailwind`, stacked on `f5-film-sets` at 1dfdb3e (batch run C; P1 and F5 not merged yet). Builds
[00-SYNTHESIS](../docs/sister-app/00-SYNTHESIS.md) T1 = [03-design-system](../docs/sister-app/03-design-system.md) S20 steps
1 to 7, plus the logo and favicon from [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §2 and §3.
Migration: none. Intake prompt: unchanged (v4).
Commit: see the branch. PR: none yet.

### What was built

- **Tailwind 3.4 in** (`tailwindcss`, `postcss`, `autoprefixer` as dev dependencies; `frontend/postcss.config.js`).
  `frontend/tailwind.sister.js` is the shared-shape preset from 03 §4.3 (role colours replace Tailwind's palette, so
  `red-500` does not exist; the `line` hairline reads `--pv-hairline-a`; radii, type names, durations). `tailwind.config.js` is
  Provenance's: `presets: [sister]`, `darkMode: 'media'`, the `flag`, `flag-line` and `mark-body` roles, the safelist.
- **`frontend/src/theme/schemes.css`:** Ledger, the values of 03 §5.3 exactly, as `R G B`; light (paper) is the default and
  dark (ledger) follows the device. Also the per-scheme elevation tokens (`--pv-shadow-*`, `--pv-btn-glint`,
  `--pv-scrim`) and the fixed `--pv-photo-scrim`, `--pv-photo-ink`.
- **`style.css` is the 03 §4.4 entry:** non-colour tokens, `@tailwind base`, `@tailwind components` (empty until T2), a base
  `::placeholder` rule, the legacy rules (unlayered, so they beat preflight), `@tailwind utilities`, reduced motion. The
  legacy rules keep working and look as before.
- **The variable sweep:** every `var(--...)` in `style.css` and the 20 `.vue` files converted by a throwaway script (03 §4.5
  step 1; mapping as in the table there: `--line` becomes `rgb(var(--line) / var(--pv-hairline-a))`, `--surface-2` becomes
  `chip` or, for a hover, `raised`, `--danger` becomes `warn-text` for text and `warn` otherwise, and so on). Counts:
  line 21, accent 23, muted 19, surface-2 17, danger 10, faint 6, text 5, surface 4, font-ui 4, radius 3, accent-soft 3,
  font-title 2, on-accent 3, bg 1, shadow 1, danger-soft 1, color-mix 1. The photo and camera literals (`#000`, `#fff`,
  `rgb(0 0 0 / .55)`) now name `--pv-photo-scrim` and `--pv-photo-ink`. This includes P1's `IntakeStacks`,
  `IntakeCard`'s photo strip and F5's `CatalogMatch`. `--tap` stays (legacy, as 03 says).
- **Collisions renamed:** the label wrapper `.field` is `.form-row` (every template and `style.css`); scoped `.bar` is
  `.save-bar` (`IntakeGrid`) and `.upload-bar` (`UploadList`). `.input` is unchanged (its alias to Continuity's `.field` comes
  with T2).
- **Fonts and `theme-color`** (03 §6.2): Fraunces and Inter from Google Fonts (preconnect, `display=swap`), `theme-color`
  `#F5F3EE` light and `#0B0D0C` dark. Titles are now Fraunces; body Inter.
- **The bell jar:** `frontend/src/components/ui/BellJar.vue` (the §3 SVG, every colour a role through Tailwind's
  `fill-*`/`stroke-*`, the glint only from 48 px, a 1 px glass edge in `line` on light), the wordmark in the top bar (jar
  beside "Provenance", Fraunces 600, -0.01em, 19 px), and `public/favicon.svg` (the small jar on `side`, with a dark
  set under `prefers-color-scheme`).
- **`scripts/check_colors.mjs`** (ported from Continuity; `npm run build` runs it first, and `npm run check:colors`
  alone; `--report` lists every ratio). It fails on a hex, an `rgb()`/`hsl()` with literal numbers, a palette class
  (`text-red-500`, `bg-white`), a `dark:` variant in `.vue` or `.js`, a role missing from the light, dark or forced-dark
  block, a stray non-role variable (other than `--pv-*`), a forced dark block that differs from the media one, and any text pair
  under 4.5:1 in either scheme (text, muted, faint, accent, good, warn-text on ground, card, field and chip; on-accent
  on accent; on-warn on warn). Lowest ratios: dark faint on chip 4.55, light faint on chip 4.79, as 03 says.
- **Plan text that disagreed with the spec, fixed** in `03-design-system.md`: the archive-tag wordmark (summary, the gap table,
  §5.2, §5.3 notes, the §4.3 comment, §6.4 now marked superseded, S24 and S25 scopes, open question 5) now says the bell jar.

### Decided here (tell me if you want it the other way)

- **`--pv-photo-ink` (white) and `--pv-jar-edge` are new tokens in `schemes.css`.** 03 has only the black scrim role; the
  photo tags' white text and the jar's glint need a fixed white that is not a hex in a component, and the jar's glass edge
  needs a per-scheme strength (0.3 on light, 0 on dark, where `raised` shows by itself).
- **The jar is in the top bar now,** beside "Provenance" at 24 px (not 26: 320 px wide needs the room). The shell is T3/U1's, but
  the plan lists the logo in T1 and the bar is where the wordmark lives. The sign-in page has no bar and no jar yet.
- **`.brand` and the nav got three small fixes** (`flex: none` on the brand, `white-space: nowrap` on nav buttons, no gap) so
  the wider wordmark does not wrap "Sign out" at 320 px.
- **`--shadow` became `--pv-shadow-lit`** (03 table), so a `.card` on paper has its 1 px border and the lit ring together. It
  is subtle; T2 replaces `.card` anyway.
- **Black shadows and scrims.** The FAB's shadow and the camera's overlay keep black through `--pv-photo-scrim`; the
  `ConfirmSheet` scrim uses the themed `--pv-scrim` (a little darker on dark than before).
- **`color-mix()` flagged-field fill** became the solid `flag` role (was 30% of it over the field): the AI-unsure fill reads
  slightly stronger now, which is the colour 03 §5.3 gives it.
- **Links keep their underline.** Preflight would remove it; `style.css` sets `a { text-decoration: underline }` so nothing
  changes visibly.
- **No forced-dark block and no `data-scheme` UI.** 03 leaves it for a Light / Dark / System setting; the check supports one.
- **The apple-touch-icon / app icon PNGs are not made** (T1's scope names only the favicon); no manifest exists yet (S24).
- **The `.sr-only` rule is in both the legacy rules and Tailwind's utilities,** same meaning; left.

### Where it differs from the plan

- 03 §4.1 says to install `tailwindcss@^3.4.19 postcss@^8.5.6 autoprefixer@^10.4.23`; npm resolved newer patch versions
  inside those ranges (`postcss ^8.5.34`, `autoprefixer ^10.7.1`), recorded in `package.json`.
- The check lives in `scripts/check_colors.mjs` at the repo root (03 §4.1), run as `node ../scripts/check_colors.mjs` from `frontend`.
- The 03 sweep counts (~170) were for the repo before P1 and F5; the new screens added a few. All are converted.

### Checks

- Backend 529 passed, 15 skipped (no network); frontend `npm test` 139 passed (121 + 18 new in the review fix); `npm run build` passes (check_colors ok:
  2 schemes, 46 source files). DB tests not run: no database or Python change.
- **The check fails on the bad cases** (tried in a scratch copy, not committed): a hex, `rgb(0 0 0 / .5)`, `text-red-500`,
  `bg-white`, `dark:text-muted` and `md:dark:bg-card` in a `.vue` file; a faint set to `90 90 95` in dark (four pairs under
  4.5); a role (`flag-line`) deleted from the light block.
- **Utilities render in both schemes:** a temporary test element (removed) showed `bg-accent/15`, `bg-warn/10`,
  `ring-line/10`, `border-line`, `bg-flag` with `border-flag-line`, `bg-good` and the surface ramp, and the jar at 128, 64, 32
  and 16 px, light and dark. The jar glass reads on paper (edge) and on dark.
- **Walk and screenshots** (browser, local Supabase, fake worker, fake catalog, fake embeddings; nothing paid): "before" taken
  on the legacy CSS first, "after" on this branch, light and dark forced per iframe, at 390 px for Items, an item, Add item,
  Add from photos (empty, with photos picked, with two selected, stacked, and with waiting cards), Scan, Check the card
  (a game and a film with the AI's question and its flagged fields), the shared-catalog choice, Sign in; at 1280 px for
  Items and Check the card; at 320 px for Items. Everything matches the before set except the fonts, the palette (darker
  dark ground, paper-and-ledger tones) and the jar. Checked against §2 (palette, Fraunces and Inter) and §3 (jar, 19 px wordmark).
- **Found by the review, fixed:** see Review below. **Found and fixed during the walk:** the sweep script produced `rgb(rgb(var(--accent)) / 0.12)` in four places (three
  `--accent-soft` uses and one `--on-accent` fallback), which dropped the tinted boxes; fixed by hand and checked in the
  browser. The dev server did not pick up classes in the new `BellJar.vue` until restarted (a Tailwind JIT quirk, not a bug in the build).

### Review

Fresh Opus reviewer, medium effort: the palette matches 03 §5.3 exactly; the logo and fonts are fine. 6 findings, 6 fixed
(5 with tests, 1 with a browser check).

1. **Important:** my `.field` to `.form-row` sed also renamed `field-error` to `form-row-error` in templates, so errors showed
   unstyled. The templates are back on `field-error` (style.css never lost its rule). Test: `lib/classes.test.js` checks that
   every class a template names has a rule in style.css or a `<style>` block (or is a utility, or a marker listed in the test),
   and that `.field-error` and `.form-row` exist.
2. **Important:** preflight removes list numbers, so F5's film order (`ol.films` on the item page and in the catalog choice)
   lost "1. 2. 3.". Both `.films` rules now have `list-style: decimal`. Every other `ul` already sets `list-style: none`; every
   `button` carries a class; fieldsets set their own border and margin; headings and `img` are set in the legacy rules. Checked
   by grep and in the browser.
3. **Important:** preflight's `input::placeholder, textarea::placeholder` (a raw `#9ca3af`, 2.5:1 on paper) beat my
   `::placeholder` rule on specificity. The base rule now uses the same selectors, later. Test: `lib/tailwind.test.js` compiles
   `style.css` with the real config, allows no raw hex in the output but Tailwind's own white and transparent defaults and the
   preflight grey, and asserts the last input placeholder rule is `rgb(var(--faint))`. Browser: computed placeholder colour is
   `#61675F` light and `#8E8C98` dark.
4. **Nit:** `.card` drew a 1 px border and `--pv-shadow-lit`'s ring: a double edge on paper. The edge is now drawn once, by the
   shadow (as 03's `.lit` card does), so `.card` has no border and the three scoped `fieldset` rules (Add item, Scan, the intake
   card) no longer add one. Browser: fieldset border 0, shadow ring present, light and dark.
5. **Nit:** `check_colors.mjs` skipped any folder named `theme`; it now skips only `frontend/src/theme`. A named-colour rule
   (`color: white`, `border: 1px solid black`, and the other CSS colour names in colour declarations; `transparent` and
   `currentColor` stay allowed) is added. `--root <dir>` points the script at fixtures. Test: `lib/checkColors.test.js` (14
   cases: clean tree; hex, `rgb()`, named colour twice, palette class twice, `dark:` twice, a hex under `components/theme`;
   `src/theme` exempt; missing role; dimmed faint; raised and flag pairs).
6. **Nit:** `raised` and `flag` are now in the contrast pairs. Result: **faint on raised is 4.37:1 on paper and 4.10:1 on
   dark** (03 §5.3's values), which fails 4.5. Nothing draws faint text on raised (it is the hover fill and the jar's glass), so
   that one pair is exempt in the script with a comment; every other text role on raised, and all six on flag, pass. This is
   Ethan's call if he wants the palette changed (see "For Ethan to check").

### Not checked, and not done

- A real phone, iPhone Safari, and the tunnel. Fonts load from Google Fonts: offline they fall back to system fonts (Georgia, system-ui).
- The cloud, the real model, the real catalogs.
- A screenshot of the barcode camera view (needs a camera); its overlay colours are the same tokens as the photo tags.
- The favicon was read as a file, not seen in a browser tab (the bell jar itself was seen at 16 and 32 px in the page).
- Stack tiles beyond selecting and "Same item"; unstack; the photo strip's Make main. Only the colours moved there.

### For Ethan to check

1. Run the app and look at it, light and dark (your device or OS setting): it should look as before except the fonts
   (Fraunces titles, Inter text), the slightly different greens and greys, the bell jar in the top bar and the tab icon.
2. Look at the jar at the top left in both schemes: is the glass visible enough on paper? Say if you want a stronger edge or
   a different size.
3. The top bar at a very narrow width (about 320 px): "About" and "Sign out" on one line.
4. Look for anything that lost its tint (a coloured box that is now plain) on the Add from photos and Check the card screens.
5. Decide on faint text on the `raised` fill (4.37:1 on paper, 4.10:1 on dark; nothing uses it today). If you want 4.5, `faint` or `raised` in 03 §5.3 has to move a little; the check then needs no exemption.

### Later

- T2 brings Continuity's component layer, Icon, Button, Card and `/kit`, and moves `.input` onto Continuity's `.field`.
- The wordmark on the sign-in page and the app icon PNGs come with the shell (T3/U1) and the manifest.

**Model:** Sonnet. **Hours:** 0.5: agent time 14:05 to 14:28 on 2026-12-03, batch run B part 3, rounded up. **OpenAI spend:** $0.
