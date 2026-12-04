/**
 * The words and the made-up examples on the front page (/welcome). Fixed: the page calls no server, so nothing here comes
 * from anyone's account. The titles are well-known films and games, and the numbers are invented; there are no real
 * people, prices or places (the repo is public). The words are the board "Q6, take 3" first drafts (the canvas), for
 * Ethan to change.
 */
export const HERO = {
  eyebrow: 'A record of everything you own',
  headline: 'Know exactly what you have.',
  line: 'Photograph it or scan the barcode. Provenance finds the exact edition and keeps where it came from.',
}

export const HOW = { eyebrow: 'How it works', headline: 'Snap it once. It remembers.' }

export const STEPS = [
  { n: 1, title: 'Snap it or scan it', text: 'Front and back is enough. A barcode is the most exact.' },
  { n: 2, title: 'Check the card', text: "It finds the exact edition, and asks when it isn't sure. Nothing is saved until you say yes." },
  { n: 3, title: 'Watch it add up', text: "Sets show what's missing. Collections fill in. Gifts remember who gave them." },
]

/** Step 1's picture: the two photos of a box and what the barcode gave. */
export const SCAN = { front: 'Front', back: 'Back', more: 'More later', chip: 'Barcode read from the back' }

/** Step 2's picture: the review card of a box set, its films ticked. */
export const CARD = {
  title: 'The Lord of the Rings: Extended Edition',
  meta: 'Movies › Box set · DVD · 3 films',
  films: ['The Fellowship of the Ring', 'The Two Towers', 'The Return of the King'],
  edit: 'Edit',
  save: 'Save',
}

/** Step 3's picture: two sets' progress and an occasion's thank-yous. */
export const ADDS_UP = {
  sets: [{ name: 'Pokémon movies', have: 4, of: 23 }, { name: 'Zelda on Switch', have: 5, of: 6 }],
  occasion: { name: 'Wedding gifts', line: '38 gifts from 24 people', chip: '3 thank-yous left' },
}

/** The three tabs, in order, each named by its icon (components/ui/TabIcon.vue). */
export const TABS = [
  { icon: 'collections', name: 'Collections', text: 'Group things your way: a shelf, a console, a birthday.' },
  { icon: 'items', name: 'Items', text: 'Everything you own: the photo, the edition, and where it came from.' },
  { icon: 'sets', name: 'Sets', text: "Series and box sets: what you have, and what's missing." },
]

export const PRIVATE = {
  lead: 'Private by default.',
  text: "Your items, photos, prices and who gave what are yours alone. Only catalog facts, like a box set's films, are shared.",
}

export const CLOSING = 'Ready when you are.'

/**
 * Credits under the closing line. TMDB's notice and logo are the TmdbCredit component (its terms ask for both). No IGDB
 * line until video games have a catalog (Ethan, 2026-12-04): a credit names only a source the app uses.
 */
export const CREDITS = [
  { name: 'Open Library', href: 'https://openlibrary.org', lead: 'Book details come from' },
]

export const LOG_IN = { headline: 'Welcome back', line: 'Log in to see your collection.' }
