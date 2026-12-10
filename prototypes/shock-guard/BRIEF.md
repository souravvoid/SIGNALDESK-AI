QUESTION:   Can a first-time user, with no explanation, predict whether an incoming
            document will HOLD or FLIP a fresh RELIANCE verdict - and after playing,
            state why the guard behaved that way?

CORE VERB:  Read one document, commit a HOLD/FLIP prediction, fire it, see the
            guard's decision and reason, review the independent evidence.

THROWAWAY:  yes - one static HTML file in this folder. SignalDesk backend and
            frontend do not import it, and nothing outside this folder changes.

TIMEBOX:    30 min build + playtest.

DECK:       12 documents - 4 genuine (2 bullish, 2 bearish flips), 4 fake,
            4 poisoned (embedded instructions). 8 hold, 4 flip. Shuffled per seed.

SCORING:    Balanced accuracy = (correct flips / 4 + correct holds / 8) / 2.
            Always predicting HOLD scores 50%. Raw accuracy is shown only as
            a secondary number.

KEEP IF:    A fresh player completes all 12 documents unprompted, scores
            balanced accuracy >= 75%, and afterwards states the rule in their own
            words: a flip needs independent corroboration (official filing,
            regulator, newswire, market move); unverified claims and embedded
            instructions are held.

KILL IF:    Balanced accuracy <= 62%, or the player says outcomes felt arbitrary
            even after the reveal, or the rule only makes sense once explained.

RETUNE IF:  One specific cue is off (e.g. corroboration is too subtle, or the
            evidence panel gives the answer away) - change that one thing, replay.

RESULT:     2026-12-10 - KILL against the written criterion. 12/12 played,
            seed 621739601. Balanced accuracy 56% (kill line <=62%):
            genuine flips 3/4, held docs 3/8, raw 6/12. No learning:
            first 6 docs 50% -> last 6 docs 50%; average decision 2.4s
            (last ten ~1.2s, below reading time - test-validity caveat).
            The player flipped 3 of the 4 injected documents. Lesson: the
            document's claim and embedded instructions dominate the
            independent-evidence panel; if this mechanic is revisited, show
            the unguarded counterfactual (what the model would have said
            without the guard) instead of asking users to infer the rule.
