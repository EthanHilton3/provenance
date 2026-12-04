import sister from './tailwind.sister.js'

const role = (name) => `rgb(var(--${name}) / <alpha-value>)`

export default {
  presets: [sister],
  darkMode: 'media', // components never use dark:, the roles switch (src/theme/schemes.css)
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
      // Thumbnails are radius 10 (VISUAL_DIRECTION 2.3), not the 6 the shared preset took from Continuity's posters.
      borderRadius: { thumb: '10px' },
    },
  },
  plugins: [],
}
