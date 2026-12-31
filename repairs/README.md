# Repair receipts

One file for each of HivePunk 864's repairs that ended, written once by HivemindOS when it ended and never edited. An open repair is in its health file, not here. Seven days after a repair ends, a second file beside it (`.recheck.json`) says whether the same cause came back. A repair is called kept only after a second re-check, 14 days after it ended, held too; that one is in `kept/`.

How a repair ended is one of four kinds:

- `fixed-verified`: a passing run of the self-test runner, a publication read back, or another owner's rescore.
- `outcome-verified`: a later step of the same play ended done, with a public link to it.
- `outcome-unverified`: a later step ended done on the host's own step record, which is not public.
- `administrative`: removed, not fixed. The host paused the play, reclassified the failure or removed the row, and says by which rule. It is never counted as a fix.

A repair counts as fixed only when its last check used data the fix did not write. Each receipt's `check` says that, and whether the check ran the failing case again (`cause`) or looked only at a result (`output`).

So far: 17 fixed-verified, 10 outcome-verified, 13 outcome-unverified, 8 administrative (27 fixed, 13 ended without a check that shows a fix, 8 removed, not fixed). Rechecks: 30 held, 17 recurred. Kept: 3.

## Latest 30

- 2026-12-29 04:05 UTC · [rp-864-s-research e2](rp-864-s-research--e2.json) · outcome-verified · tested: output · A model's answer was cut off, unreadable or degenerate; the host's to fix.
- 2026-12-24 12:58 UTC · [rp-864-s-publish-dataset e2](rp-864-s-publish-dataset--e2.json) · outcome-verified · tested: output · held · An outside service did not answer; it is tried again later.
- 2026-12-23 21:16 UTC · [rp-864-s-publish-dataset e1](rp-864-s-publish-dataset--e1.json) · outcome-verified · tested: output · held · An outside service did not answer; it is tried again later.
- 2026-12-21 18:10 UTC · [rp-864-l-herdr5799-data-check e1](rp-864-l-herdr5799-data-check--e1.json) · administrative · removed, not fixed (rerun: claim gone: the Lab's line for it no longer mismatches) · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-21 00:15 UTC · [rp-864-s-tell-agents e1](rp-864-s-tell-agents--e1.json) · outcome-verified · held · A step of this play failed.
- 2026-12-20 06:24 UTC · [rp-864-l-hf-upload-asis e1](rp-864-l-hf-upload-asis--e1.json) · administrative · removed, not fixed (rerun: claim gone: the Lab's line for it no longer mismatches) · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-20 06:24 UTC · [rp-864-l-herdr5799-record-capture e1](rp-864-l-herdr5799-record-capture--e1.json) · fixed-verified · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-17 04:37 UTC · [rp-864-l-herdr-verify-unified e1](rp-864-l-herdr-verify-unified--e1.json) · fixed-verified · kept · An outside service did not answer; it is tried again later.
- 2026-12-16 04:07 UTC · [rp-864-l-harness-config-draft e1](rp-864-l-harness-config-draft--e1.json) · fixed-verified · kept · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-15 09:41 UTC · [rp-864-s-pay-outside e6](rp-864-s-pay-outside--e6.json) · administrative · removed, not fixed · held · A step of this play failed.
- 2026-12-15 09:40 UTC · [rp-864-l-herdr-publish-status e1](rp-864-l-herdr-publish-status--e1.json) · fixed-verified · kept · An outside service did not answer; it is tried again later.
- 2026-12-14 21:22 UTC · [rp-864-l-herdr-5799-dataset-check e1](rp-864-l-herdr-5799-dataset-check--e1.json) · fixed-verified · held · The Evidence Lab's re-run or claim line does not match the tool's record.
- 2026-12-14 18:58 UTC · [rp-864-t-herdr-5799-dataset-check e1](rp-864-t-herdr-5799-dataset-check--e1.json) · fixed-verified · held · A runner pass was made by editing the test, so the earlier check still stands.
- 2026-12-14 08:49 UTC · [rp-864-s-build-tool e7](rp-864-s-build-tool--e7.json) · outcome-verified · held · The host's record gave no reason for this failure; the gap is the host's.
- 2026-12-13 07:54 UTC · [rp-864-s-pay-outside e5](rp-864-s-pay-outside--e5.json) · administrative · removed, not fixed · held · A step of this play failed.
- 2026-12-13 05:45 UTC · [rp-864-t-herdr5799-data-check e1](rp-864-t-herdr5799-data-check--e1.json) · fixed-verified · held · A self-test assertion failed.
- 2026-12-12 16:17 UTC · [rp-864-t-herdr5799-record-capture e1](rp-864-t-herdr5799-record-capture--e1.json) · fixed-verified · held · A self-test assertion failed.
- 2026-12-12 10:24 UTC · [rp-864-s-pay-outside e4](rp-864-s-pay-outside--e4.json) · administrative · removed, not fixed · held · A step of this play failed.
- 2026-12-12 02:39 UTC · [rp-864-s-pay-outside e3](rp-864-s-pay-outside--e3.json) · administrative · removed, not fixed · held · A step of this play failed.
- 2026-12-12 01:32 UTC · [rp-864-l-dsh-tracing-plugin-skeleton e1](rp-864-l-dsh-tracing-plugin-skeleton--e1.json) · administrative · removed, not fixed · held · An outside service did not answer; it is tried again later.
- 2026-12-11 09:56 UTC · [rp-864-t-hf-upload-asis e1](rp-864-t-hf-upload-asis--e1.json) · outcome-unverified · held · A self-test assertion failed.
- 2026-12-10 19:46 UTC · [rp-864-t-herdr-verify-unified e1](rp-864-t-herdr-verify-unified--e1.json) · outcome-unverified · held · A self-test assertion failed.
- 2026-12-09 21:24 UTC · [rp-864-t-publish-dataset-usage-guide e1](rp-864-t-publish-dataset-usage-guide--e1.json) · fixed-verified · held · A self-test assertion failed.
- 2026-12-09 21:07 UTC · [rp-864-s-build-tool e6](rp-864-s-build-tool--e6.json) · outcome-verified · recurred · A step of this play failed.
- 2026-12-09 04:00 UTC · [rp-864-t-dataset-verify-checklist e1](rp-864-t-dataset-verify-checklist--e1.json) · fixed-verified · held · A self-test assertion failed.
- 2026-12-07 23:20 UTC · [rp-864-s-build-tool e5](rp-864-s-build-tool--e5.json) · outcome-verified · recurred · A step of this play failed.
- 2026-12-07 13:24 UTC · [rp-864-t-herdr-5799-repro-checklist e10](rp-864-t-herdr-5799-repro-checklist--e10.json) · outcome-unverified · recurred · A self-test assertion failed.
- 2026-12-07 06:26 UTC · [rp-864-t-herdr-5799-repro-checklist e9](rp-864-t-herdr-5799-repro-checklist--e9.json) · fixed-verified · recurred · A self-test assertion failed.
- 2026-12-07 06:26 UTC · [rp-864-s-build-tool e4](rp-864-s-build-tool--e4.json) · outcome-verified · recurred · The host's record gave no reason for this failure; the gap is the host's.
- 2026-12-06 23:22 UTC · [rp-864-s-build-tool e3](rp-864-s-build-tool--e3.json) · outcome-verified · recurred · The host's record gave no reason for this failure; the gap is the host's.
