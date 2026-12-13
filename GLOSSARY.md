# Chess coach

An AI coach that reviews one of a player's recent Chess.com games and explains its key moments in plain language. Explanations are grounded in chess engine analysis, not in the language model's own judgment of positions.

## Language

### The game

**Reviewed player**:
The Chess.com user whose username was entered and whose game is being reviewed. They played one side of the game.
_Avoid_: User, player (alone), me

**Opponent**:
The other side of a reviewed game.

**Recent game**:
A finished game of the **Reviewed player**'s, taken from Chess.com's public game archives, that can be picked for a **Game review**.

**Game replay**:
The starting position and every move both sides actually played in a **Recent game**, in order through the final position.

**Engine line**:
A possible continuation calculated by the chess engine. Even when it starts with the move played, later moves can differ from the **Game replay**.

**Variation**:
A hypothetical sequence of legal moves explored from a position in the **Game replay** or an **Engine line**. It leaves the original game unchanged.

### The review

**Game review**:
The complete **Game replay** of one **Recent game**, with coaching at any **Key moments** it contains. A game with no **Key moments** still has a full **Game replay**.
_Avoid_: Analysis (that's the engine's job), report

**Engine evaluation**:
The chess engine's judgment of how good a position is for one side, and which move it considers best there.
_Avoid_: Eval score, rating (a rating belongs to a player)

**Key moment**:
A decision by the **Reviewed player** selected for coaching. A **Game review** has up to three, including instructive decisions in games with no major mistakes.
_Avoid_: Mistake (a key moment can be a strong move), highlight

**Tried move**:
A move the **Reviewed player** plays on the board at a **Key moment** instead of the move from the game, to ask the coach about it. It gets its own **Move classification** and **Coaching explanation**, compared against the move actually played.
_Avoid_: What-if, custom move, variation (a variation is a whole line)

**Move classification**:
The label a move earns from the **Engine evaluation** and the alternatives available in that position.

**Brilliant**:
A sound, non-forced material sacrifice confirmed by deeper analysis. Its symbol is !!.

**Best**:
The engine's first choice when a more specific positive **Move classification** does not apply.

**Good**:
A playable alternative that costs less than an **Inaccuracy**.

**Inaccuracy**:
A move that gave away a small part of the **Reviewed player**'s chances.

**Mistake**:
A move that gave away a clear part of the **Reviewed player**'s chances.

**Blunder**:
A move that gave away a large part of the **Reviewed player**'s chances, often turning a good or level position into a losing one.

**Only move**:
A move that was the single one keeping the position, where every alternative would have lost a large part of the **Reviewed player**'s chances.
_Avoid_: Brilliant move, great move (Chess.com's own labels, which mean something else)

**Fact sheet**:
Everything known to be true about one **Key moment**, taken from the game and the **Engine evaluation**. It's the only material the coach may draw on: a move or line absent from it may not appear in a **Coaching explanation**.
_Avoid_: Context, prompt data

**Lesson**:
The general takeaway a **Reviewed player** should carry into future games from a **Key moment**.
_Avoid_: Tip, advice

**Coaching explanation**:
The language model's plain-language account of a **Key moment**: what happened, why the engine judges it as it does, and its **Lesson**.

**Unverified explanation**:
A **Coaching explanation** that still mentions a move outside its **Fact sheet**, or contradicts the **Engine evaluation**, after one correction attempt. It's shown with a visible mark rather than hidden.

**Study suggestion**:
A concrete thing to practise, drawn from the **Lessons** of one **Game review**.

### Evaluation

**Grounded explanation**:
A **Coaching explanation** written from the full **Fact sheet**.

**Ungrounded explanation**:
A **Coaching explanation** written from the bare move list and the move number alone, used only as the comparison baseline.

**Engine-only explanation**:
A **Coaching explanation** written from the move list plus the **Engine evaluation**'s verdict, win chances, standing and best line, without the **Fact sheet**'s per-move facts or closed list of moves. Used only in the evaluation, to separate what the engine results give from what the **Fact sheet** adds.

**Invented move**:
A move mentioned in a **Coaching explanation** that is illegal in the position or absent from its **Fact sheet**.
_Avoid_: Hallucination (too broad)
