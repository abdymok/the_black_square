# The Black Square — morning checkpoint

Date: 12 December 2026

## Approved baseline

The approved Beta 33 branch remains `black-square-beta-33-iphone-approved-2026-12-11`, based on commit `2291d0ccde956e44b6b77cdc12c414b4609e5c60`.

Its approved design remains unchanged: the 1,825-mark field and layout, the darker crimson `#801827`, the inset highlight, the subtle fine-pointer hover outline, and the established popup and accessibility refinements.

Preview: https://raw.githack.com/abdymok/the_black_square/black-square-beta-33-iphone-approved-2026-12-11/index.html

## Popup clarity follow-up

Separate branch: `black-square-beta33-popup-data-clarity-2026-12-12`

PR: https://github.com/abdymok/the_black_square/pull/17

The proposed changes address the public-minimum status-key mismatch, replace internal status wording with a dated plain-language label, prefix evidence fragments with "Reported:", and remove the seed explanation from popup notes while retaining it in page and screen-reader descriptions.

A JavaScript syntax defect in the dotted status key was corrected on this branch on 12 December 2026 (commit `b8f0679660c38148a2d426729acae5b410ebf8bd`). The key is now quoted as a valid object-literal property. PR #17 remains unmerged and should receive a fresh syntax/browser check before approval. No change was made to the approved Beta 33 branch.

## Magnification experiment

Separate branch: `experiment-magnification-lens-2026-12-12`

Latest reported experimental commit at this checkpoint: `eb09eed`.

Preview with the approved touch-release behaviour:
https://raw.githack.com/abdymok/the_black_square/experiment-magnification-lens-2026-12-12/index.html?release=open&v=2

The lens redraws the underlying marks as larger sharp squares. It is optional and does not alter the underlying field or records. Claude's headless Chromium checks reported pixel-identical rendering with the lens off at the tested desktop and phone viewports, accurate mark targeting, and working mouse, keyboard and simulated-touch interactions. Real-device behaviour was not tested by Claude.

### User-tested decisions

- Touch magnification is a keeper.
- Approved touch gesture: press and hold to show the lens, slide to inspect, lift to open the outlined mark.
- The alternative look-only release behaviour (lift closes without opening) was tested and rejected.
- A quick tap continues to open a record normally.
- On the ASUS Zenbook, the desktop lens is unobtrusive. It may remain optional and activated with `Z`; it need not call attention to itself.
- Keep the experiment separate. Do not merge it into Beta 33 yet.

## Next steps

1. Keep Beta 33 untouched.
2. Treat the magnification branch as the current design experiment/keeper, pending any further refinements.
3. Recheck PR #17 after the syntax correction, including a browser parse/runtime check, before considering a merge.
4. If magnification is later promoted, review the complete branch diff against the approved baseline and merge only after an explicit decision.

This checkpoint records decisions and branch state. It does not certify the experimental branch as merged or replace device testing.
