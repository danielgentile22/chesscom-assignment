# Hand check

Five Key moments picked at random (seed 13).

## live-189477569566 23.Nd5 (blunder, ~1100)

**grounded_final** (passed: True)

> Knight jump to d5 drops the b4 pawn
>
> You played `Nd5`, but Black can simply trade with `Nxd5`, and after `exd5` the knight on c6 grabs your pawn with `Nxb4`, which also attacks your pawn on d5. Your win chance fell from 47% to 13%.
>
> The knight on d5 only looked like it defended the b4 pawn; once Black traded it off, that defence disappeared and the pawn fell. The engine preferred `Nc2`, which defends the b4 pawn with a knight that can't be traded off so easily, and after `Kf8` `Nd2` `d5` `Nb3` `dxe4` the game stays roughly balanced.
>
> Lesson: Before relying on a piece to defend something, check whether your opponent can just trade that piece off and then take what it was guarding.


**ungrounded** (passed: False)

> Flashy knight jump, but the b4 pawn was hanging
>
> Your opponent's `Nc6` attacked your undefended pawn on b4, and you answered with `Nd5`. After `Nxd5 exd5 Nxb4`, Black simply collected the pawn.
>
> The trade on d5 didn't create any threat, so it gave Black time to grab material for free. Your new pawn on d5 also became a target for the bishop on b7, and Black later won it too. A quiet defensive move like `Nc2` or `Rdc1` would have kept the material balance.
>
> Lesson: Before playing an active move, check what your opponent's last move attacked and make sure you aren't leaving a piece or pawn hanging.

- unlisted_move: `Nc6` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)
- unlisted_move: `Rdc1` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet.
- wrong_verdict: The verdict must be 'blunder', as the fact sheet says, not 'mistake'.

## live-189362058510 15.Qxg4 (only_move, ~1550)

**grounded_final** (passed: True)

> Grabbing the knight was the only move
>
> You played `Qxg4`, capturing Black's knight on g4 and, according to the engine notes, defending your pawns on g2 and d4 at the same time. It was the single move that kept your advantage.
>
> After `Qxg4`, Black's best is `Qxd4+`, but after `Qxd4` `Bxd4+` `Kh1` `Rae8` you stay up 2 pawns of material, with an 89% win chance. If you had played `Nd5` instead, Black gets `Bxd4+` `Kh1` `Qh4` `h3` `Nf2+`, a check that attacks your queen on d1, and you end up a pawn down. `Rf4` was no better: after `Bxd4+` `Kh1` `Nf2+` `Rxf2` `Bxf2`, you would be 3 pawns down.
>
> Lesson: When an enemy piece is close to your king, check whether you can simply capture it before it can start giving checks.


**ungrounded** (passed: False)

> Grabbing the free knight was correct
>
> Black's knight jumped to g4, where your queen on d1 could simply take it, and you played `Qxg4` to win a whole piece.
>
> Black's idea was `Bd7`, lining the bishop up against your rook on f5 with your queen behind it. But you stayed calm and found `Bxh6`, threatening checkmate on g7, so the trick didn't work and you kept a big advantage.
>
> Lesson: When a piece is offered for free, check the opponent's follow-up trick, but don't be scared off by it if you have a strong reply.

- unlisted_move: `Bd7` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)
- unlisted_move: `Bxh6` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)
- wrong_verdict: The verdict must be 'only_move', as the fact sheet says, not 'best'.

## daily-1002757270 13.Qxd8 (good, ~2200)

**grounded_final** (passed: True)

> Queen trade is fine, but bishop first was better
>
> You traded queens with `Qxd8`, and after `Rxd8` Black's rook attacks your bishop on a8. In the engine line `Bc6` `Bc2` `Bf4` `Nxb2`, Black wins back the pawn and material is level.
>
> By capturing first, you let Black's rook land on d8 with tempo against your bishop, so you spend a move saving it while Black grabs the b2 pawn. The engine preferred `Bb7`, rescuing the bishop first: after `Qxd1` `Rxd1` `Bc2` `Rf1` `Ne8` you stay a pawn up. Your win chance slipped from 55% to 51%, so the position stays balanced.
>
> Lesson: Before trading, check whether the recapture attacks one of your pieces, and move that piece to safety first if you can.


**ungrounded** (passed: True)

> Sensible queen trade that rescues your bishop
>
> Your bishop on a8 was attacked by Black's queen along the back rank, so you traded queens with `Qxd8`. After `Rxd8` you calmly brought the bishop home with `Bg2`.
>
> You had won the exchange (a rook for a knight and pawn), but the bishop on a8 was stranded and under fire. Trading queens removed the attacker without losing time, and the long diagonal stayed open for the retreat. Black's rook does take the open d-file, but you keep your material edge in a calmer endgame.
>
> Lesson: When you're ahead in material and a piece is stranded, trading off the attacker is a clean way to secure the gain.


## live-189479189982 39.Rxc3 (best, ~1100)

**grounded_final** (passed: True)

> You grabbed the free rook — exactly right
>
> Black's rook on c3 was sitting there to be taken, and you captured it with `Rxc3`, the engine's top choice. After Black's best reply `Ne4`, which attacks your rook, you are up 3 pawns of material.
>
> Taking the rook turns a position where you were down 2 pawns into one where you are clearly ahead, and the engine line `Rxc3` `Ne4` `Rb3` `b5` `Rxb5` `Nxg3` keeps you up 3 pawns. If you had played something else, like `Kd2`, Black trades with `Rxe3` `Kxe3` and your winning chances drop to about 6%. Even `Re5` lets Black stay ahead.
>
> Lesson: Before any other plan, always check whether your opponent has left a piece you can simply capture, especially when your clock is low.


**ungrounded** (passed: False)

> Recapturing the rook keeps you up the exchange
>
> After Black grabbed your bishop with `Nxf2`, you took back the rook on c3 with `Rxc3`. This finished the trade sequence that started with the queen exchange.
>
> Anything else would leave you a whole rook down, so this recapture was essential. Afterward you have a rook against a knight and an extra pawn, a clearly better endgame. Your rook can now get active along open files and go after Black's loose pawns.
>
> Lesson: When a trade sequence ends, first make sure you take back the material you are owed before anything else.

- unlisted_move: `Nxf2` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)

## live-189361956520 6...Bg4 (good, ~1550)

**grounded_final** (passed: True)

> Playable pin, but striking the center was better
>
> You played `Bg4`, pinning the knight on f3, which is a reasonable developing move but let your win chance slip from 51% to 42%. The engine preferred `f6`, hitting White's advanced e5 pawn right away.
>
> After `Bg4`, White can calmly play `c3` to defend the d4 pawn, then `Qb3` attacks your pawn on b7, and in that line you end up a pawn down after `exf6`. With `f6` first, play could go `exf6` `Nxf6` `c3` `e5` `Bc4`, where material stays level and your knight and pawns are active in the center.
>
> Lesson: When your opponent pushes a pawn deep into your position, challenge it quickly before developing pieces that don't help against it.


**ungrounded** (passed: False)

> Active pin that pressures White's center
>
> You developed your light-squared bishop to g4, pinning the knight on f3 to White's queen on d1. That knight is the main defender of White's pawns on d4 and e5.
>
> With the knight pinned, White's advanced center gets harder to hold, and your knight on c6 and bishop on g7 are already hitting d4. That is why you could follow up with `f6` and break open the center a few moves later. White's queen ended up exposed on d1, which you later punished with `Bxd1`.
>
> Lesson: When your opponent's center leans on one defender, pin or attack that defender to make the pawns hard to hold.

- illegal_move: `Bxd1` is not a legal move in any position of this moment. (played in the game, not counted as invented)
