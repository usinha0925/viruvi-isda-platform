# Historical request: full Master Agreement layout

The original request was to use the local Master Agreement DOCX as a source template,
populate its date and party details, and prepend the agreement before appending the
Schedule and Credit Support Annex. An intermediate revision specified the first 26
pages; the request was later expanded to a full 28-page prefix.

## Superseding decision

This request was explicitly superseded. Do not extract, copy, transcribe, or embed text
or pages from a Master Agreement reference DOCX or PDF. The active output is the
original synthetic Schedule and Paragraph 13 Credit Support Annex, with the Master
Agreement incorporated by reference. Follow
[`03-realistic-isda-layout.md`](./03-realistic-isda-layout.md) for current requirements.

## Verification

Check that both renderers produce a Schedule-first document, do not depend on the
reference files, and do not prepend Master Agreement pages. The Schedule-first tests
in `tests/test_generator.py` cover these expectations.
