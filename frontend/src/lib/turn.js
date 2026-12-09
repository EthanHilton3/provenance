// A photo's turn (U3; VISUAL_DIRECTION section 7, the item page, parts 1, 3 and 4): how far it is turned clockwise for
// showing, 0, 90, 180 or 270. The stored turn (photos.turn) is kept for every tile, thumbnail and view, and for the AI;
// the file is never rewritten. The item page and full screen also have a Turn of their own that lasts only while you
// look (a quarter per tap, forgotten on leaving the page), which counts on past 360 so each tap animates clockwise.
//
// Drawing a turned photo in a box: a quarter turn swaps the photo's width and height, so the image is laid out in a box
// the other way round (as tall as its frame is wide, as wide as it is tall) and turned about its centre, and then fills
// (object-fit: cover) or fits (contain) the frame exactly as an unturned one would. The other-way-round box is made from
// the frame's own size with container units (cqw, cqh), so the frame must be a size container (`container-type: size`,
// the `turn-box` class in style.css) and the image absolutely placed inside it.

export const TURNS = [0, 90, 180, 270]

/** Any angle in degrees as one of the four stored turns: 450 is 90, -90 is 270, nonsense is 0. */
export function normTurn(deg) {
  const n = Math.round(Number(deg) / 90)
  if (!Number.isFinite(n)) return 0
  return (((n % 4) + 4) % 4) * 90
}

/** A quarter turn clockwise from a stored turn: 0, 90, 180, 270, then 0 again. */
export function nextTurn(turn) {
  return normTurn(normTurn(turn) + 90)
}

/** Whether an angle lies the photo on its side (90, 270, 450...), so its width and height trade places. */
export function sideways(deg) {
  return normTurn(deg) % 180 === 90
}

/** A photo's width and height as it shows once turned. */
export function turnedSize(width, height, deg) {
  return sideways(deg) ? { width: height, height: width } : { width, height }
}

/**
 * The style for an image drawn turned by `deg` (any multiple of 90; a running count animates clockwise) inside a size
 * container: always the same properties, so a change from one turn to the next can be animated. Use it with
 * position: absolute and the object-fit you want.
 */
export function turnStyle(deg = 0) {
  const d = Math.round(Number(deg) / 90) * 90 || 0
  const side = sideways(d)
  return {
    left: '50%',
    top: '50%',
    width: side ? '100cqh' : '100cqw',
    height: side ? '100cqw' : '100cqh',
    // The base styles cap an img at max-width 100%: a sideways one is as wide as the box is high, so the cap would squash
    // it in any box that isn't square (a 4:5 tile, the frame) and leave bands.
    maxWidth: 'none',
    maxHeight: 'none',
    transform: `translate(-50%, -50%) rotate(${d}deg)`,
  }
}

/** The style for a tile's or a thumbnail's photo with its stored turn; null when it isn't turned (drawn as before). */
export function coverTurnStyle(turn) {
  return normTurn(turn) ? turnStyle(normTurn(turn)) : null
}
