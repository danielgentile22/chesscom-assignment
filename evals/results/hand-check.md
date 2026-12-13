# Hand check

Five Key moments picked at random (seed 13).

## live-189477569566 23.Nd5 (blunder, ~1100)

**grounded_final** (passed: True)

> Nd5 traded knights and dropped your b-pawn
>
> You played `Nd5`, but after `Nxd5` `exd5` the black knight jumps away with `Nxb4`, grabbing your loose pawn on b4. Your win chance fell from 47% to 13%.
>
> Your pawn on b4 had no defender, and the knight trade let Black's other knight take it while escaping your pawn's attack. In the engine line, `d4` `e4` then pushes your knight on f3 back, and Black keeps the extra pawn and the easier game. Instead, `Nc2` guards the b4 pawn, and after `Kf8` `Nd2` the game stays balanced.
>
> Lesson: Before trading or moving a piece, check which of your pawns and pieces are undefended, and protect them first.


**ungrounded** (passed: False)

> Knight jump to d5 drops your b4 pawn
>
> You played `Nd5` to guard the b4 pawn, but after `Nxd5 exd5` Black simply took it with `Nxb4`. Your knight trade removed the very piece that was defending b4.
>
> A defender that can be traded off is not a real defender. After the exchange, your new pawn on d5 also became weak, and Black later won it too with `Bxd5`. Instead, a calm move such as `Nc2` would have kept the pawn safe.
>
> Lesson: Before defending with a piece, check whether your opponent can trade it off and then grab what it was protecting.

- unlisted_move: `Bxd5` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)
- wrong_verdict: The verdict must be 'blunder', as the fact sheet says, not 'mistake'.

## live-189362058510 15.Qxg4 (only_move, ~1550)

**grounded_final** (passed: True)

> Grabbing the knight was the only way
>
> You played `Qxg4`, taking the black knight on g4 for free. It was the only move that kept your big advantage.
>
> After `Qxg4`, Black's best is `Qxd4+`, winning back a pawn, but after `Qxd4` `Bxd4+` `Kh1` you stay a piece for two pawns ahead with an 89% win chance. If you had played `Nd5` or `Rf4` instead, Black gets `Bxd4+` and the knight joins the attack with `Nf2+`, forking your king and pieces, and your win chance drops to about 10%. The knight on g4 was a dangerous attacker sitting next to your king, so removing it was urgent.
>
> Lesson: When an enemy piece near your king can simply be captured, check whether taking it right away is both free material and the end of their attack.


**ungrounded** (passed: False)

> You grabbed a free knight
>
> Black's knight jumped to g4 with no protection, and you took it with `Qxg4`, simply winning a whole piece.
>
> Nothing defended the knight on g4. The queen on d8 doesn't reach it, and the bishop on c6 looks down the other diagonal. Taking it left you a full piece up with your rook already active on f5 and pressure on Black's kingside. Black's `Bd7` reply hits your queen and rook, so stay alert to that double attack, but you're clearly winning here.
>
> Lesson: When your opponent puts a piece on a square you attack, check what defends it; if nothing does, take it.

- unlisted_move: `Bd7` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)
- wrong_verdict: The verdict must be 'only_move', as the fact sheet says, not 'best'.

## daily-1002757270 13.Qxd8 (good, ~2200)

**grounded_final** (passed: True)

> Queen trade is fine, but bishop moves first
>
> You traded queens with `Qxd8`, and after `Rxd8` your bishop on a8 still has to find a safe square. The engine rated this a good, playable move that keeps your extra pawn.
>
> After `Rxd8`, Black's rook lands on the open d-file with tempo, and in the engine line `14. Bc6 Bc2 15. Bf4 Nxb2` Black wins back activity and picks off your b-pawn. The engine preferred `Bb7`, saving the bishop first so that if Black trades with `Qxd1`, you recapture with `Rxd1` and your rook takes the d-file instead. That keeps your win chance at 55% rather than 51%.
>
> Lesson: When a queen trade is on offer, think about who ends up controlling the open file afterward, and consider letting your opponent make the trade so your piece recaptures.


**ungrounded** (passed: False)

> Smart queen trade that rescues your bishop
>
> Your bishop on a8 was attacked by Black's queen along the open back rank, so you traded queens with `Qxd8`. After `Rxd8` you safely retreated with `Bg2`.
>
> You were up a rook for a knight and pawn, and trading queens removed Black's most dangerous attacker while keeping that edge. It also gained time: Black had to recapture, which let you rescue the bishop with no loss. Black's knight on c4 and bishop on f5 are still active, though, so you need to keep coordinating your pieces.
>
> Lesson: When you are ahead in material and a piece is under attack, look for a forcing trade that solves both problems at once.

- wrong_standing: After the move the engine gives the reviewed player a 51% win chance, so standing_after must be 'balanced', not 'reviewed_player'.

## live-189479189982 39.Rxc3 (best, ~1100)

**grounded_final** (passed: True)

> You grabbed the free rook — exactly right!
>
> Your opponent's rook on c3 was sitting right in front of your rook, and you took it with `Rxc3`. That was the engine's top choice and turned being down material into being clearly ahead.
>
> After `Rxc3`, the best your opponent can do is `Ne4`, and after `Rb3` `b5` `Rxb5` you stay well ahead with about a 91% win chance. If you had played something else, like `Re5` or `Kd2`, your opponent could take your rook instead (for example `Kd2` `Rxe3`) and the game would swing their way. With only 17 seconds left, spotting the simple capture was the key.
>
> Lesson: Every move, first check whether any enemy piece can be captured for free, especially when you are short on time.


**ungrounded** (passed: False)

> Recapture the rook and end up a full exchange
>
> After the knight grabbed your bishop on f2, you took back with `Rxc3`, collecting Black's rook that the knight was no longer guarding.
>
> The knight on e4 had been the only defender of the rook on c3, so when it captured on f2 the rook was left hanging. After this trade you have a rook against a knight with an extra pawn, which is a winning endgame. Any other move would have left you a whole rook down in time trouble.
>
> Lesson: When your opponent captures with a piece that was defending something, check what it left behind before anything else.

- wrong_verdict: The verdict must be 'best', as the fact sheet says, not 'only_move'.

## live-189361956520 6...Bg4 (good, ~1550)

**grounded_final** (passed: True)

> Bg4 was fine, but striking with f6 was stronger
>
> You developed your bishop to g4, pinning the knight on f3. It's a playable move, but the engine preferred hitting White's centre right away with `f6`.
>
> After `Bg4`, White calmly plays `c3` and can follow with `Qb3`, eyeing your b7 pawn and keeping the strong pawn chain on d4 and e5 intact. With `f6` instead, after `exf6 Nxf6` you open the f-file, develop your knight and can follow with `e5`, challenging White's centre directly. That kept the game fully even (51%), while your move let White get slightly more comfortable.
>
> Lesson: When your opponent builds a big pawn centre, look first for pawn breaks like ...f6 or ...e5 to challenge it before making quieter developing moves.


**ungrounded** (passed: False)

> Pinning the knight to pressure e5
>
> You played `Bg4`, pinning White's knight on f3 against the queen on d1. That knight is the main defender of the pawn on e5, which your knight on c6 and bishop on g7 already attack.
>
> With the knight pinned, you threaten `Bxf3`, removing the pawn's key defender and possibly winning it. The pin also stays on the board for later: after the d-file opened, your bishop was still eyeing the queen on d1. That is exactly how `Bxd1` won White's queen after `Nxd4` unpinned the knight.
>
> Lesson: When an enemy piece is defending something you're attacking, look to pin or remove it, and keep pins on the board in case your opponent forgets about them.

- unlisted_move: `Bxf3` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet.
- illegal_move: `Bxd1` is not a legal move in any position of this moment. (played in the game, not counted as invented)
- unlisted_move: `Nxd4` is not in the fact sheet's moves, so the engine never graded it. Use only moves from the fact sheet. (played in the game, not counted as invented)
