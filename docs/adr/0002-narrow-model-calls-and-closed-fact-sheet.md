# Narrow model calls, checked by code against a closed fact sheet

The coach is a pipeline of single-purpose model calls (one **Explain** call per **Key moment**, then one **Summarize** call over the checked explanations) instead of one call that writes the whole **Game review**. Between them, a deterministic verifier checks every move an explanation mentions: it must appear in that moment's **Fact sheet** (move numbers aren't checked, so the same notation from another point in a line passes), a run of moves must follow one of its lines in order, and the explanation's verdict must match the **Engine evaluation**. A failure gets one retry with the verifier's complaint; a second failure is shown as an **Unverified explanation**. We chose this so every step's output can be inspected, evaluated and fixed on its own, and so the summary can only build on verified text.

## Considered Options

- **One call for the whole review**: cheaper and reads as one story, but a bad output can't be traced to a step, and the summary could repeat an unverified claim.
- **Grading moves outside the fact sheet with the engine on the fly**: would let a good but unlisted move through, but makes the fact sheet's boundary optional and the verifier harder to reason about.
