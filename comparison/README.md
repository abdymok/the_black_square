# The Black Square — visual comparison

This is a controlled visual comparison built from the record-backed implementation at `1922614819ad839c8df6450a5a217df44c59babb`.

All three variants use the same 1,250 source observations, 575 derived accounting units, source order, record identities, selection content and interaction code. No underlying data is changed.

## Variants

- **Current** — existing palette and existing layout calculation. The actual current background is warm off-white (`#f5f3ee`), not pure white. Gap: 1 CSS pixel.
- **White** — pure white ground (`#ffffff`), with the same near-black and crimson. Grid squares and the 1-device-pixel gap are snapped to device pixels.
- **Bone** — existing warm off-white ground (`#f5f3ee`), with the same pixel-snapped geometry as White.

The comparison uses one HTML file. Select a variant with the URL query parameter:

- `?variant=current`
- `?variant=white`
- `?variant=bone`

No selector or other persistent interface is added to the field.

## Preview links

- Current: https://raw.githack.com/abdymok/the_black_square/67c8a90394c02cf9b81dacd1c9a21b57dbc16b07/comparison/black-square-visual-comparison.html?variant=current
- White: https://raw.githack.com/abdymok/the_black_square/67c8a90394c02cf9b81dacd1c9a21b57dbc16b07/comparison/black-square-visual-comparison.html?variant=white
- Bone: https://raw.githack.com/abdymok/the_black_square/67c8a90394c02cf9b81dacd1c9a21b57dbc16b07/comparison/black-square-visual-comparison.html?variant=bone

## Scope and limits

This is a visual comparison only. It does not change the existing record-backed implementation or PR #4. It does not merge or deploy anything. The selected-record interaction is unchanged so it can be compared separately.

The current variant preserves the existing layout algorithm. The two comparison variants use a one-device-pixel gap and integer device-pixel square sizes. The browser chooses the grid dimensions by maximizing square size for the available viewport. Because the tighter geometry is calculated independently, column/row counts may differ slightly from Current; record order remains unchanged.

Real-device visual and touch testing remains necessary.