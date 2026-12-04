# Sister apps, part 3: the design system, from the code

> **Superseded in part (2026-12-03):** the look is now [VISUAL_DIRECTION.md](../VISUAL_DIRECTION.md), which wins where
> this report differs. The Ledger palette (§5.3) and Continuity's type, radii and motion still apply; the
> archive-tag wordmark (§6.4) is replaced by the bell jar with a gem, Ledger is the only theme for now, and the FAB
> question is answered (a floating + on each main phone page).

*Written 2026-12-02. Read-only study of `continuity-redesign/frontend` (the most mature copy of Continuity, branch `redesign`)
and `provenance/frontend`. Another analyst covers the click-through as a user; this file covers the code-level system.
Every Continuity path below is relative to `c:\Users\ethan\Documents\GitHub\continuity-redesign`, every Provenance path
to `c:\Users\ethan\Documents\GitHub\provenance`.*

*Based on the code and the redesign logs only, not a running Continuity. Its live data may be broken by a pending schema
migration, and no dev server was run for this study.*

*Updated the same day: **Ethan has decided Provenance adopts Tailwind** (option (a)). Section 4 is now the adoption plan
rather than a comparison, and sections 6 and 7 are written for Tailwind.*

## Summary

- **Both apps are Vue 3 + Vite, so the gap is smaller than it looks.** Continuity is Vue 3.5 + **TypeScript** + Tailwind
  3.4 + Pinia, not React (`frontend/package.json`). Provenance is Vue 3.5 + plain JS + vue-router, **no Tailwind and no
  CSS framework**, confirmed (`frontend/package.json`, `frontend/src/style.css`). Provenance's button classes already
  have Continuity's exact names (`btn`, `btn-primary`, `btn-soft`, `btn-quiet`, `btn-danger`, `btn-sm`, `btn-block`), so
  pasting Continuity's component layer restyles all 68 buttons with no template edits. The two share Vue's `<Transition>`,
  scoped styles, `Teleport` and the same Supabase client, so Continuity's components can be ported almost line for line.
  Only the styling layer changes: Tailwind utilities become plain CSS.
- **Continuity's system is a role-based colour model with a lint and a contrast check.** Components never name a colour.
  They name one of 21 roles (`accent`, `ground`, `card`, `muted`...), each held as `R G B` numbers in
  `frontend/src/theme/themes.css` so any role can be faded (`bg-accent/15`). `scripts/check_colors.mjs` fails the build
  on any hex, literal `rgb()` or Tailwind palette name in `src`, and on any text pair under 4.5:1. Provenance already
  borrowed the idea ("the approach from Continuity's themes.css", `frontend/src/style.css` line 1), but with different
  role names, hex values, no fade support and no check.
- **Continuity is dark-only, with six themes. Provenance follows the system's light or dark setting.** Continuity has no
  light mode at all (`<html class="dark">`, `color-scheme: dark`). This is the biggest decision in the port. My
  recommendation is that Provenance keeps light and dark (a home inventory is used in daylight while photographing
  things), with its dark scheme built on Continuity's surface ramp and its light scheme designed to the same roles.
- **The family look comes from a short list:** Inter for UI text and Fraunces for titles; the 34 px serif page title and
  the 11 px spaced-capitals "eyebrow"; cards lifted by a faint light top edge instead of a border; radii of
  6/12/16/28 px plus fully round; 46 px buttons that shrink to 97% when pressed; one accent focus ring; bottom sheets
  that slide and become centred dialogs on a laptop; skeletons instead of "Loading…"; status shown with an icon and
  words, never by colour alone. Provenance has a rough version of about half of these today.
- **Provenance's styling is easy to re-skin.** Its views lean on a few global classes in `style.css` (`btn` 68 uses,
  `notice` 37, `card` 21, `input` 22) and use only 8 colour literals outside it. Rewriting the tokens and those classes
  gets most of the family look before any component is rebuilt.
- **Two real problems in Provenance's current palette.** Its `--faint` grey fails contrast in light mode (2.94:1 on the
  page background, 3.21:1 on cards), and its dark accent `#7dbea3` is nearly the same colour as Continuity's "good" mint
  `#7AD6AE` (1.23:1 between them). If Provenance keeps green as its accent, its "good" status has to move to another hue.
  Continuity's Seafoam theme already solved the same clash by making "good" blue.
- **Porting strategy, decided by Ethan: Tailwind (a).** Use Tailwind **3.4** to match Continuity (`tailwindcss ^3.4.19`,
  PostCSS, autoprefixer), with a shared-shape preset (role colours, fonts, radii, the `line` hairline function) and
  Provenance's own colour values in `src/theme/schemes.css`. The migration is incremental. The legacy `style.css` sits
  *between* Tailwind's components and utilities layers, so old screens keep working and a utility always wins on new
  code. Light and dark keep switching through CSS variables, so no `dark:` classes are needed. Three hazards have to be
  handled in the first session: 8 variable names change format (hex to `R G B`; about 170 uses), Provenance's `.field`
  means something different from Continuity's, and a scoped `.bar` clashes with Continuity's global `.bar` (section 4).
- **Sister, not twin:** keep type, spacing, radii, component shapes, motion and interaction patterns identical. Provenance
  differs in its accent (a "ledger green", against Continuity's lantern amber), its wordmark mark (a bell jar with a gem
  instead of a lamp), a light scheme, and square photo thumbnails instead of 2:3 posters. The proposed work is 7
  sessions, S20 to S26 (about 15.5 hours), with a 3-hour "first impression" slice that could go in before the demo.

---

## 1. Continuity's design system, as a spec

Enough to rebuild it without opening Continuity. Tailwind defaults are written out as px. Sources:
`frontend/tailwind.config.js`, `frontend/src/style.css`, `frontend/src/theme/themes.css`, `frontend/src/theme/index.ts`,
`frontend/index.html`, `frontend/src/components/ui/*`, `frontend/src/components/{AppHeader,BottomNav,SideRail,Wordmark,AccountSheet}.vue`,
`REDESIGN_PLAN.md` sections 1, 4, 7, 10, 11, 12, and `progress/archive/redesign-phase-{0,1,2-first-half}.md`.

### 1.1 Stack and organisation

| Thing | Continuity |
|---|---|
| Framework | Vue 3.5 SFCs with `<script setup lang="ts">`, vue-router 4, Pinia 3 |
| Styling | Tailwind 3.4 (`darkMode: 'class'`, but only a dark look exists) + PostCSS + autoprefixer (`postcss.config.js`) |
| Global CSS | `src/style.css`: non-colour tokens, base styles, motion rules, and an `@layer components` block (`.btn*`, `.lit*`, `.field`, `.eyebrow`, `.page-col`, `.page-title`, `.chip`, `.bar`) |
| Colour | `src/theme/themes.css` (6 theme blocks of 21 roles); `src/theme/index.ts` (switching, `theme-color` meta, a favicon redrawn from roles) |
| Primitives | `src/components/ui/` (31 files: Button, Card, Chip, StatusChip, Message, Sheet, ConfirmSheet, Menu, ListRow, DetailList, DetailRow, Segmented, Switch, Skeleton, ProgressBar, CountUp, Poster, Icon, icons.ts, TabIcon, KindIcon, DayHeading, EntryRow, RatingSlider, RangeHistogram, JoinToggle, GoalRing, MicLevel, SpanNav, TimeOfDayBar, ArtTint) |
| App components | `src/components/` (AppHeader, BottomNav, SideRail, Wordmark, AccountSheet, feature cards and pickers) |
| Pure logic | `src/lib/*.ts` with Vitest tests (`sheet.ts`'s swipe rules, `shell.ts`'s tabs, `reveal.ts`'s `motionWanted()`) |
| Mascot | `src/characters/` (Lantern, five moods, drawn only from roles) |
| Dev gallery | `src/views/KitView.vue` at `/kit`, added to the router only under `npm run dev`. Every component in every state, with a theme switch |
| Lint | `scripts/check_colors.mjs`, run first by `npm run build` |

### 1.2 Colour roles (dark; Lantern is the default and the fallback on `:root`)

Every value is written as `R G B` in `themes.css` (e.g. `--accent: 240 177 63`) and mapped in Tailwind as
`rgb(var(--accent) / <alpha-value>)`. Text, status and line roles are the same in every theme, except where noted.

| Role | Use | Lantern (default) | Moonlight | Nebula | Velvet | Glacier | Seafoam |
|---|---|---|---|---|---|---|---|
| `accent` | primary fill, active, links, focus ring | `#F0B13F` | `#9AA8FF` | `#B79CFF` | `#FF7D96` | `#72C9FF` | `#5FE0C3` |
| `accent-hi` | primary hover | `#F7C66A` | `#BCC6FF` | `#CFBDFF` | `#FFA3B5` | `#A0DBFF` | `#8DEBD6` |
| `accent-deep` | mascot metal, darker accent | `#C98A22` | `#6573D1` | `#8667DD` | `#D44A68` | `#3C97D4` | `#2EAE92` |
| `accent-dim` | quiet accent for icons | `#B5873A` | `#7680B5` | `#8C7DBE` | `#B86C7C` | `#5F90B0` | `#5B9E8F` |
| `on-accent` | text or face drawn on the accent | `#1A1206` | `#0B0F2A` | `#170B33` | `#2A0711` | `#04182A` | `#03201A` |
| `accent-glint` | the brightest touch (button top highlight) | `#FFF3D6` | `#EEF1FF` | `#F4EEFF` | `#FFEFF2` | `#EAF7FF` | `#E8FFF9` |
| `good` | on target, saved | `#7AD6AE` | same | same | same | same | **`#A8C6FF`** |
| `warn` | errors and warnings (coral, never red) | `#FF8A6B` | same | same | **`#F0B13F`** | same | same |
| `warn-text` | warn as text | `#FF9D82` | same | same | **`#F5C25E`** | same | same |
| `on-warn` | text on a warn fill | `#2A0F07` | same | same | `#1A1206` | same | same |
| `ground` | page background | `#0B0C10` | `#0A0C13` | `#0C0A12` | `#0E0A0C` | `#090D11` | `#080E0D` |
| `side` | laptop side rail | `#0E0F14` | `#0D1019` | `#110E19` | `#130D10` | `#0C1116` | `#0B1312` |
| `card` | cards, sheets | `#15161D` | `#141826` | `#181425` | `#1B1418` | `#121A21` | `#121B1A` |
| `field` | inputs, detail lists, row hover | `#1B1D26` | `#1A1F30` | `#1F1A2F` | `#231A1F` | `#18222B` | `#182322` |
| `chip` | chips, soft buttons, avatars | `#20222D` | `#202638` | `#261F38` | `#2A2026` | `#1E2934` | `#1D2A28` |
| `raised` | hover of chip, menus, skeletons, selected segment | `#262935` | `#272E42` | `#2D2541` | `#33262D` | `#25313D` | `#243230` |
| `lamp-body` | the mascot's body | `#2A2433` | `#232845` | `#2D2343` | `#35222B` | `#1F2B37` | `#1E302C` |
| `text` | words | `#EEEAE2` | same | same | same | same | same |
| `muted` | second step of grey text | `#A5A3AE` | same | same | same | same | same |
| `faint` | third step (labels, placeholders, notes) | `#8E8C98` (Provenance's Ledger: light `#5E645C`, dark `#9795A1`, changed 2026-12-03, §5.3) | same | same | same | same | same |
| `line` | hairlines and washes; white at an opacity | `255 255 255` | same | same | same | same | same |

**The `line` role is special** (`tailwind.config.js`). Used bare (`border-line`, `divide-line`) it is white at **9%**.
With a fade it is exactly that fade. The fades in use: `/5` hover wash, `/[.06]` row dividers and header border, `/10`
progress track and field ring, `/[.12]` avatar ring, `/[.14]` poster ring and the dashed "add" chip.

**Rules** (REDESIGN_PLAN.md section 4, `scripts/check_colors.mjs`):
- No hex, literal `rgb()`/`hsl()` or Tailwind palette name anywhere in `src` except `src/theme/`. The build fails.
- Each theme must set exactly the 21 roles. Theme ids must agree across `themes.css`, `theme/index.ts` and the early script in `index.html`.
- Contrast 4.5:1 minimum for `text`, `muted`, `accent`, `faint`, `warn-text` and `good` on `ground` and `card`, and for
  `on-accent` on `accent` and `on-warn` on `warn`. The lowest values across six themes are text 14.62, muted 7.06,
  accent 7.44, faint 5.31 (`progress/archive/redesign-phase-0.md`).
- Status colours belong to the theme and must never look like the accent (Velvet's warn is gold; Seafoam's good is blue).
  Every status also carries an icon and words.

**Theme switching** (`index.html`, `src/theme/index.ts`): `data-theme="<id>"` on `<html>`. An inline script in `<head>`
sets it before first paint from `?theme=`, else `localStorage['continuity-theme']`, else `lantern`, so there is no flash.
The same script sets `data-animations="off"` from `localStorage['continuity-animations']`. After sign-in, the account's
saved theme wins (server-side `user_settings.theme`). `syncThemeColor()` sets `<meta name="theme-color">` to `ground`,
and redraws the favicon SVG from the roles.

### 1.3 Typography

- **Fonts** (`index.html`): Google Fonts
  `family=Fraunces:opsz,wght@9..144,400..700&family=Inter:wght@400;500;600;700&display=swap`, with preconnects.
  `--ct-font-ui: 'Inter', system-ui, sans-serif` is used for everything you tap or scan.
  `--ct-font-display: 'Fraunces', Georgia, 'Times New Roman', serif` is used for page titles, sheet titles, day headings,
  empty-state headlines, the wordmark, the big rating number, poster fallback titles and the mascot's words. Buttons stay
  in Inter even inside serif areas.
- **Body:** Inter, antialiased. Inputs are 16 px so iOS doesn't zoom.
- **The scale actually used** (counted across `src/**/*.vue`): `13px` (79 uses) and `15px` (60) are the workhorses,
  beside Tailwind's `text-sm` 14/20 (160) and `text-xs` 12/16 (41).

| Step | Size / line-height / weight | Where |
|---|---|---|
| Display XL | Fraunces 40–44 px, 600, lh 1 | the big rating, stats hero numbers |
| Page title | Fraunces **34 px** (38 px from 1024), 600, lh 1.05, tracking -0.01em (`.page-title`) | every page's large title; entry and goal pages use 28–30 (34–38 lg) |
| Wordmark | Fraunces 19 px (header), 21 px (rail), 600, -0.01em | `Wordmark.vue` |
| Section / sheet title | Fraunces 20 px (`text-xl`), 600 | `Sheet.vue` title, `DayHeading`, empty-state headline |
| Large body | 17 px | a few emphasised lines |
| Body | 15 px, lh ~1.45 (`text-[15px]`) | rows, lede, menus, detail rows, sheet description |
| Body base | 16 px (`text-base`) | inputs, chat bubbles |
| Small | 14 px (`text-sm`) | buttons-sm, chips, messages, labels |
| Caption | 13 px | sublines in rows, compact chips, notes |
| Micro | 12 px (`text-xs`) | tab labels, status chips |
| Eyebrow | **11 px, 600, uppercase, tracking 0.09em, `faint`** (`.eyebrow`) | group labels, dates beside day headings |

Weights: 600 dominates (137 uses), then 500 (23) and 700 (19). Numbers that count or line up use `tabular-nums`.
The lede under a page title is `.page-lede`: 15 px, `muted`, 6 px above.

### 1.4 Spacing, layout and breakpoints

- **Scale:** Tailwind's 4 px steps. Common gaps are 8, 10, 12, 14, 20 and 22 px. Page sections stack at 12–20 px
  (`space-y-3`, `space-y-3.5`, `space-y-5`). Card padding is 12 / 16 / 20 (`Card pad="sm|md|lg"`); rows use 14 px sides.
- **Page column** (`.page-col`): `max-width 672px` (`max-w-2xl`), `padding 16px 16px 24px` (24 px sides from 640). From
  1024 it is `max-width 920px`, `padding 32px 36px 48px`. **`.page-col-wide`** is 1040 px at lg, for grids.
- **Breakpoints:** 640 (`sm`, wider sides), **1024 (`lg`): the side rail replaces the header and tab bar, and sheets
  become dialogs**, 1280 (a third pane on the chat page). Between 640 and 1023 it is the phone layout, centred.
- **Fixed chrome as variables** (`style.css`): `--ct-head-h: calc(52px + env(safe-area-inset-top))`,
  `--ct-nav-h: calc(3.5rem + env(safe-area-inset-bottom))`, `--ct-rail-w: 0`. At ≥1024 these become `0`, `0` and `248px`.
  `.frame` pads the content by all three, and `html` uses them for `scroll-padding-top/bottom`.
- **Safe areas:** `viewport-fit=cover`; the header pads `env(safe-area-inset-top)`; the tab bar, sheet footers and the
  rail use the bottom inset (`max(1.25rem, env(safe-area-inset-bottom))` for sheet bodies).

### 1.5 Radii

`--ct-radius: 16px` (`rounded-card`), `--ct-radius-sheet: 28px` (`rounded-sheet`). From the design board: **posters 6 (Continuity; Provenance's thumbnails are 10, VISUAL_DIRECTION §2.3),
buttons and fields 12 (`rounded-xl`), cards 16, sheets 28, chips fully round.** In-between values in use: 14 px (detail
lists, menus, list cards), 10 px (menu items, rail links), 9 px (a segmented tab inside a 12 px group), 8 px
(`rounded-lg`, the wordmark's focus box). Chat bubbles are `20 20 6 20`.

### 1.6 Elevation and shadows (dark-only recipes)

| Name | Value | Where |
|---|---|---|
| `.lit` (card) | `background: card; box-shadow: inset 0 1px 0 rgb(line/.06), 0 0 0 1px rgb(line/.05)` | every card and sheet: a faint light top edge, no border |
| `.lit-accent` | `inset 0 1px 0 rgb(line/.06), 0 0 0 1px rgb(accent/.35)` | the card being edited |
| `.lit-warn` | `inset 0 1px 0 rgb(line/.06), 0 0 0 1px rgb(warn/.45)` | a card that needs you |
| `.lift:hover` (fine pointer only) | `translateY(-2px)`; `inset 0 1px 0 rgb(line/.08), 0 0 0 1px rgb(line/.12), 0 10px 30px rgb(ground/.7)`; 150 ms ease-out | cards that open a page, on a laptop |
| Primary button | `inset 0 1px 0 rgb(accent-glint/.4)` | `.btn-primary` |
| Hero CTA | `inset 0 1px 0 rgb(accent-glint/.4), 0 6px 18px rgb(accent/.25)` | the chat Send/Talk button (`Composer.vue`) |
| Menu pop-over | `inset 0 1px 0 rgb(line/.08), 0 18px 40px rgb(ground/.75)` on `raised` | `Menu.vue` |
| Poster | `0 8px 20px rgb(ground/.7)` plus an inner ring `inset 0 0 0 1px rgb(line/.14)` | `Poster.vue` |
| Scrim | `ground/.70` (plus `backdrop-blur 3px` at lg) | `Sheet.vue` |
| Chrome | header `ground/.90` + `backdrop-blur` (8 px), bottom border `line/.06`; tab bar `ground/.95` + blur, top border `line` (9%) | `AppHeader`, `BottomNav` |

### 1.7 Motion

Rules (REDESIGN_PLAN.md section 11): motion only marks a change; quick (100–250 ms; only the goal-finished moment is
about 1 s); plain CSS and Vue `<Transition>`, no animation library. **Everything stops** under
`prefers-reduced-motion: reduce` **or** `<html data-animations="off">` (an account setting). One global rule sets
`animation: none; transition: none` on everything, and `motionWanted()` (`lib/reveal.ts`) gates JS-driven motion.
Information never depends on motion.

| Motion | Spec | Source |
|---|---|---|
| Press | `scale(.97)` on `:active`, transitions 100 ms | `.btn` |
| Colour hovers | 100–150 ms | chips, rows, switch |
| Segmented | 120 ms ease-out | `Segmented.vue` |
| Page change | fade in 150 ms ease-out, out 90 ms ease-in (`.page-*`) | `App.vue` + `style.css` |
| Tab tap | 150 ms bounce: 1 → .86 → 1.08 → 1 (`ct-tab-bounce`) | `BottomNav.vue` |
| Sheet | scrim opacity 250 ms; panel `translateY(100%)` → 0, 250 ms ease-out in, ease-in out. At lg: `translateY(12px) scale(.98)`, 200 ms | `Sheet.vue` |
| List enter | opacity + `translateY(-8px)`, 220 ms ease-out | `.entry-enter-*` |
| List leave | opacity 180 ms; height, padding, margin and border fold to 0 over 240 ms ease-in | `.entry-leave-*` |
| Card lift | 150 ms ease-out | `.lift` |
| Progress fill | width 600 ms ease-out, from 0 on mount; segments light with a 35 ms stagger | `ProgressBar.vue` |
| Count up | about 400 ms, eased (`lib/count.ts`) | `CountUp.vue` |
| Skeleton shimmer | 1.4 s ease-in-out infinite, a `line/.06` band sweeping over `raised/.7` | `Skeleton.vue` |
| Header title | fades in (150 ms) once the page's big title scrolls under the header | `AppHeader.vue` |

### 1.8 Icons

No icon library. `components/ui/icons.ts` holds a map of name → SVG path data on a **24×24 grid**, and `Icon.vue`
draws it with `stroke="currentColor"`, `stroke-width` 2 by default (1.8 for tab icons), round caps and joins,
`fill="none"`, `aria-hidden="true"` and `focusable="false"`. A separate `FILLED_ICONS` map holds pause and play, plus
`MORE_DOTS` (⋯). Sizes in use are 12–20 px. About 40 icons: check, alert, stop, clock, ticket, refresh, copy, wifi-off,
spinner, info, lock, moon, bookmark, close, chevrons in four directions, share, swap, search, filter, mic, mic-off, send,
help, no-match, movie, tv, book, calendar, progress, list, people, pin, format, device, grid, home, chart, pencil, trash.
`TabIcon.vue` holds the four bespoke tab drawings: an outline at rest, and at active the accent colour plus a 30% fill of
the current colour on the main shape, never solid.

### 1.9 Component inventory

All in `frontend/src/components/ui/` unless noted. Accessibility is built into each one.

| Component | Variants and props | Spec |
|---|---|---|
| **Button** (`Button.vue` + `.btn*` in `style.css`) | `variant`: primary, soft, quiet, danger · `size`: md, sm · `block` · `busy` · `disabled` · `to` (renders a RouterLink that looks the same) | inline-flex, gap 8, **min-height 46** (sm **44**, sides 16, 14 px), sides 18, radius 12, Inter 15/600. **primary** `accent` / `on-accent`, hover `accent-hi`, glint top edge. **soft** `chip` / `text`, hover `raised`. **quiet** transparent / `muted`, hover `line/.05` + `text`. **danger** `warn` / `on-warn`, hover brightness 1.1 (used only for the two deletes). Disabled: opacity .4, no pointer events. `busy` shows a 14 px spinning `spinner` icon, keeps the label, disables the button and sets `aria-busy`. Legacy aliases: `.primary-button` = primary, `.ghost-button` = soft |
| **Card** (`Card.vue`) | `as` (element) · `pad`: none, sm 12, md 16, lg 20 · `outline`: none, accent, warn · `lift` | `.lit` surface, radius 16 |
| **Chip** (`Chip.vue`) | `mode`: single (`role=radio`, `aria-checked`), multi (`aria-pressed`), add (dashed ghost), action, static (a `<span>`) · `selected` · `dashed` · `tone`: default, accent · `compact` | fully round, 500 weight. Tappable: min-height 44, sides 16, 14 px; compact 36, sides 12, 13 px; static 34. Default `chip` / `text`, hover `raised`. Selected: `accent` / `on-accent` 600, hover `accent-hi`. Selected + dashed: `accent/.10` with a dashed accent border. Add: transparent, `faint`, inset ring `line/.14`. Wrap a set in `role=radiogroup` or `role=group` |
| `.chip` (CSS class) | display tag | round, 1 px `line` border, 10 px sides, 2 px vertical, 12 px, `muted` |
| **StatusChip** | `tone`: good, warn, neutral, accent · `icon` | min-height 26, sides 10, gap 5, 12 px/600, round. good `good/.13` + `good` with a check icon; warn `warn/.14` + `warn-text` with an alert icon; neutral `chip` + `muted`; accent `accent/.15` + `accent`. Icon 12 px, stroke 2.5 |
| **Message** (inline alert) | `tone`: info, warn, stop, good · `icon` · `live`: alert, status, none · `#action` slot | flex, gap 10, padding 11/13, radius 12, 14 px/1.45. info `field` + `text` (refresh icon); warn `warn/.10` + `warn-text` (alert); stop `warn/.16` + `warn-text` + inset ring `warn/.45` (stop icon, `role=alert` by default); good `good/.10` + `good` (check). Icon 16 px, stroke 2.2. **There are no toasts in Continuity**: feedback is inline Messages, button `busy` states and list motion |
| **Sheet** (bottom sheet / dialog) | `modelValue` · `title` · `description` · `role`: dialog, alertdialog · `dismissible` · `closeWith`: any, escape · `titleClass` · slots `leading`, `trailing`, `footer` | Teleported; `aria-modal`, labelled by the title and described by the description. Focus moves in (to `[data-autofocus]` or the first control), Tab is trapped, focus returns to the opener on close. Escape closes only the top sheet (a module-level stack). The page behind is scroll-locked. A swipe on the handle or header closes it at 110 px, or a flick of ≥40 px at ≥0.6 px/ms (`lib/sheet.ts`). **Phone:** full width up to 672, top radius 28, max-height `100dvh - 40px`, 40×5 `raised` handle, header with Fraunces 20 title and a 44 px round `chip` close button, scrolling body with 12 px gaps, footer above the safe area. **≥1024:** a centred dialog, max 560 px wide, radius 28 all round, max-height `min(836px, 100dvh - 4rem)`, no handle or swipe, scrim blurred 3 px |
| **ConfirmSheet** | `title` · `message` · `confirmLabel` · `cancelLabel` · `danger` · `busy` · `dontAsk` (v-model, optional checkbox) | A Sheet with `role=alertdialog`. Buttons are stacked full width, the yes first (primary, or danger for deletes) and Cancel second (soft). **On a delete, focus starts on Cancel** so a stray Enter can't delete. Not dismissible while `busy`; Escape, outside tap and swipe all count as Cancel |
| **Menu** (⋯) | `items: {id, label, icon?, danger?}[]` · `label` | 44 px round trigger (`faint`, hover `chip`) with `aria-haspopup=menu` and `aria-expanded`. The list is up to 232 px wide, radius 14, on `raised`, padding 6, with the pop-over shadow. It flips above the trigger when there's no room over the tab bar. Items: min-height 46, radius 10, 12 px sides, 15/500, icon 18. A danger item sits last, under a `line/.10` rule, in `warn-text`. Full keyboard: arrows, Home, End, Escape returns focus; Tab or an outside tap closes |
| **ListRow** | `title` · `note` · slots `leading`, `tag`, default (subline) | The whole row is one button: min-height 60, gap 12, sides 14, padding 8, top border `line/.06` (none on the first). Title 15/600, subline 13 `muted`, note 13 `faint`. Hover (fine pointer) `field`; focus is an inset 2 px accent ring. Rows sit in a `.lit` card |
| **DetailList / DetailRow** | list `label` (eyebrow) · row `label`, `value`, `placeholder` ("Add"), `icon`, `accent`, `open` (v-model), `readOnly`, `wide` | List: radius 14, `field` background, 9% dividers. Row: a min-height 52 button with a 16 px `faint` icon, label 15/500, value right-aligned (`muted`, or `faint` placeholder, or `accent` 600 when open), and a chevron right or up. It opens its editor in place under the row (`aria-expanded`, `aria-controls`), indented 42 px. This is Apple's Settings "one line that opens in place" |
| **Segmented** | `options` · `label` · `look`: tabs, pill | A real radio group (arrows, Home and End move and choose). **tabs:** grid with 4 px padding, radius 12, `card`, inset `line/.06`; each tab min-height 38, radius 9, 14/500 `muted`; selected `raised` + `text` 600. **pill:** inline group with 3 px padding on `field`, round; each pill min-height 38, 12 px sides, 13/500; selected `accent` / `on-accent` |
| **Switch** | `modelValue` · `labelledby` · `disabled` | `role=switch`, 52×30, round. On: `accent` with an `on-accent` knob at left 25. Off: `raised` + ring `line/.10` with a `text` knob at left 3. 24 px knob, 150 ms |
| **Skeleton** | `variant`: line, block, circle, poster, entry, card, row · `count` · `label` · `height` | `role=status`, shapes `aria-hidden`, one sr-only label ("Loading Previously"). Shapes: line 14 px round (the last of several at 60%), block radius 16, circle 40, poster 76 wide at 2:3 radius 6, entry (poster + 3 lines), card (lit, title, bar, line), row (38 px circle + 2 lines, min-height 60) |
| **ProgressBar** | `value` · `max` · `label` · `valueText` · `glow` · `segments` · `tone`: accent, muted | `role=progressbar` with value text. Track 8 px round `line/.10`, fill `accent` (muted: `faint`). Segmented version: gaps of 4, radius 3, `raised` or `accent`. `glow` is `0 0 12px accent/.6` |
| **CountUp** | `value` · `suffix` | tabular numbers; screen readers hear only the final value |
| **Poster** | `src` · `title` · `width` (40/54/76/96/112/128) · `fluid` · `fill` · `decorative` | Always 2:3, radius 6, lazy image, ring and shadow (1.6). With no image, the title sits in Fraunces on one of six role-based gradient tints, picked by a hash of the title |
| **DayHeading** | `label` · `date` · `level` · `sticky` | a real `h2`–`h4`: Fraunces 20 label plus an eyebrow date. Sticky version: `ground/.95` with blur |
| **Icon / TabIcon / KindIcon** | see 1.8 | decorative, `aria-hidden` |
| Others (Continuity-specific) | EntryRow (card, detailed, simple and day densities), RatingSlider, RangeHistogram, JoinToggle, GoalRing, MicLevel, SpanNav, TimeOfDayBar, ArtTint | not needed in Provenance, but EntryRow's "one row layout everywhere" idea is |
| **`.field`** (input class in `style.css`) | — | full width, radius 12, `field` background, padding 12/16, **16 px** text, inset ring `line/.10`, `faint` placeholder; focus is a 2 px `accent` ring with no outline. Date inputs drop native styling and are 50 px tall; `select` has explicit `field`/`card` colours (Windows dark-mode fix). Login fields are 52 px tall. **Labels:** 14/600, `text` at 85%, 8 px below (`LoginView.vue`) |
| **`.eyebrow`, `.page-title`, `.page-lede`, `.page-col(-wide)`, `.bar`, `.bubble-user`** | — | see 1.3 and 1.4 |

### 1.10 Shell and navigation

- **AppHeader** (`components/AppHeader.vue`, <1024 only): fixed, 52 px plus the top safe area, `ground/.90` + blur,
  bottom border `line/.06`. Inside a 672 px column: the **Wordmark** at left; in the centre the page's name, which fades
  in once the page's `[data-page-title]` element scrolls under the bar (IntersectionObserver); at right the **Account
  button**, a 44 px target holding a 34 px `chip` circle with the email's initial (15/600, ring `line/.12`).
- **Wordmark** (`components/Wordmark.vue`): a tiny lamp (64-grid SVG; `stroke-accent` ring, `fill-accent-deep` cap and
  base, `fill-lamp-body` body, `fill-accent` glass) plus "Continuity" in Fraunces 600, -0.01em. Sizes: md 20 px lamp and
  19 px text (header), lg 22 and 21 (rail), site 22 and 20→24 (front door). It links home, min-height 44.
- **BottomNav** (<1024): fixed, `ground/.95` + blur, top border `line`, bottom safe area. Four equal tabs, each 56 px
  tall, 12 px label always shown under the icon. The icon (22 px) sits in a 56×30 pill that fills `accent/.15` when
  active; active text is `accent` 600, inactive `muted` 500. A 150 ms bounce on tap, and `aria-current=page`.
- **SideRail** (≥1024): fixed, 248 px wide, `side` background, right border `line/.06`, padding 20/14, gap 22. Wordmark
  lg, then tab links (min-height 44, radius 10, 15 px, icon 20; active `accent/.12` + `accent` 600; hover `card` + `text`),
  then a "Goals" eyebrow list (dots that differ by shape as well as colour, so they don't rely on colour), and at the
  bottom the Account button (initial, "Account", and the email).
- **Account sheet** (`components/AccountSheet.vue`): Apple's Settings layout. The initial in a 68 px circle with an
  accent ring offset 2, the email, then groups: an eyebrow heading over a `.lit` card of `.acc-row` rows (min-height 54,
  sides 14, 15 px, dividers `line/.06`, sublines 13 `muted`). Each row shows its current value, and either has a Switch or
  opens a sub-page inside the sheet with a Back button in the `leading` slot.
- **Page frame** (`App.vue`): `.frame` pads for the header, tab bar and rail; pages cross-fade; the browser tab reads
  "Page · Continuity".
- **Install:** `manifest.webmanifest`, 180/192/512 icons, Apple meta tags with a translucent status bar, and
  `theme-color` following the theme. No service worker.

### 1.11 Accessibility patterns (cross-cutting)

- **One focus ring** for every interactive element: `outline: 2px solid accent; outline-offset: 2px` on `:focus-visible`
  (`style.css`). Inputs and rows use inset rings instead.
- **Tap targets:** every tappable control is ≥44 px (buttons 46/44, chips 44, close and menu 44, list rows 60, detail
  rows 52, segmented 38 inside a 44 group). Display-only chips can be smaller.
- **Never colour alone:** StatusChip and Message pair every colour with an icon and words; rail dots differ by shape.
- **Roles built in:** radio and pressed chips, `role=switch`, menu keyboard handling, sheets as real modal dialogs,
  `aria-expanded` on disclosure rows, skeletons with a single spoken label, progress bars with value text, decorative
  icons hidden.
- **Reduced motion and an in-app animation switch** both stop all motion.
- Large titles are real `h1`s (`data-page-title`, sometimes `tabindex=-1` so focus can land there after navigation).

---

## 2. Provenance's current styling and components

Sources: `frontend/src/style.css` (190 lines), `frontend/index.html`, `frontend/src/App.vue`, 8 views and 15 components
in `frontend/src/{views,components}` (about 3,200 lines; every one has a `<style scoped>` block).

### 2.1 Stack

Vue 3.5, **plain JavaScript** (`<script setup>`, no TS), vue-router 4, **no Pinia** (small reactive modules in
`src/lib/`), **no Tailwind and no PostCSS config**, tests through `node --test` on `src/**/*.test.js` (logic only).
Fonts are system fonts only: no web fonts are loaded.

### 2.2 Tokens today (`frontend/src/style.css`)

Hex values, one light block on `:root` and a dark block under `@media (prefers-color-scheme: dark)`.
`color-scheme: light dark`, and two `theme-color` metas (`#f5f3ee` light, `#131614` dark) in `index.html`.

| Token | Light | Dark | Closest Continuity role |
|---|---|---|---|
| `--bg` | `#f5f3ee` | `#131614` | `ground` |
| `--surface` | `#fffdf9` | `#1b1f1c` | `card` |
| `--surface-2` | `#edeae3` | `#252a26` | `chip` (also used as hover, like `raised`) |
| `--field` | `#ffffff` | `#202521` | `field` |
| `--text` | `#1d211f` | `#e8eae5` | `text` |
| `--muted` | `#5d645f` | `#a3aaa4` | `muted` |
| `--faint` | `#8a908b` (**2.94:1 on bg, fails**) | `#7b827c` (**4.23:1 on surface, fails**) | `faint` |
| `--line` | `rgb(29 33 31 / .12)` | `rgb(255 255 255 / .10)` | `line` (but with the alpha baked in) |
| `--accent` | `#2f6b57` (forest green) | `#7dbea3` (sage) | `accent` |
| `--accent-hi` | `#275a49` | `#96cdb6` | `accent-hi` |
| `--accent-soft` | `rgb(47 107 87 / .1)` | `rgb(125 190 163 / .14)` | `accent/.10–.15` |
| `--on-accent` | `#ffffff` | `#0f1a15` | `on-accent` |
| `--danger` | `#a93a28` | `#ef8b75` | `warn` / `warn-text` |
| `--danger-soft` | `rgb(169 58 40 / .09)` | `rgb(239 139 117 / .12)` | `warn/.10` |
| `--warn-soft` / `--warn-line` | `#fbf1dc` / `#e3c98d` | `#2c2516` / `#6b5523` | none (an amber "AI isn't sure" state, unique to Provenance) |
| `--shadow` | `0 1px 2px rgb(0 0 0/.05), 0 4px 16px rgb(0 0 0/.05)` | `0 1px 2px rgb(0 0 0/.3)` | `.lit` |
| `--font-ui` | `system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif` | | Inter |
| `--font-title` | `ui-serif, 'Iowan Old Style', 'Palatino Linotype', Georgia, serif` | | Fraunces |
| `--radius` | `14px` | | 16 |
| `--tap` | `44px` | | 44 |

There is no "good" role (success shows in `--accent`), no `raised`, and no `side`.

### 2.3 Global classes (`style.css`) and how much they're used

| Class | Spec today | Uses in templates |
|---|---|---|
| `.btn` + `-primary`, `-soft`, `-quiet`, `-danger`, `-danger-quiet`, `-sm`, `-block` | min-height 44, sides 18 (sm 12), radius 12, 15/600, press `scale(.98)`, disabled opacity .45; `color-mix` hovers | 68 / 20 / 24 / 19 / 1 / 4 / 24 / 10 |
| `.card`, `.card-pad` | `surface` background, 1 px `line` border, radius 14, `--shadow`; padding 16 | 21 / 16 |
| `.field` (label wrapper: grid, gap 6) + `span`/`.label` (14/600 `muted`) | **The name clashes with Continuity's `.field`, which is the input itself** | 20 / 7 |
| `.input` | min-height and height 44, padding 10/12, `field` background, 1 px `line` border, radius 10, 16 px; focus is a 2 px accent outline | 22 |
| `.notice` + `-error`, `-warn`, `-info` | padding 12/14, radius 10, 15 px; text only, no icon | 37 / 17 / 8 / 13 |
| `.chip`, `.chips` | 44 px round, 1 px `line` border, `surface` background, 15/500 | 3 / 1 |
| `.seg` | segmented radio group: bordered, 44 px, selected `accent-soft` + `accent` | 2 |
| `.check` | 44 px row with a 22 px native checkbox, `accent-color` | 2 |
| `.flag-note`, `.flagged` | an amber dashed "?" note on AI-proposed values (S10) | 5 |
| `.fab` | fixed pill, 52 px tall, drop shadow, "+ Add item" | 1 |
| `.topbar`, `.brand`, `.nav`, `.page`, `.page.wide`, `.stack`, `.row`, `.spacer`, `.muted`, `.small`, `.sr-only` | sticky top bar with blur; page column 640 px (wide 1040), padding 16 with 96 px bottom; utility helpers | `.stack` 27, `.muted` 48, `.small` 50 |

### 2.4 Components and views

- **Shell** (`App.vue`): a sticky `.topbar` with the "Provenance" brand (serif text, no mark) and two quiet buttons,
  About and Sign out. No tab bar, no side rail, no account sheet, no page transitions. A floating "+ Add item" FAB on
  the items list.
- **ConfirmSheet** (`components/ConfirmSheet.vue`): a teleported scrim (`rgb(0 0 0/.35)`) and a bottom sheet with radius
  20 that becomes a centred dialog from 560 px. `role=alertdialog` and focus on open. **No focus trap, no return of
  focus, no scroll lock, no swipe, no slide motion.** Escape works only while focus is inside. Cancel and the danger
  button sit side by side.
- **Lists:** `ItemsView.vue` has collapsible category groups in `.card`s with 64 px item rows, a 48 px square thumbnail
  (radius 8) or an initial fallback in the serif, and two "intake" link cards with a 40 px `accent-soft` icon tile.
  `IntakeView`, `UploadList` and `IntakeGrid` each define their own row and thumbnail styles (64, 52 and 36 px).
- **Key-value details:** `ItemDetailView.vue` and `CategoryFields.vue` use `<dl>` grids with a 38% label column and
  `line` dividers. Their nearest Continuity equivalent is DetailList / DetailRow `readOnly`.
- **Forms:** `ItemForm`, `CategoryFields`, `CategoryPicker` (a custom combobox list), `OccasionPicker`, `CatalogMatch`
  (radio cards with an `accent-soft` selected state), `ConflictPanel`, `DuplicatePrompt`, `FollowUps` (an `accent-soft`
  panel with a 0.8 rem uppercase "who" label, close to the eyebrow), `<details>` "More" disclosure with a `›` chevron.
- **Empty state:** one, on `ItemsView`: a card with a 56 px line-drawn box icon, a serif 1.25 rem headline, a 34ch lede
  and a primary CTA. Close to Continuity's pattern.
- **Loading:** plain text ("Loading your items…", "Loading…" in a button), and a pulsing dot or bar on intake jobs. No
  skeletons.
- **Icons:** inline SVGs pasted into templates (camera, barcode, box), each 24 grid with stroke 1.8, plus the text
  character `›` used as a chevron in four places. No icon component.
- **Full-screen photo viewers** (`IntakePhoto.vue`, `ItemDetailView.vue`): `rgb(0 0 0/.92)` backdrops. Along with the
  camera viewport in `BarcodeScanner.vue` (`#000`, white frame), these are the only colour literals outside `style.css`
  (8 in all).
- **Accessibility today:** the same focus-ring rule as Continuity; 44 px `--tap` everywhere; reduced motion stops all
  transitions; `aria-expanded` on group headers; `role=alert` on errors; sr-only helper. Gaps: ConfirmSheet's dialog
  behaviour (above), the sign-in "tabs" are `role=tab` without a tabpanel or arrow keys, and notices rely on colour plus
  words but no icon.
- **Responsive:** phone first. Breakpoints at 380, 520, 560 and 900 (the review screens put the photo beside the form),
  and the FAB and sticky bars centre with `max(16px, calc(50vw - 304px))`. No laptop layout beyond wider columns.

---

## 3. Gap table

**adopt** = take as is · **adapt** = take the pattern, change values or scope · **skip** = not now.

| Element | Continuity | Provenance | Call | Why |
|---|---|---|---|---|
| Colour model | 21 roles as `R G B`, fade-able; lint + contrast check in the build | ~18 hex vars with alpha baked in; no check | **adopt** | Same names make code, docs and later a shared package portable; triplets give `rgb(var(--x) / a)` fades and remove the `color-mix` workarounds |
| Role names | `ground side card field chip raised text muted faint line accent* good warn* on-*` | `bg surface surface-2 field text muted faint line accent* danger* warn-soft` | **adopt** names; **adapt** to add `flag` and `flag-line` for the AI-unsure state | One vocabulary across both repos |
| Light mode | none | system light and dark | **adapt** (keep both in Provenance) | A daylight, photo-taking inventory app; a real identity difference. Elevation needs its own light recipe (see 6.2) |
| Multiple themes / Look page | 6 themes, picker, saved per account | none | **skip** for now; build the token file as `[data-theme]`-ready | Not needed for the demo; the structure costs nothing |
| Early theme script, no flash | yes | not needed (pure CSS media query) | **adapt**: only if a manual light/dark override is added | |
| `theme-color` per theme | JS from `ground` | two static metas | **keep** Provenance's; update the values | |
| Colour lint | `scripts/check_colors.mjs` | none | **adopt** (port, adapt to the two schemes) | Provenance's `faint` already fails 4.5:1 in both schemes; a check would have caught it |
| UI font | Inter 400–700 | system-ui | **adopt** | The strongest family signal |
| Display font | Fraunces (opsz 9–144, 400–700) | ui-serif / Iowan / Palatino | **adopt** | Same |
| Type scale | 11 / 12 / 13 / 14 / 15 / 16 / 20 / 34 (38 lg) | 16 base, h1 1.6 rem (25.6 px), `.small` 14, assorted rem | **adopt** | |
| Eyebrow label | 11/600 uppercase .09em `faint` | FollowUps' `.who` is close (0.8 rem, .04em) | **adopt** | Shared signature detail |
| Page title + lede | Fraunces 34/1.05, lede 15 `muted` | h1 25.6 px serif | **adopt** | |
| Radii | 6 / 12 / 14 / 16 / 28 / full | 8 / 10 / 12 / 14 / 20 / full | **adopt** | Shape is family |
| Card surface | `.lit`: faint top light edge, no border | 1 px border + soft drop shadow | **adopt** in dark; **adapt** in light (hairline ring + soft shadow) | A light top edge is invisible on light backgrounds |
| Buttons | 46 / 44 px, press .97, four looks, `busy` spinner, `to` | 44 px, press .98, five looks incl. `danger-quiet` | **adopt**; keep `danger-quiet` as a fifth variant | Provenance uses quiet deletes on job rows |
| Inputs | `.field`: radius 12, ring not border, ≥48 px, 16 px | `.input`: radius 10, border, 44 px | **adopt** values; **rename** carefully (Provenance's `.field` is the label wrapper) | |
| Labels | 14/600 `text` at 85%, gap 8 | 14/600 `muted`, gap 6 | **adopt** | |
| Chips | Chip with 5 modes and ARIA | one `.chip` class, 3 uses | **adopt** | The category, sealed and condition one-tap answers become proper radios |
| Segmented | tabs and pill looks, keyboard radios | `.seg` (native radios, bordered) | **adapt**: keep native radios (already accessible), restyle to the tabs look | Native radios are fine; only the look changes |
| Switch | `role=switch` 52×30 | none (checkboxes) | **adopt** when settings arrive | |
| Status chip | 4 tones with an icon | `.tag` pills in IntakeView and CatalogMatch | **adopt** | Intake job status, "Best match", "Sealed" |
| Inline messages | Message with icon and live region | `.notice` (text only) | **adopt** | 37 uses: biggest single "feels like Continuity" win after buttons |
| AI "not sure" flag | n/a | `.flag-note`, `.flagged` dashed amber | **keep** (Provenance's own), restyle with tokens | Unique to Provenance; Continuity's nearest is the accent "changed" underline |
| Sheet | full dialog: trap, stack, swipe, scroll lock, laptop dialog | ConfirmSheet only, partial dialog | **adopt** | Accessibility gap as well as a look gap |
| ConfirmSheet | stacked buttons, Cancel focused on delete | side by side, focus on sheet | **adopt** | |
| Menu (⋯) | yes | none | **adopt** | Item detail actions (edit, delete, share) |
| Toasts | none | none | **skip** | Neither app uses them; keep feedback inline |
| Empty state | lit card, mascot, Fraunces 20, `muted` lede, CTA | card, line icon, serif 20, lede, CTA | **adapt** (Provenance's mark instead of a mascot) | Already close |
| Skeletons | Skeleton with 7 shapes and shimmer | "Loading…" text | **adopt**; add a `thumb-row` shape | |
| Progress bar | animated, segmented, glow | upload bar 6 px | **adopt** | Uploads, intake batches, "what am I missing?" (S15) |
| List rows | ListRow 60 px, lit card, hover `field` | three slightly different row styles | **adopt** + a thumbnail slot | One row layout everywhere (Continuity's EntryRow lesson) |
| Key-value details | DetailList / DetailRow, opens in place | `<dl>` 38% grid | **adapt**: DetailRow `readOnly` for display, opening rows for editing later | |
| Posters / thumbnails | 2:3 Poster, ring, shadow, tinted title fallback | square 48 px with initial | **adapt**: a square or 4:3 `Thumb` with the same ring, radius and tint fallback | Provenance photographs objects, not one-sheets |
| Icons | `icons.ts` map + `Icon.vue`, 24 grid, stroke 2 (Provenance draws at 1.8, VISUAL_DIRECTION §4) | inline SVGs, `›` characters | **adopt** the component and shared glyphs; add Provenance glyphs (camera, barcode, box, tag, photo, gift) | |
| Header | 52 px fixed, wordmark, scroll title, account button | sticky topbar, text brand, About + Sign out | **adopt** | |
| Bottom tabs / side rail | 4 tabs <1024, 248 px rail ≥1024 | none | **adapt**: only once Provenance has 3–4 destinations (Things, Add, Collections, Occasions after S14) | The tab set is an IA call (another analyst's topic) |
| Account sheet | Settings-style groups | About page + Sign out button | **adopt** (About moves inside it, as Continuity did) | |
| Wordmark | lamp mark + Fraunces | text only; favicon a "P" in a green square | **adapt**: the bell jar with a gem + Fraunces (VISUAL_DIRECTION §3) | Identity |
| Mascot | Lantern, five moods | none | **skip** for now (open question) | Continuity's plan sketched an "Archivist" character (REDESIGN_PLAN.md section 3), which would fit Provenance one day |
| FAB | none (actions live in the page or tab bar) | "+ Add item" pill | **open question**: keep until there's an Add tab | |
| Focus ring | 2 px accent, offset 2 | identical | **keep** | Already shared |
| Tap targets | ≥44 everywhere | ≥44 everywhere | **keep** | Already shared |
| Reduced motion | global stop + in-app switch | global stop | **adopt** the motion tokens; the switch later | |
| Motion set | press, page fade, sheet slide, list enter and leave, bars, count-up | press, chevron rotate, pulse | **adopt** | |
| Breakpoints | 640 / 1024 / 1280 | 380 / 520 / 560 / 900 | **adapt**: 640 and 1024 as the main ones; keep 900 for photo-beside-form until the rail lands | |
| Safe areas | header, nav, sheets, rail | topbar, FAB, sticky bars | **keep** | Already handled |
| PWA install | manifest, icons, Apple meta | favicon only | **adopt** (small) | Same "it's an app" feel on the Home Screen |
| Dev gallery `/kit` | dev-only route | none | **adopt** | How every later session checks a primitive in both schemes |
| Component folder | `components/ui/` for primitives | flat `components/` | **adopt** | |
| TypeScript | yes | no | **skip** | Not a design-system concern; props via `defineProps({...})` work the same |

---

## 4. Porting strategy: Tailwind (decided by Ethan), and how to adopt it

**Decision:** Provenance adopts Tailwind, matching Continuity. The other two options are dropped:
- **(b) Tokens plus plain CSS:** dropped because every Continuity component would need translating from utilities into
  CSS by hand, forever. With Tailwind they copy across nearly verbatim.
- **(c) A shared token package:** dropped because packaging and versioning across two separately deployed class
  projects costs more than it saves. The preset below is written so it could become that package later without changes.

### 4.1 Versions and setup (Vue 3 + Vite, plain JS)

Match Continuity's major version: **Tailwind 3.4**, not 4. Version 4 drops `tailwind.config.js` for CSS-first config, and
both repos would have to move together. Exact versions from `continuity-redesign/frontend/package.json`:

```bash
cd frontend
npm install -D tailwindcss@^3.4.19 postcss@^8.5.6 autoprefixer@^10.4.23
```

Files to add or change (no Vite plugin is needed: Vite picks up `postcss.config.js` by itself):

| File | What |
|---|---|
| `frontend/postcss.config.js` | `export default { plugins: { tailwindcss: {}, autoprefixer: {} } }` (identical to Continuity's) |
| `frontend/tailwind.sister.js` | **the shared-shape preset** (4.3): role colours, fonts, radii, the `line` hairline. Kept identical in shape to Continuity's config, so a later shared package is a copy |
| `frontend/tailwind.config.js` | Provenance's config (4.3): `presets: [sister]`, `content`, `safelist`, Provenance-only roles |
| `frontend/src/theme/schemes.css` | the colour roles as `R G B`, light and dark (section 6.1), the equivalent of Continuity's `themes.css` |
| `frontend/src/style.css` | becomes the Tailwind entry, with the legacy rules in the middle (4.4) |
| `frontend/src/main.js` | import `./theme/schemes.css` then `./style.css` (one entry; Continuity imports `style.css`, which holds the `@tailwind` lines) |
| `frontend/index.html` | fonts and `theme-color` values (6.2) |
| `scripts/check_colors.mjs` | ported from Continuity (S20) |

### 4.2 How light and dark keep working

- **Roles switch, classes don't.** As in Continuity, every Tailwind colour is `rgb(var(--role) / <alpha-value>)`.
  `schemes.css` redefines the roles under `@media (prefers-color-scheme: dark)`, so `bg-card text-muted` is right in both
  schemes. **No `dark:` variants in components** (the colour check bans them, 4.6). Set `darkMode: 'media'` only so that
  a stray `dark:` behaves predictably.
- **Elevation is the one place light and dark differ in kind.** Continuity's `.lit` light top edge disappears on paper.
  So `.lit`, `.lift`, the primary button glint, the menu shadow and the thumbnail shadow read per-scheme variables
  (`--pv-shadow-lit`, `--pv-shadow-lift`, `--pv-shadow-pop`, `--pv-shadow-thumb`, `--pv-btn-glint`) defined in
  `schemes.css`. In dark their values are exactly Continuity's.
- **The hairline differs:** white at 9% in dark, ink at 12% in light. The preset's `line` function reads the bare alpha
  from `--pv-hairline-a`, not a hard-coded 0.09 as Continuity does.
- A manual Light / Dark / System setting later needs only `data-scheme` on `<html>`; the selectors in 6.1 already allow it.

### 4.3 Preset and config drafts

`frontend/tailwind.sister.js` (the shared shape; Continuity's `tailwind.config.js` maps the same roles):

```js
// The sister preset: what Continuity and Provenance share. Every colour is a role from the app's own scheme or theme
// file (Provenance: src/theme/schemes.css; Continuity: src/theme/themes.css), held as R G B so it can fade
// (bg-accent/15). Components never name a palette colour; scripts/check_colors.mjs fails the build if one does.
const role = (name) => `rgb(var(--${name}) / <alpha-value>)`

export default {
  theme: {
    // Replace, not extend: Tailwind's palette (red-500, gray-400...) doesn't exist here at all.
    colors: {
      transparent: 'transparent',
      current: 'currentColor',
      inherit: 'inherit',
      accent: role('accent'),
      'accent-hi': role('accent-hi'),
      'accent-deep': role('accent-deep'),
      'accent-dim': role('accent-dim'),
      'accent-glint': role('accent-glint'),
      'on-accent': role('on-accent'),
      good: role('good'),
      warn: role('warn'),
      'warn-text': role('warn-text'),
      'on-warn': role('on-warn'),
      ground: role('ground'),
      side: role('side'),
      card: role('card'),
      field: role('field'),
      chip: role('chip'),
      raised: role('raised'),
      text: role('text'),
      muted: role('muted'),
      faint: role('faint'),
      // Bare (border-line, divide-line) it is the scheme's hairline; with a fade (bg-line/5) it is exactly that fade.
      // Tailwind hands a bare use its own opacity variable, so "starts with var(" means no fade was asked for.
      line: ({ opacityValue }) =>
        `rgb(var(--line) / ${opacityValue === undefined || opacityValue.startsWith('var(') ? 'var(--pv-hairline-a, 0.09)' : opacityValue})`,
    },
    extend: {
      fontFamily: { ui: ['var(--pv-font-ui)'], display: ['var(--pv-font-display)'] },
      borderRadius: { card: '16px', sheet: '28px', thumb: '6px' },
      // Optional names for Continuity's arbitrary sizes; text-[15px] etc. work too, so copied components need no edits.
      fontSize: {
        eyebrow: ['11px', { lineHeight: '16px', letterSpacing: '0.09em', fontWeight: '600' }],
        caption: ['13px', { lineHeight: '18px' }],
        body: ['15px', { lineHeight: '1.45' }],
        title: ['34px', { lineHeight: '1.05', letterSpacing: '-0.01em', fontWeight: '600' }],
      },
      borderColor: { DEFAULT: 'rgb(var(--line) / var(--pv-hairline-a, 0.09))' }, // preflight's default border
      transitionDuration: { press: '100ms', fast: '150ms', sheet: '250ms' },
    },
  },
}
```

`frontend/tailwind.config.js`:

```js
import sister from './tailwind.sister.js'

const role = (name) => `rgb(var(--${name}) / <alpha-value>)`

export default {
  presets: [sister],
  darkMode: 'media', // components never use dark:, the roles switch (schemes.css)
  content: ['./index.html', './src/**/*.{vue,js}'],
  // Classes built from a variable can't be seen by the scan (Continuity's Button lost its fills this way in its phase 1).
  safelist: ['btn-primary', 'btn-soft', 'btn-quiet', 'btn-danger', 'btn-danger-quiet', 'btn-sm', 'btn-block',
    'lit', 'lit-accent', 'lit-warn'],
  theme: {
    extend: {
      colors: {
        // Provenance's own roles: the AI-isn't-sure state, and the mark's shadow side (Continuity's is lamp-body).
        flag: role('flag'),
        'flag-line': role('flag-line'),
        'mark-body': role('mark-body'),
      },
    },
  },
  plugins: [],
}
```

### 4.4 The CSS entry, and the cascade that lets old and new live together

`frontend/src/style.css` becomes:

```css
/* Non-colour tokens (colours are in theme/schemes.css). */
:root {
  --pv-font-ui: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  --pv-font-display: 'Fraunces', Georgia, 'Times New Roman', serif;
  --pv-head-h: calc(52px + env(safe-area-inset-top, 0px));
  --pv-nav-h: 0px;   /* calc(3.5rem + env(safe-area-inset-bottom, 0px)) once tabs exist */
  --pv-rail-w: 0px;  /* 248px from 1024 once the rail exists */
  --tap: 44px;       /* legacy; kept until the last scoped style using it is gone */
}

@tailwind base;
@tailwind components;   /* Continuity's @layer components block (.btn*, .lit*, .field, .eyebrow, .page-*) */

/* ---- Legacy Provenance rules, unlayered and deliberately here: ----
   after base, so legacy h1/body/button rules beat preflight;
   before utilities, so a utility on the same element always wins.
   Each session moves rules out of here; S26 deletes what is left. */
...today's style.css rules, with variables converted (4.5)...

@tailwind utilities;

/* Motion, focus ring, reduced motion and the animation switch: copied from Continuity's style.css. */
```

Tailwind 3 allows `@tailwind` directives anywhere in the file, and unlayered CSS is never purged, so the legacy rules
can't disappear by accident. (Rules inside `@layer components` *are* dropped when their class isn't found in `content`,
which is why the Continuity classes are safelisted.)

**Preflight (Tailwind's reset) casualties, checked against today's markup:**

| Preflight does | Effect on Provenance today | Fix in S20 |
|---|---|---|
| `h1`–`h6` font-size and weight inherit | `h1`, `h2`, `h3` are re-set in legacy `style.css`, which comes later and wins. There are no `h4` tags | none |
| `ul, ol { list-style: none; margin: 0; padding: 0 }` | all 7 `<ul>`s already set this | none |
| `fieldset { margin: 0; padding: 0 }` | all 3 fieldsets carry `.card-pad`, a class that beats the element reset | none |
| `img, svg { display: block }` | inline SVGs sit in grid tiles (`.ic`, empty state), so this is fine; watch any SVG inside running text | check in the browser walk |
| `::placeholder { color: theme(colors.gray.400) }` | the palette is removed, so it falls back to `#9ca3af`, a raw grey | add `::placeholder { color: rgb(var(--faint)) }` to the base layer |
| `summary { display: list-item }` | `ItemForm`'s "More" `summary` sets `display: flex` in scoped CSS, which wins | none |
| `button { background: transparent; cursor: pointer }`, inherited font | legacy `.btn*` and scoped button rules set their own backgrounds | none |
| `*` gets `border-width: 0; border-style: solid; border-color: <DEFAULT>` | every legacy border is a full shorthand; the default colour is set to the hairline in the preset | none |

**Utility names that also exist as Provenance class names** (checked across every template): `block` (scoped
`display: block`), `sticky` (scoped `position: sticky` plus more), `sr-only` (same meaning), `group` (Tailwind emits
nothing for it). All are harmless.

### 4.5 Migrating the variables and scoped styles without breaking either scheme

**Step 1, one mechanical sweep (S20).** Eight variable names are the same in both apps but change format, from a full
colour to `R G B` numbers: `--accent`, `--accent-hi`, `--on-accent`, `--text`, `--muted`, `--faint`, `--field`, `--line`.
They can't be aliased, so every use converts at once. This is about 170 `var()` uses across `style.css` and the 23 scoped
blocks:

| Today | After | Uses |
|---|---|---|
| `var(--accent)`, `var(--accent-hi)`, `var(--on-accent)`, `var(--text)`, `var(--muted)`, `var(--faint)`, `var(--field)` | `rgb(var(--same))` | 19 / 1 / 2 / 13 / 20 / 4 / 3 |
| `var(--line)` (a colour with alpha baked in) | `rgb(var(--line) / var(--pv-hairline-a))` | 23 |
| `var(--bg)` | `rgb(var(--ground))` | 4 |
| `var(--surface)` | `rgb(var(--card))` | 8 |
| `var(--surface-2)` | `rgb(var(--chip))` (as a fill) or `rgb(var(--raised))` (as a hover) | 19 |
| `var(--danger)` | `rgb(var(--warn-text))` (text) or `rgb(var(--warn))` (fill or border) | 12 |
| `var(--danger-soft)` | `rgb(var(--warn) / 0.1)` | 3 |
| `var(--accent-soft)` | `rgb(var(--accent) / 0.12)` | 5 |
| `var(--warn-soft)`, `var(--warn-line)` | `rgb(var(--flag))`, `rgb(var(--flag-line))` | 3 / 4 |
| `var(--shadow)` | `var(--pv-shadow-lit)` | 2 |
| `var(--font-ui)`, `var(--font-title)` | `var(--pv-font-ui)`, `var(--pv-font-display)` | 8 / 4 |
| `var(--radius)` | `16px` (Continuity's card radius) | 4 |
| `color-mix(...)` | a role fade, e.g. `rgb(var(--chip))` hover becomes `rgb(var(--raised))` | 4 |
| 8 literals (photo viewers, camera, `#fff` fallback) | `rgb(var(--pv-photo-scrim) / .92)` (a fixed `0 0 0` role) and roles | 8 |

After the sweep, the page should look as it does today (apart from the new fonts and the corrected palette). That's the
acceptance test: light and dark at 320, 390 and 1280 side by side with screenshots taken before.

**Step 2, rename the three collisions before copying Continuity's component layer (S20):**
- Provenance's `.field` (the label wrapper, 20 uses) becomes **`.form-row`**, so Continuity's `.field` (the input) can
  arrive in S21. Provenance's `.input` (22 uses) then becomes an alias: `.input { @apply field; }`, and is removed in S26.
- Scoped `.bar` in `IntakeGrid.vue` (the fixed save bar) becomes `.save-bar`, and in `UploadList.vue` becomes
  `.upload-bar`. Continuity's global `.bar` (the 8 px progress track) would otherwise be emitted, because "bar" appears
  in the templates, and would restyle both.
- Provenance's `.chip` (a 44 px bordered answer button, 3 uses) is replaced by `<Chip>` in S22. Until then it stays
  legacy, and Continuity's `.chip` (a small display tag) is **not** copied under that name.

**Step 3, global classes swap by name (S21).** Provenance's button classes already have Continuity's exact names (`btn`,
`btn-primary`, `btn-soft`, `btn-quiet`, `btn-danger`, `btn-sm`, `btn-block`). Deleting the legacy rules and pasting
Continuity's `@layer components` versions restyles all 68 buttons at once, with no template edits. Keep
`btn-danger-quiet` as a fifth look in the same layer. Likewise `.card` becomes `@apply lit rounded-card` until templates
switch to `<Card>`.

**Step 4, view by view (S25 and S26).** When a view is restyled, its scoped CSS moves into utilities in the template (as
Continuity writes them) and the `<style scoped>` block shrinks to what utilities can't say (keyframes, `:has()`,
container queries). Rules: no hex, no palette names, no `dark:`; read a component in `/kit` in both schemes before using
it; one view per commit.

**Step 5, cleanup (S26).** Delete what's left of the legacy section and the `--tap` alias, and turn on a check that
`style.css` has no legacy block.

### 4.6 The colour check, ported

`scripts/check_colors.mjs` from Continuity, run first in `npm run build`, with Provenance's changes:
- walk `frontend/src`, skipping `src/theme/`; fail on a hex, a literal `rgb()`/`hsl()` or a palette class. Redundant
  now that the palette is removed, but it guards `@apply` and scoped CSS;
- **also fail on `dark:`** in any `.vue` or `.js` file;
- read `schemes.css`: the light block and the dark block must set the same roles (21 shared + `flag`, `flag-line`,
  `mark-body`), and a forced-dark block, if added, must equal the media-query one;
- contrast of 4.5:1 or more in **both** schemes: text, muted, faint, accent, good and warn-text on ground, card, field and
  chip; on-accent on accent; on-warn on warn (the palette in 5.3 passes all of them).

---

## 5. Sister, not twin

### 5.1 Keep identical (the family)

- **Type:** Inter and Fraunces, the same scale (11 eyebrow / 13 / 14 / 15 / 16 / 20 / 34–38), weights, tracking and
  `tabular-nums` for counts.
- **Spacing and layout:** the 4 px scale, the page column (672 → 920/1040 px), card padding 12/16/20, row sides 14,
  the 640 and 1024 breakpoints, the fixed-chrome variables.
- **Shapes:** radii 6/12/14/16/28/full; button 46/44; chip 44/36/34; row 60/52; switch 52×30; sheet handle 40×5.
- **Surfaces:** the surface ramp (ground → side → card → field → chip → raised) and the `.lit` card in dark.
- **Components and interaction patterns:** Button looks and the busy state, Chip modes, Message tones with icons,
  Sheet behaviour (slide, swipe, trap, dialog at ≥1024), ConfirmSheet's stacked "yes, then safe Cancel", the ⋯ Menu,
  DetailRow that opens in place, Account as a Settings-style sheet behind an initial in a circle, skeletons, the large
  title that moves into the header.
- **Motion:** the exact durations and easings in 1.7, and the rule that everything stops under reduced motion.
- **Accessibility:** focus ring, 44 px targets, never colour alone, the 4.5:1 check.
- **Text roles:** `text`, `muted` and `faint` identical in dark; `warn` coral identical in dark.
- **Voice of the UI:** short plain-English labels and sentence case (Continuity "Add to lore", Provenance "Add from photos").

### 5.2 Make different (the identity)

| Aspect | Continuity | Provenance (proposed) |
|---|---|---|
| Accent | Lantern amber `#F0B13F` (lamplight) | **Ledger green**: `#2F6B57` light, `#7CC4A4` dark. It keeps Provenance's current green, so the change is evolution, not a rebrand |
| Status "good" | mint `#7AD6AE` | **blue** (`#2D5BA6` light, `#A8C6FF` dark), so "saved" or "matched" never looks like the accent (the Seafoam rule) |
| Ink tint | neutral blue-black ramp (`#0B0C10` …) | a faintly green-grey ramp (`#0B0D0C` …), so the dark scheme reads as a cousin, not a copy |
| Schemes | dark only, six themes | **light (paper) and dark (ledger)**, following the system |
| Wordmark mark | a lamp (`accent` glass, `accent-deep` metal, `lamp-body`) | **the bell jar with a gem** (`accent` knob and lit inside, `raised` glass, `accent-deep` base), on the same 64 grid at the same 19/21 px sizes (VISUAL_DIRECTION §3; built in T1 as `components/ui/BellJar.vue`) |
| Imagery | 2:3 posters, title fallback on tints | **square or 4:3 photo thumbnails**, same 6 px radius, ring and tint fallback, with the initial or name in Fraunces |
| Mascot | Lantern | none for now (open question) |
| Unique state | "changed by a follow-up" (accent underline) | **"AI isn't sure"** (`flag` amber, dashed): kept and tokenised |
| Signature metaphor | reading room, nights, tickets | archive, tags, ledger: eyebrow labels can read like catalogue fields ("FORMAT", "ACQUIRED") |

### 5.3 The proposed Provenance palette, "Ledger"

All pairs below were checked with the WCAG formula, using the pairs Continuity's colour check uses (text, muted, faint,
accent, good and warn-text on ground, card, field and chip; on-accent on accent; on-warn on warn). Every one passes
4.5:1. Lowest (before the faint change of 2026-12-03): dark faint on chip 4.55; light faint on chip 4.79. After it, faint on `raised`, the tightest pair, is 4.57 (light) and 4.60 (dark), and the colour check holds it with no exemption.

| Role | Light ("paper") | Dark ("ledger") | Notes |
|---|---|---|---|
| `accent` | `#2F6B57` | `#7CC4A4` | light unchanged from today; dark nudged slightly brighter |
| `accent-hi` | `#275A49` | `#9BD4BA` | in light the hover goes darker |
| `accent-deep` | `#1F4A3B` | `#3E8F6E` | the bell jar's base |
| `accent-dim` | `#557F70` | `#5F9A83` | quiet icons |
| `on-accent` | `#FFFFFF` | `#06201A` | 6.25 / 8.37 |
| `accent-glint` | `#D9ECE3` | `#E6F7EE` | primary button top edge (dark only; see 6.2) |
| `good` | `#2D5BA6` | `#A8C6FF` | blue, never green |
| `warn` | `#B5432B` | `#FF8A6B` | dark identical to Continuity |
| `warn-text` | `#A33A24` | `#FF9D82` | dark identical to Continuity |
| `on-warn` | `#FFFFFF` | `#2A0F07` | 5.52 / 7.78 |
| `flag` (new) | `#FBF1DC` | `#2C2516` | today's `--warn-soft` (the AI-unsure fill) |
| `flag-line` (new) | `#C9A55A` | `#8A6E2E` | today's `--warn-line`, firmed up so the dashed border shows |
| `ground` | `#F5F3EE` | `#0B0D0C` | |
| `side` | `#EEEBE4` | `#0F1210` | rail, when it exists |
| `card` | `#FFFDF9` | `#161A17` | |
| `field` | `#FFFFFF` | `#1C211D` | |
| `chip` | `#ECE9E2` | `#222823` | |
| `raised` | `#E3DFD6` | `#29302A` | |
| `mark-body` (Continuity: `lamp-body`) | `#E3DFD6` | `#2A322C` | not used by the bell jar yet; kept as Continuity's lamp-body role |
| `text` | `#1D211F` | `#EEEAE2` | dark identical to Continuity |
| `muted` | `#545B56` | `#A5A3AE` | dark identical to Continuity |
| `faint` | `#5E645C` | `#9795A1` | **fixes today's failing faint**; **changed 2026-12-03:** light a touch darker (was `#61675F`), dark a touch lighter (was `#8E8C98`), so it passes 4.5:1 on `raised` too (4.57 and 4.60) |
| `line` | `29 33 31` (ink) | `255 255 255` | hairline alpha: .12 light, .09 dark |

---

## 6. Token file drafts (for Tailwind)

The preset and config are in 4.3, and the non-colour variables in 4.4. This section has the colour file Tailwind reads
its roles from, the `index.html` changes, and the wordmark draft.

### 6.1 `frontend/src/theme/schemes.css` (draft)

```css
/* Provenance's colour roles: the sister of Continuity's src/theme/themes.css. The same role names, the same R G B format
   (Tailwind reads them as rgb(var(--role) / <alpha-value>), so bg-accent/15 works), and the same rule: components name
   a role, never a colour. scripts/check_colors.mjs checks both schemes set every role and every text pair reaches 4.5:1.
   Light ("paper") is the default; dark ("ledger") follows the system, unless data-scheme on <html> says otherwise. */

/* ---------- Light ---------- */
:root,
:root[data-scheme='light'] {
  --accent:       47 107 87;    /* #2F6B57 ledger green */
  --accent-hi:    39 90 73;     /* #275A49 */
  --accent-deep:  31 74 59;     /* #1F4A3B */
  --accent-dim:   85 127 112;   /* #557F70 */
  --on-accent:    255 255 255;
  --accent-glint: 217 236 227;  /* #D9ECE3 */
  --good:         45 91 166;    /* #2D5BA6 blue: never the accent's green */
  --warn:         181 67 43;    /* #B5432B */
  --warn-text:    163 58 36;    /* #A33A24 */
  --on-warn:      255 255 255;
  --flag:         251 241 220;  /* #FBF1DC the AI isn't sure (fill) */
  --flag-line:    201 165 90;   /* #C9A55A the AI isn't sure (dashed edge) */
  --ground:       245 243 238;  /* #F5F3EE paper */
  --side:         238 235 228;  /* #EEEBE4 */
  --card:         255 253 249;  /* #FFFDF9 */
  --field:        255 255 255;
  --chip:         236 233 226;  /* #ECE9E2 */
  --raised:       227 223 214;  /* #E3DFD6 */
  --mark-body:    227 223 214;
  --text:         29 33 31;     /* #1D211F */
  --muted:        84 91 86;     /* #545B56 */
  --faint:        94 100 92;    /* #5E645C, changed 2026-12-03 */
  --line:         29 33 31;     /* ink, always used at a fade */
  --pv-hairline-a: 0.12;
  --pv-photo-scrim: 0 0 0;      /* the full-screen photo viewer and camera: black in both schemes */

  /* Elevation on paper: a light top edge doesn't show, so a hairline ring and a soft shadow. */
  --pv-shadow-lit:   0 0 0 1px rgb(var(--line) / 0.08), 0 1px 2px rgb(var(--line) / 0.06);
  --pv-shadow-lift:  0 0 0 1px rgb(var(--line) / 0.12), 0 8px 24px rgb(var(--line) / 0.10);
  --pv-shadow-pop:   0 0 0 1px rgb(var(--line) / 0.08), 0 18px 40px rgb(var(--line) / 0.16);
  --pv-shadow-thumb: 0 4px 12px rgb(var(--line) / 0.14);
  --pv-btn-glint:    0 0 #0000;
  --pv-scrim:        rgb(var(--text) / 0.35);
  color-scheme: light;
}

/* ---------- Dark: the system setting, unless the page forces light ---------- */
@media (prefers-color-scheme: dark) {
  :root:not([data-scheme='light']) {
    --accent:       124 196 164;  /* #7CC4A4 */
    --accent-hi:    155 212 186;  /* #9BD4BA */
    --accent-deep:  62 143 110;   /* #3E8F6E */
    --accent-dim:   95 154 131;   /* #5F9A83 */
    --on-accent:    6 32 26;      /* #06201A */
    --accent-glint: 230 247 238;  /* #E6F7EE */
    --good:         168 198 255;  /* #A8C6FF, Continuity's Seafoam good */
    --warn:         255 138 107;  /* #FF8A6B, as Continuity */
    --warn-text:    255 157 130;  /* #FF9D82, as Continuity */
    --on-warn:      42 15 7;
    --flag:         44 37 22;     /* #2C2516 */
    --flag-line:    138 110 46;   /* #8A6E2E */
    --ground:       11 13 12;     /* #0B0D0C */
    --side:         15 18 16;     /* #0F1210 */
    --card:         22 26 23;     /* #161A17 */
    --field:        28 33 29;     /* #1C211D */
    --chip:         34 40 35;     /* #222823 */
    --raised:       41 48 42;     /* #29302A */
    --mark-body:    42 50 44;     /* #2A322C */
    --text:         238 234 226;  /* #EEEAE2, as Continuity */
    --muted:        165 163 174;  /* #A5A3AE, as Continuity */
    --faint:        151 149 161;  /* #9795A1, changed 2026-12-03 */
    --line:         255 255 255;
    --pv-hairline-a: 0.09;

    /* Continuity's recipes, unchanged. */
    --pv-shadow-lit:   inset 0 1px 0 rgb(var(--line) / 0.06), 0 0 0 1px rgb(var(--line) / 0.05);
    --pv-shadow-lift:  inset 0 1px 0 rgb(var(--line) / 0.08), 0 0 0 1px rgb(var(--line) / 0.12), 0 10px 30px rgb(var(--ground) / 0.7);
    --pv-shadow-pop:   inset 0 1px 0 rgb(var(--line) / 0.08), 0 18px 40px rgb(var(--ground) / 0.75);
    --pv-shadow-thumb: 0 8px 20px rgb(var(--ground) / 0.7);
    --pv-btn-glint:    inset 0 1px 0 rgb(var(--accent-glint) / 0.4);
    --pv-scrim:        rgb(var(--ground) / 0.7);
    color-scheme: dark;
  }
}
/* A forced dark scheme (only if a Light / Dark / System setting is added): the same block under :root[data-scheme='dark'].
   The colour check compares the two dark blocks so they can't drift. */
```

The `@layer components` block copied from Continuity's `style.css` then uses these variables wherever Continuity
hard-codes the dark recipe:

```css
@layer components {
  .btn { @apply inline-flex min-h-[46px] select-none items-center justify-center gap-2 rounded-xl px-[18px] font-ui text-[15px] font-semibold
    transition-[background-color,color,opacity,transform] duration-100 active:scale-[0.97] disabled:pointer-events-none disabled:opacity-40; }
  .btn-sm { @apply min-h-11 px-4 text-sm; }
  .btn-block { @apply w-full; }
  .btn-primary { @apply bg-accent text-on-accent hover:bg-accent-hi; box-shadow: var(--pv-btn-glint); }
  .btn-soft { @apply bg-chip text-text hover:bg-raised; }
  .btn-quiet { @apply bg-transparent text-muted hover:bg-line/5 hover:text-text; }
  .btn-danger { @apply bg-warn text-on-warn hover:brightness-110; }
  .btn-danger-quiet { @apply bg-transparent text-warn-text hover:bg-warn/10; }   /* Provenance's fifth look */
  .lit { @apply bg-card; box-shadow: var(--pv-shadow-lit); }
  .lit-accent { box-shadow: var(--pv-shadow-lit), 0 0 0 1px rgb(var(--accent) / 0.35); }
  .lit-warn { box-shadow: var(--pv-shadow-lit), 0 0 0 1px rgb(var(--warn) / 0.45); }
  .lift { transition: transform 0.15s ease-out, box-shadow 0.15s ease-out; }
  @media (hover: hover) and (pointer: fine) { .lift:hover { transform: translateY(-2px); box-shadow: var(--pv-shadow-lift); } }
  .field { @apply w-full min-w-0 rounded-xl bg-field px-4 py-3 text-base text-text ring-1 ring-inset ring-line/10 placeholder:text-faint
    focus:outline-none focus:ring-2 focus:ring-accent; }
  .eyebrow { @apply text-[11px] font-semibold uppercase tracking-[0.09em] text-faint; }
  .page-col { @apply mx-auto w-full min-w-0 max-w-2xl px-4 pb-6 pt-4 sm:px-6 lg:max-w-[920px] lg:px-9 lg:pb-12 lg:pt-8; }
  .page-col-wide { @apply page-col lg:max-w-[1040px]; }
  .page-title { @apply m-0 break-words font-display text-[34px] font-semibold leading-[1.05] lg:text-[38px]; letter-spacing: -0.01em; }
  .page-lede { @apply mt-1.5 text-[15px] text-muted; }
}
```

### 6.2 What changes in `index.html`

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400..700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<meta name="theme-color" content="#F5F3EE" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0B0D0C" media="(prefers-color-scheme: dark)">
```

### 6.3 Copying a Continuity component into Provenance

1. Copy the `.vue` file into `frontend/src/components/ui/`.
2. Change `<script setup lang="ts">` to `<script setup>`. Turn `defineProps<{...}>()` with `withDefaults` into
   `defineProps({ variant: { type: String, default: 'primary' }, ... })`, and drop `type` imports and `as` casts.
3. Leave the template's utility classes exactly as they are; the preset has every role they name. Swap `lamp-body` for
   `mark-body` and any Lorekeeper references for Provenance's mark.
4. Check it in `/kit` in light and dark. The places that need a look are anything with an `inset 0 1px 0 rgb(var(--line)…)`
   shadow written inline (move it to a `--pv-shadow-*` variable) and anything assuming a dark background (poster tints,
   scrims).

### 6.4 Wordmark mark draft (superseded: the logo is the bell jar, VISUAL_DIRECTION §3; kept as history)

The same 64 grid and roles as Lantern's lamp in Continuity's `Wordmark.vue`, so it follows the scheme:

```html
<svg viewBox="0 0 64 64" aria-hidden="true">
  <path d="M32 18 C 32 9, 41 5, 49 4" fill="none" class="stroke-accent" stroke-width="3" stroke-linecap="round"/>
  <path d="M20 22 L32 11 L44 22 V53 a5 5 0 0 1 -5 5 H25 a5 5 0 0 1 -5 -5 Z" class="fill-accent-deep"/>
  <rect x="24" y="30" width="16" height="22" rx="3" class="fill-accent"/>
  <circle cx="32" cy="21" r="3.5" class="fill-ground"/>
</svg>
```

---

## 7. Proposed implementation sessions

Numbered after S19 (the current plan ends with S19 on Dec 10). The order is setup and tokens, then primitives, then the
shell, then each view. Every session leaves the app shippable: legacy rules keep working until the session that
replaces them. **If Ethan wants the family look in the Dec 8 demo,** S20 plus S21's first three steps (about 3 h) is the
first-impression slice: it restyles every button, card and field without touching the views. It could slot in before
S16's deploy. Hours follow Provenance's usual sessions (1.5 to 2.5 h); Continuity's matching phases took 1.5 (roles and
themes) and 3 (foundations).

### S20: Tailwind setup, schemes and the variable sweep (2 h)

- **Scope:** Tailwind 3.4 in, the colours as roles, no visible change except the fonts and the corrected palette.
- **Steps:**
  1. Install `tailwindcss@^3.4.19 postcss@^8.5.6 autoprefixer@^10.4.23`; add `postcss.config.js`,
     `tailwind.sister.js` and `tailwind.config.js` (4.3).
  2. Add `src/theme/schemes.css` (6.1) and restructure `style.css` into the entry in 4.4, with the legacy rules between
     `@tailwind components` and `@tailwind utilities`, and a `::placeholder` rule in the base layer.
  3. Take screenshots first: every view in light and dark at 390 px.
  4. Do the variable sweep (4.5 step 1), about 170 uses, and replace the 8 literals.
  5. Rename the collisions (4.5 step 2): `.field` → `.form-row`; scoped `.bar` → `.save-bar` and `.upload-bar`.
  6. Add the fonts and `theme-color` values (6.2).
  7. Port `scripts/check_colors.mjs` (4.6) and run it first in `npm run build`.
- **Acceptance:** `npm run build` passes, including the check; the check fails when fed a hex, a `text-red-500`, a
  `dark:` class, a missing role or a dimmed `faint`; screenshots match the before set except for the fonts and colours, in
  both schemes, at 320, 390 and 1280; a utility class (e.g. `bg-accent/15`) renders correctly in both schemes on a test
  element; `node --test` still passes.

### S21: Continuity's component layer, Icon, Button and Card (2 h)

- **Scope:** the global look switches to Continuity's, and the first components arrive.
- **Steps:**
  1. Replace the legacy `.btn*` rules with Continuity's `@layer components` versions (6.1) plus `btn-danger-quiet`. All
     68 buttons restyle with no template edits.
  2. Add `.lit`, `.lit-accent`, `.lit-warn` and `.lift`; make the legacy `.card` `@apply lit rounded-card` (the border
     goes); turn `.intake.pending` into `.lit-accent`.
  3. Add Continuity's `.field` and alias the legacy `.input` to it; restyle labels (`.form-row > span`) to
     `text-sm font-semibold text-text/85`, 8 px gap.
  4. Add `.eyebrow`, `.page-col`, `.page-title` and `.page-lede`; `App.vue`'s `<main class="page">` becomes `page-col`
     (wide routes `page-col-wide`).
  5. Copy `Icon.vue` and `icons.ts` (as `icons.js`; default stroke 1.8, [VISUAL_DIRECTION §4](../VISUAL_DIRECTION.md#4-icons)),
     and add Provenance glyphs (camera, barcode, box, photos, plus; tag and gift are not drawn in the spec yet, so they are
     placeholders). Add `TabIcon.vue` with the three tab icons of that section (curio cabinet, keepsake box, checklist, and the
     badged box and cabinet), not Continuity's four. Replace the inline SVGs and the four `›` chevrons.
  6. Copy `Button.vue` and `Card.vue` (6.3); use them in new code.
  7. Add the `/kit` dev route (only under `npm run dev`, like Continuity's `router/index.ts`).
- **Acceptance:** every button at least 44 px (checked in the browser); no text chevrons left; `/kit` shows the four
  button looks plus danger-quiet, cards, fields and icons in light and dark; ItemsView, ItemDetail and SignIn have
  Continuity's shapes; the colour check passes.

### S22: Feedback primitives (2 h)

- **Scope:** Message, StatusChip, Chip, Skeleton, ProgressBar, Segmented and Switch, copied from Continuity.
- **Steps:** copy each (6.3). Replace all 37 `.notice` uses with `<Message>` (error → `stop`, warn → `warn`, info → `info`)
  and the `.tag` pills with `<StatusChip>`. Replace the "Loading…" text with `<Skeleton>`, adding a `thumb-row` variant.
  Move the upload bar to `<ProgressBar>`. Change the sign-in tabs and `.seg` to `<Segmented>`, or keep native radios
  styled with utilities where a form needs them. Replace legacy `.chip` with `<Chip mode="single">` in a `radiogroup`,
  then delete the legacy `.notice*`, `.chip*` and `.seg*` rules.
  *As built (T3):* the info Message's icon is `info`; Segmented's track is `field` (it sits on cards) with `flagged`, `disabled` and
  `labelledby`; the photo overlay tags stay photo tags (VISUAL_DIRECTION §2); the tickable films and candidate choices stay native;
  Switch is in `/kit` only.
- **Acceptance:** no `.notice` or "Loading…" text left; every Message has an icon; stop messages are alerts; chips
  report checked state; all in `/kit` in both schemes; reduced motion stops the shimmer and the bar fill.

### S23: Sheet, ConfirmSheet, Menu, rows and thumbnails (2.5 h)

- **Scope:** the overlay and list primitives.
- **Steps:** copy `Sheet.vue` and `lib/sheet.ts` (as `.js`, with its tests moved to `node --test`), and `ConfirmSheet.vue`
  (it replaces Provenance's; keep the `error` prop as a `<Message tone="stop">` in the body). Copy `Menu.vue` (item
  detail: edit, delete), `ListRow.vue` (add a `leading` thumbnail slot), and `DetailList.vue` / `DetailRow.vue`. Add
  `Thumb.vue`, adapted from `Poster.vue`: square or 4:3, `rounded-thumb`, the ring, `var(--pv-shadow-thumb)`, and a
  tinted fallback with the name in Fraunces. Check the poster tints in light mode.
  *As built (T4):* Thumb's radius is **10** (VISUAL_DIRECTION §2.3; the preset's `rounded-thumb` was 6, Continuity's posters, and is
  overridden in `tailwind.config.js`) and its size is 58; Sheet's header is Continuity's, as copied (the title at the left and a round
  44 px close button; T5, 2026-12-03 — T4 first built the spec's old "Cancel at the left, the title centred" and kept this as `header="plain"`); Sheet has a
  `variant="panel"` for U3's Edit (a panel at the right edge from 1024 px, §5.2); ConfirmSheet takes `v-model`, a `message` line and
  an `error` shown as a stop Message in the body, and its Cancel and Delete are stacked (the yes first, as Continuity's);
  ListRow already had the `leading` slot and also takes a `to`; the sheet's tests are `lib/sheet.test.js` and `lib/sheets.test.js`
  under `node --test`.
- **Acceptance:** Tab stays inside a sheet; Escape closes only the top sheet; focus returns to the opener; a swipe
  closes at 110 px or a quick flick and springs back otherwise; at 1024 and up it's a 560 px centred dialog; a delete
  confirm starts on Cancel; the sheet tests pass.

### S24: The shell (2.5 h, after the navigation decision)

- **Scope:** AppHeader with the Wordmark (the bell jar) and the Account button; the Account sheet (About and Sign out move
  into it); the big title moving into the header on scroll; the page cross-fade; list enter and leave motion; the manifest
  and icons. Bottom tabs and the side rail **only if** the navigation analysis settles 3–4 destinations; otherwise the
  FAB stays.
- **Acceptance:** browser tabs read "Page · Provenance"; the header title appears once the big title is under the bar;
  Account works on phone and laptop; Add to Home Screen opens full screen with the right icon; safe areas are correct on
  an iPhone; no sideways scroll at 320.

### S25: Restyle the browse screens in utilities (2 h)

- **Scope:** `ItemsView` (category groups as lit cards of ListRows with Thumbs, eyebrow group labels, an empty state with
  the bell jar, skeleton rows), `ItemDetailView` (title block, DetailList for fields, the photo grid with the thumbnail
  ring, the ⋯ menu, a sticky action bar on `ground`), `SignInView` (wordmark, 52 px fields, Segmented). Move each view's
  scoped CSS into template utilities (4.5 step 4).
- **Acceptance:** each screen in light and dark at 320, 390 and 1280, side by side with Continuity's matching screen
  (list, entry page, login); the `<style scoped>` blocks shrink to what utilities can't say; the colour check passes.

### S26: Restyle the add, intake and review screens, remove the legacy CSS, check pass (2.5 h)

- **Scope:** `AddItemView`, `ItemForm`, `CategoryFields`, `CategoryPicker`, `OccasionPicker`, `CatalogMatch`,
  `DuplicatePrompt`, `ConflictPanel`, `FollowUps`, `IntakeView`, `IntakeCard`, `IntakeGrid`, `UploadList`, `ScanView`,
  `BarcodeScanner`, `PhotoPicker`, `IntakePhoto`. Keep the `flag` / `flag-line` "AI isn't sure" state as Provenance's own,
  as utilities (`border-dashed border-flag-line bg-flag`). Delete the rest of the legacy block, the `.input` alias and
  `--tap`. Then a check pass: every screen in both schemes, reduced motion, keyboard on the main flows, VoiceOver on add
  and review, iPhone Safari, laptop Chrome and Safari.
- **Acceptance:** `style.css` holds only tokens, `@tailwind` lines, the component layer and the motion rules; the colour
  check passes; every flow (add by hand, photo intake, group grid, barcode scan, delete) works by keyboard; nothing under
  44 px; a written list of anything left for later.

**Total:** about 15.5 h (S20 2, S21 2, S22 2, S23 2.5, S24 2.5, S25 2, S26 2.5).

---

## 8. Open questions for Ethan

1. **Tailwind (decided):** OK to replace Tailwind's palette outright in Provenance (so `text-red-500` can't exist), where
   Continuity extends it and relies on the lint? And should Continuity later import the same `tailwind.sister.js`, which
   would need its `line` function changed to read `--ct-hairline-a`? Its look wouldn't change.
2. **Light mode:** keep Provenance light-and-dark (recommended, an identity difference), or go dark-only like Continuity?
   If both stay, should there be a Light / Dark / System setting (the `data-scheme` hook is in the draft), or system only?
3. **Accent:** keep the ledger green (the proposal, evolved from today's), or pick another hue? Whatever it is must
   differ from all six Continuity accents and from Provenance's own "good".
4. **"Good" in blue:** fine for "matched" and "saved" states? (It follows Continuity's Seafoam rule.)
5. **Wordmark mark:** answered: the bell jar with a gem (VISUAL_DIRECTION §3); the favicon is its small version, built in T1. (Was: an archive tag, a ledger, a seal, a box? Should the favicon
   change from the "P" tile to the mark?)
6. **Mascot:** should Provenance ever get a character? Continuity's plan already sketched an "Archivist"
   (REDESIGN_PLAN.md section 3, board 21–22), which would make the sibling link explicit. Out of scope for now.
7. **Themes:** should Provenance offer several palettes like Continuity's six, or one palette in two schemes?
8. **Timing:** squeeze the 3 h first-impression slice (S20 plus S21's first three steps) in before the Dec 8 demo, or do
   it all after Dec 10?
9. **Navigation:** tabs plus rail (Continuity's frame) once Provenance has Collections and Occasions (S14), or keep the
   header and FAB? This depends on the IA findings.
10. **Thumbnails:** square (today) or 4:3 for item photos? Posters for films and books from TMDB and Open Library could
    use Continuity's 2:3 Poster as is.
11. **Keep the two in step:** a short "sister rules" note in both repos (this section 5.1), and a script that compares
    role names and the non-colour scale between them? It's cheap and catches drift.
