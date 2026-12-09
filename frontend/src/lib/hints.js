/**
 * The short hints around adding photos and barcodes (VISUAL_DIRECTION section 7, Items; added 2026-12-03). One place, so the
 * screens that show them and the test that holds them to the spec say the same words.
 */
import { MAX_ADDED, MAX_STACK } from './stacks.js'

/** The Add items sheet, under Take a photo (and the stacking explainer on its photo step): what is enough, and where the rest goes. */
export const ENOUGH_HINT = 'Front and back is enough to identify it. Add detail photos later, on the card.'

/** The review card's Add photo slot: those photos are the owner's, never read by the AI (up to MAX_ADDED, Ethan 2026-12-04). */
export const ADDED_PHOTO_HINT = `Add up to ${MAX_ADDED}. These are for you; they aren't sent to the AI.`

/** Wherever a barcode scan is offered: the most exact way in. */
export const BARCODE_HINT = 'Most exact, if it has one.'

/** Beside "+ Another photo of this item": how many photos the stack has, and that two is plenty. */
export const stackHint = (count) => `${count} of ${MAX_STACK} · front and back is enough`

/** The review card's Add photo slot once it is full. */
export const ADDED_FULL_HINT = `That's ${MAX_ADDED} photos, the most for one card.`
