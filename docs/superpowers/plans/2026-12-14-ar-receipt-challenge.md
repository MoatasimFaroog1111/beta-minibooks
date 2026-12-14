# Beta MiniBooks receipt decision

- Add domain tests for unique complete endings, constrained referral parameters, spoiler-free share and actual elapsed time. Run `cd web && node --test tests/receipt-challenge.test.mjs` to see red then green.
- Add `web/src/lib/receipt-challenge.mjs` for immutable story and pure validation/share/timing helpers.
- Add `web/src/app/ar/challenge/page.tsx` and a client child for RTL receipt, two free decisions, native share/copy/manual fallback and the existing /links catalogue CTA.
- Verify /ar/challenge at mobile and desktop widths and verify /links. Keep PayPal, auth, deployment, catalogues and navigation untouched.
- Do not introduce a datastore or telemetry. Opaque codes enable referrals but completions are not measured in this change; a future aggregate only counter requires a verified project-native store and explicit retention/testing.
