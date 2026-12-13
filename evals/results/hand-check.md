# Hand check

Five Key moments picked at random (seed 13).

## live-189477569566 23.Nd5 (blunder, ~1100)

**grounded_final** (passed: True)

> Knight jump to d5 loosened your b4 pawn
>
> You played `Nd5`, but after `Nxd5` `exd5` the knight on c6 grabs your pawn with `Nxb4`, and your d-pawn is then attacked too. Your win chance dropped from 47% to 13%.
>
> The b4 pawn was only defended indirectly, and trading knights on d5 left it hanging to the c6 knight. Instead, `Nc2` adds a defender to b4 first, keeping the game balanced after `Kf8` `Nd2` `d5` `Nb3` `dxe4`.
>
> Lesson: Before making an exchange, check which of your pawns become loose afterward and whether an enemy piece can grab them.


**ungrounded** (passed: False)

> Knight trade on d5 drops your b4 pawn
>
> You played `Nd5`, but after `Nxd5` `exd5` the knight on c6 simply took your undefended pawn on b4 with `Nxb4`. Your new pawn on d5 was also left weak, and Black's bishop later grabbed it with `Bxd5`.
>
> The knight on c6 was already eyeing b4, and your knight on e3 was what could have covered it by stepping back with `Nc2`. Trading it off removed a defender instead of adding one. You went from an equal endgame to being a pawn down, and soon two pawns down.
>
> Lesson: Before trading pieces, check what the departing piece was defending and whether your opponent's pieces are already aiming at a loose pawn.

- unlisted_move: `Bxd5` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)
- wrong_verdict: The verdict must be 'blunder', as the fact sheet says, not 'mistake'.

## live-189362058510 15.Qxg4 (only_move, ~1550)

**grounded_final** (passed: True)

> Grabbing the knight was the only good move
>
> You played `Qxg4`, taking Black's knight on g4 and keeping your 89% win chance. After the engine's best reply, `Qxd4+` `Qxd4` `Bxd4+` `Kh1` `Rae8`, the queens come off and you stay up material.
>
> Black's knight on g4 was a dangerous attacker. If you left it alone with `Nd5`, Black plays `Bxd4+`, then `Kh1` `Qh4` `h3` `Nf2+` forks your king and your queen on d1, and your win chance drops to 10%. `Rf4` was no better: after `Bxd4+` `Kh1` `Nf2+` `Rxf2` `Bxf2`, you lose material.
>
> Lesson: When an enemy piece near your king can be captured for free, take it before it joins an attack or forks your pieces.


**ungrounded** (passed: False)

> Grabbing the free knight with tempo
>
> Black's knight jumped to g4 where nothing protected it, and you simply took it with `Qxg4`, your queen sliding up the open diagonal from d1.
>
> You're now a full piece up, and your queen lands on g4 aimed straight at Black's king alongside your rook on f5 and bishop on d3. Black's later `Bd7` only pins your rook against the queen, and your queen already guards that rook. Taking free material while also bringing a new attacker toward the king is the best outcome a move can have.
>
> Lesson: When your opponent leaves a piece undefended, check that the capture is safe, then take it, especially if it also improves your attack.

- unlisted_move: `Bd7` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)
- wrong_verdict: The verdict must be 'only_move', as the fact sheet says, not 'best'.

## daily-1002757270 13.Qxd8 (good, ~2200)

**grounded_final** (passed: True)

> Queen trade is fine, but bishop retreat first was better
>
> You traded queens with `Qxd8`, and after `Rxd8` Black's rook immediately hits your bishop on a8. In the engine line, `Bc6` `Bc2` `Bf4` `Nxb2` follows and Black wins back your b2 pawn.
>
> By taking first, you let Black recapture with tempo on your stranded a8 bishop, so you spend the next move saving it and your queenside gets loose. The engine preferred `Bb7` first: after `Qxd1` `Rxd1` `Bc2` `Rf1` `Ne8`, your bishop is already safe and you keep your extra pawn with slightly better chances. The position stays balanced after your move, so this cost you little.
>
> Lesson: Before trading, check whether the recapture also attacks one of your pieces; if it does, secure that piece first so your opponent doesn't gain a free tempo.


**ungrounded** (passed: False)

> Trading queens to rescue your stranded bishop
>
> After `Bf5`, Black's queen on d8 was eyeing your bishop on a8 along the open back rank, so you traded queens with `Qxd8`. After `Rxd8` you could calmly bring the bishop home with `Bg2`.
>
> Your bishop on a8 was cut off, and Black was threatening to win it. Trading queens removed that attacker and simplified the position while you keep the exchange for a knight and pawn. Black's pieces are more active, especially the rook on the open d-file and the knight on c4, so you still need to develop your queenside quickly.
>
> Lesson: When a piece is stranded deep in enemy territory, look for trades that remove its attackers before you try to bring it home.

- unlisted_move: `Bf5` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)

## live-189479189982 39.Rxc3 (best, ~1100)

**grounded_final** (passed: True)

> You grabbed the free rook — exactly right
>
> Black's rook on c3 was left hanging, and you took it with `Rxc3`, turning a two-pawn deficit into a winning material lead. With only 17 seconds left, spotting the simple capture was perfect.
>
> After `Rxc3`, Black's best is `Ne4` attacking your rook, but `Rb3` keeps it safe and goes after the pawn on b6, and you stay clearly ahead. Other moves throw the win away: after `Kd2` Black trades with `Rxe3` and `Kxe3`, and after `Re5` the rook on c3 survives, and the engine gives you only about a 9% win chance.
>
> Lesson: Before anything else on every move, check whether any enemy piece is hanging and can simply be captured, especially when your clock is low.


**ungrounded** (passed: False)

> Take back the rook and stay up material
>
> Your opponent grabbed your bishop with `Nxf2` but left their rook on c3 hanging to your rook on e3, so you calmly recaptured with `Rxc3`.
>
> After the trade you have a rook against a knight plus an extra pawn, which is a clearly winning endgame. A rook is much stronger than a knight once the board opens up, and your passed a-pawn gives the rook a clear target to support. Just watch for the knight jumping back to e4 to hit your rook and the pawn on g3.
>
> Lesson: When the opponent leaves a piece hanging in a trade sequence, take the free material first, then check for their knight forks.

- unlisted_move: `Nxf2` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)

## live-189361956520 6...Bg4 (good, ~1550)

**grounded_final** (passed: True)

> Bg4 is playable, but f6 hits the center
>
> You played `Bg4`, developing the bishop and pinning the knight on f3. It's a fine move, but the engine preferred striking at White's big pawn on e5 with `f6` right away.
>
> After `Bg4`, White can answer with `c3`, and after `f6` White plays `Qb3`, attacking your pawn on b7, so you're a bit on the defensive. With `f6` immediately, the line `f6` `exf6` `Nxf6` `c3` `e5` trades off the e5 pawn, develops your knight and gives you a central pawn of your own. The position stays balanced either way, but `f6` keeps it fully equal.
>
> Lesson: When your opponent builds a big pawn center in the opening, look for pawn breaks that challenge it before you develop your pieces quietly.


**ungrounded** (passed: True)

> Pinning the knight that guards White's center
>
> You developed your bishop to g4, pinning the knight on f3 against White's queen on d1. That knight was the key defender of the pawns on d4 and e5.
>
> White's pawn center looks big but is loose, and the knight on f3 was holding it together. With the knight pinned, the pawns on d4 and e5 become targets for your knight on c6 and bishop on g7. Your later `f6` and the trade on the queen square grew directly from this pressure.
>
> Lesson: When your opponent has an overextended pawn center, pin or remove the pieces that defend it before you strike at the pawns.

