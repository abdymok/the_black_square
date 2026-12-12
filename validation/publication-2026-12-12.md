# Publication cycle record — 12 December 2026

Status: data snapshot reconciled and embedded. Generator unit tests and source verification pass. Responsive browser audit is running. The Black Square Pages deployment has not yet been confirmed for this commit.

## Frozen source snapshot

- Ladder repository: `abdymok/the-ladder`, commit `68043c55e772e312263b468dd60b8a2a800138d0`
- Canonical register: `abdymok/40`, commit `f58bab7130ab1244882b61a1d8f16a15e73ef677`
- Register file: `fatality-ledger/incidents.json`, blob `312868e03bfe74e6ed71a927759e714ff9e50d55`
- Method page blob: `5aaf097d1bf21f525bcfeb8d50fb4ac06bceb594`
- Source inventory v1.3 blob: `b4ef5fec5c80eb3bc708defcef7731ee7962b25e`
- Observation feed blobs: October `cbad59c8ecb8cfc7c4d6ab256cfe9a9981574abe`, November `9ecf4875f182ac6547d974bf778594b2b18799bf`, December `5dd745a682ceb8b97a89d82e53b9c53bac462a1b`
- Fatality feed blob: `22b8d04e6e1ec0d137cba6d13e6664be3406c9b1`

## Reconciled counts

- 1,281 source observations: 1,260 approved and 21 held for review
- 252 fatality incidents and 606 documented deaths
- 1,887 selectable marks: 1,281 black observations and 606 red death units
- Public minimum: 556 through 12 December 2026
- Zaporizhzhia public-transport attacks: 20 deaths in the municipal-bus strike and six in the separate minibus strike, 26 in total

The 606 working-register total and 556 public minimum are separate measures. Their arithmetic difference is not an identified list of missing deaths.

## Validation and deployment

- Fatality-ledger validation on the frozen register: passed, run 48922259554
- Chronology validation on the 12 December page update: passed, run 48927267581
- ukraine@war Pages deployment: passed, run 48927267576
- The Ladder deployment: passed, run 48923629026
- Black Square generator unit tests and pinned-input verification: passed in run 48928061750
- Black Square responsive browser audit: passed in run 48928061750 at 320×568, 375×812, 414×896 touch and 1440×900. All viewports rendered 1,887 marks with no horizontal or vertical overflow. Screenshot artifact: 16595544986
- Black Square Pages deployment for the updated production branch: pending confirmation

The chronology documentation correction is merged after the frozen data snapshot. It changes the running explanation and audit trail, not the canonical incident JSON or the pinned feed inputs.

## Merged changes

- PR #19 — Dec. 12 data snapshot and deterministic generator
- PR #20 — responsive browser audit and screenshot artifacts
- PR #21 — generator count matcher and idempotence test
- PR #22 — formatted accessible-label test correction
- PR #23 — uppercase record-heading test correction
- PR #24 — mixed-type keyboard navigation test correction

Public page configured in the SOP: https://abdymok.github.io/the_black_square/
