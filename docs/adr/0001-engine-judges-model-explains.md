# The engine judges moves; the language model only explains them

Language models misjudge chess positions and invent tactics. Stockfish therefore decides which moves are **Key moments** and how they are classified. The language model receives the engine's findings (evaluations, best moves, lines) and writes the **Coaching explanation**; it never picks or grades moves itself.

## Considered Options

- **Model reads the move list and finds mistakes itself**: rejected; ungrounded and unreliable.
- **Chess.com's own accuracy figures**: present only on some games and give no per-move detail, so they can be shown alongside but can't drive the review.
