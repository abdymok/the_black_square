# The Black Square — next-pass review draft

**Status:** review plan only. This document does not change the prototype or claim that browser testing has been completed.

## What is now fixed

The merged snapshot preserves 1,250 infrastructure observations and 575 derived death-accounting units as 1,825 marks. The observation sequence is the original October, November and December source-array order. A red mark is an accounting unit, not an identified person. A black mark is a source observation, not necessarily a unique physical asset.

The prototype now retains the full source records and validates the pinned inputs at runtime. The machine-readable record is `validation/validation-report-2026-12-10.json`.

## Review objective

Establish whether the existing interaction is legible and dependable at three actual viewport classes without changing the visual language or weakening the data distinctions:

1. Desktop, landscape, at 1366 × 768 and 1920 × 1080.
2. iPhone 11 portrait, 414 × 896 CSS pixels.
3. iPhone 11 landscape, 896 × 414 CSS pixels.

Use the actual device or browser responsive mode. A successful JavaScript validation is not evidence of a successful visual or touch test.

## Current layout model to verify

| Viewport | Intended presentation | Main question |
|---|---|---|
| Desktop | One 43-column field by default, with the option to separate the two mark classes | Does the field read as one composition without becoming too small? |
| Phone portrait | Two stacked 25-column fields, black observations first and red derived units second | Can the user understand the two populations and reach the last marks without losing orientation? |
| Phone landscape | Field on the left, inspector on the right | Is enough of the field and inspector visible to make selection practical? |

The desktop arrangement control is intentionally absent from the narrow layouts. Do not add a new control merely to make the layouts symmetrical.

## Manual test sequence

### 1. First paint and geometry

- Load the page with no hash and with a stable network connection.
- Confirm all 1,825 marks appear and that the final row is not clipped.
- Confirm the 1,250 black marks precede the 575 red marks in the agreed presentation order.
- Confirm the field has no horizontal page overflow at 414 px portrait width.
- Confirm desktop field sizing leaves room for the heading and inspector.
- Resize across the 900 px breakpoint and rotate the phone in both directions. Check for stale geometry, duplicated marks or a lost selection.

### 2. Identity and navigation

- Open field numbers 1, 1,250, 1,251 and 1,825 using the header lookup.
- Confirm 1,250 is the final source observation and 1,251 is the first derived unit.
- Open a record, use previous and next, then close the inspector.
- Reload a stable `#id=` URL and confirm the same record opens.
- Open a legacy `#n=` URL and confirm it resolves to the corresponding field position.
- Resize while a record is selected and confirm the selected identity remains selected.

### 3. Inspector content

- Select one approved observation, one review-status observation and one derived unit.
- Confirm review and QC status are visible for observations.
- Confirm absent optional fields read as not recorded rather than being inferred.
- Confirm the derived unit is explicitly described as an accounting unit, not a person.
- Expand and collapse the complete source record and confirm it remains readable on a narrow screen.
- Check source links open separately and do not discard the selected record.

### 4. Touch and keyboard

- On a physical phone, tap marks near all four corners and at the boundary between the two fields.
- Confirm taps select the intended mark and do not require pixel-perfect precision.
- Confirm the inspector can be scrolled independently and its navigation controls remain usable.
- On desktop, use Tab, arrow keys, Enter, Home, End and Escape.
- Confirm focus remains visible and selection is announced meaningfully.

### 5. Screen reader

- Test at least VoiceOver on iOS Safari and one desktop screen reader/browser pairing.
- Confirm the field has a useful accessible name and keyboard instructions.
- Confirm the active mark announcement distinguishes source observation from derived death-accounting unit.
- Confirm field number, review/QC state and unit ordinal are announced without implying that a derived unit identifies a person.
- Confirm the inspector's heading, labels, source links and complete-record disclosure are navigable.

## Acceptance criteria

- No missing, duplicated or reordered marks.
- No horizontal page scroll at iPhone 11 portrait width.
- No selection drift after resize or orientation change.
- Stable record links continue to resolve after reload.
- Touch targets remain practical and the inspector does not cover the only route to the last records.
- Screen-reader output preserves the source-observation / derived-unit distinction.
- No new colour, card treatment, gradient, animation or typography is introduced as a workaround.

## Issues to record, not silently redesign

For every failure, record viewport/device, browser, exact action, expected result, observed result and a screenshot or short recording if available. Separate defects from preferences. Do not change the data model, source order, mark totals or accounting language as part of a visual fix.

## Release boundary

The merge to `main` is complete. This review plan is a separate draft and does not deploy the page. A successful manual review should be recorded before describing the prototype as tested on desktop and iPhone.
