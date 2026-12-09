// The icons the shared components draw: 24 by 24 grid, drawn with a stroke in the current text colour (so they follow the
// scheme), at 1.8 (docs/VISUAL_DIRECTION.md section 4). A name is a key here; Icon.vue draws it. Add one line to add an icon.
// The three tab icons (and their badged forms) have several shapes each, so they live in TabIcon.vue instead.

export const ICONS = {
  // marks and status
  check: 'M5 12l5 5L20 7',
  alert: 'M12 4l9 16H3zM12 10v4M12 17.5v.01',
  stop: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM8 8l8 8',
  clock: 'M12 6v6l4 2M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z',
  refresh: 'M21 12a9 9 0 1 1-3-6.7M21 4v4h-4',
  copy: 'M10 8h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-8a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2zM4 16V6a2 2 0 0 1 2-2h10',
  'wifi-off': 'M2 8.5a15 15 0 0 1 20 0M5.5 12a10 10 0 0 1 13 0M9 15.5a5 5 0 0 1 6 0M12 19h.01M3 3l18 18',
  spinner: 'M21 12a9 9 0 1 1-9-9',
  info: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v5M12 8h.01',
  lock: 'M7.5 11h9a2.5 2.5 0 0 1 2.5 2.5v5a2.5 2.5 0 0 1-2.5 2.5h-9A2.5 2.5 0 0 1 5 18.5v-5A2.5 2.5 0 0 1 7.5 11zM8 11V8a4 4 0 0 1 8 0v3',
  help: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6M12 17v.01',
  // controls
  close: 'M6 6l12 12M18 6L6 18',
  plus: 'M12 6v12M6 12h12',
  minus: 'M6 12h12',
  'chevron-right': 'M9 6l6 6-6 6',
  'chevron-left': 'M15 6l-6 6 6 6',
  'chevron-up': 'M6 15l6-6 6 6',
  'chevron-down': 'M6 9l6 6 6-6',
  search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-3.5-3.5',
  filter: 'M4 6h16M7 12h10M10 18h4',
  share: 'M12 3v12M8 7l4-4 4 4M6 11H5a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-1',
  swap: 'M7 4L3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7',
  pencil: 'M4 20h4L19 9l-4-4L4 16z',
  trash: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6',
  list: 'M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01',
  pin: 'M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12zM12 6.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z',
  // Provenance's own: taking and reading photos and barcodes, and what an item is
  camera: 'M4 8h3l2-3h6l2 3h3v11H4zM12 9.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z',
  photos: 'M6 5h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2zM4 16l5-5 4 4 3-3 4 4',
  barcode: 'M4 8V5h3M17 5h3v3M20 16v3h-3M7 19H4v-3M7 9v6M10 9v6M13 9v6M16 9v6',
  // U3: turn a photo a quarter clockwise (an arrow over a photo's frame), and full screen (four corners)
  turn: 'M5 10.5a7 7 0 0 1 12.6-4.2M18.5 2.8v4h-4M6.5 13.5h11a1 1 0 0 1 1 1v5a1 1 0 0 1-1 1h-11a1 1 0 0 1-1-1v-5a1 1 0 0 1 1-1z',
  expand: 'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5',
  // the keepsake box (the Items tab's object, as plain lines)
  box: 'M4.2 5h15.6A1.2 1.2 0 0 1 21 6.2v2.1a1.2 1.2 0 0 1-1.2 1.2H4.2A1.2 1.2 0 0 1 3 8.3V6.2A1.2 1.2 0 0 1 4.2 5zM4.5 9.5V19A1.5 1.5 0 0 0 6 20.5h12a1.5 1.5 0 0 0 1.5-1.5V9.5M9.8 12.5h4.4a.8.8 0 0 1 .8.8v1.9a.8.8 0 0 1-.8.8H9.8a.8.8 0 0 1-.8-.8v-1.9a.8.8 0 0 1 .8-.8z',
  // Not drawn in the spec (VISUAL_DIRECTION section 4); simple placeholders until Ethan says how they should look.
  tag: 'M4 5a1 1 0 0 1 1-1h6.2a2 2 0 0 1 1.4.6l7.4 7.4a2 2 0 0 1 0 2.8l-5.2 5.2a2 2 0 0 1-2.8 0L4.6 12.6A2 2 0 0 1 4 11.2zM8.5 8.5h.01',
  gift: 'M5 11h14v9a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1zM3 7h18v4H3zM12 7v14M12 7c-1-3-5-4-5-1.5C7 7.5 9 7 12 7zM12 7c1-3 5-4 5-1.5 0 1.5-2 1.5-5 1.5z',
  // G1 (VISUAL_DIRECTION section 4): a group of people, two figures.
  group: 'M9 5a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM16.5 6.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM3.5 19c.5-3.5 2.8-5 5.5-5s5 1.5 5.5 5M14.5 14.2c2.8-.6 5.4.8 6 4.8',
}

/** The ⋯ menu button's three dots are filled, not stroked, so they are drawn on their own. */
export const MORE_DOTS = 'M5 10.2a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6zM12 10.2a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6zM19 10.2a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6z'
