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
