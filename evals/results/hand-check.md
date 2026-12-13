# Hand check

Five Key moments picked at random (seed 13).

## live-189477569566 23.Nd5 (blunder, ~1100)

**grounded_final** (passed: True)

> Nd5 lets the b4 pawn fall for free
>
> You played `Nd5` to guard the pawn on b4, but after `Nxd5` `exd5` the knight that defended b4 is gone, and Black grabs it with `Nxb4`. Your win chance dropped from 47% to 13%.
>
> A defender that can simply be traded off is not really a defender: Black swaps knights, and your recapture leaves the b4 pawn alone. After `d4` `e4` Black's pawn also attacks your knight on f3, and you are a pawn down. The engine preferred `Nc2`, which also defends b4 but can't be traded off the same way, keeping the game balanced.
>
> Lesson: When you defend a pawn with a piece, check whether your opponent can just trade that piece off and then take the pawn.


**engine_only** (passed: True)

> Knight jump to d5 drops the b4 pawn
>
> Black's knight on c6 was attacking your pawn on b4, and `Nd5` ignored that threat. After `Nxd5 exd5 Nxb4`, Black simply collects the pawn.
>
> You lose a pawn for nothing, and your new pawn on d5 is a weak target for the bishop on b7. Your win chance dropped from about even to around 13%. Retreating with `Nc2` would have guarded b4 and kept the game balanced.
>
> Lesson: Before starting your own plan, check what your opponent's last move attacks and defend it first.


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

> You grabbed the loose knight and kept control
>
> You played `Qxg4`, capturing Black's knight on g4 while your queen also defended the pawns on g2 and d4. This was the only move that kept your advantage, holding your win chance at 89%.
>
> After `Qxg4` Black's best is `Qxd4+`, but after `Qxd4` `Bxd4+` `Kh1` `Rae8` you finish up 2 pawns of material. If you had played `Nd5` instead, Black continues `Bxd4+` `Kh1` `Qh4` `h3` `Nf2+`, forking your king and queen, and your win chance drops to 10%. `Rf4` fails the same way: `Bxd4+` `Kh1` `Nf2+` `Rxf2` `Bxf2` leaves you down 3 pawns of material.
>
> Lesson: When an enemy piece is sitting in your camp ready to jump in with checks, look first for a move that simply captures it.


**engine_only** (passed: True)

> Grabbing the knight was the only good answer
>
> Black's knight jumped to g4 without protection, and you simply took it with `Qxg4`, winning a whole piece.
>
> Left alone, that knight could have hopped to e3 and forked your queen and rook, and with the bishop on b6 aiming at your king, things could get messy fast. By capturing it, you remove the danger and walk away a full piece ahead. Even after Black wins back the d4 pawn with `Qxd4+` and trades queens, you stay clearly winning.
>
> Lesson: When your opponent leaves a piece undefended near your king, check first whether you can simply take it, because that often solves the threat and wins material at once.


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

> Queen trade lets Black's rook hit your bishop
>
> You traded queens with `Qxd8`, and after the recapture `Rxd8` Black's rook lands on d8 and attacks your bishop on a8. In the engine's line, `Bc6` `Bc2` `Bf4` `Nxb2` follows, Black wins back the b2 pawn and material ends level.
>
> By capturing on d8 yourself, you let Black recapture with tempo on your stranded bishop. With `Bb7` first, the queens still come off with `Qxd1` `Rxd1`, but your bishop is already safe and the engine's line keeps you a pawn up. Your winning chances drop only slightly (55% to 51%), so this is still a good, playable move.
>
> Lesson: Before trading pieces, check which enemy piece recaptures and what it will attack once it lands there.


**engine_only** (passed: True)

> Queen trade keeps things level
>
> You traded queens with `Qxd8`, and Black recaptured with the rook. The engine slightly preferred `Bb7` first, getting your bishop on a8 out of danger before allowing the queen trade.
>
> Your bishop on a8 is deep in Black's camp and can get trapped or harassed, so the timing of its retreat matters. After `Qxd8 Rxd8`, Black's rook takes over the open d-file and the knight on c4 stays active, so your small edge fades to roughly equal. `Bb7` would have kept the bishop safer on the long diagonal while still allowing the queen trade.
>
> Lesson: When one of your pieces is stranded in enemy territory, consider rescuing it before simplifying with trades.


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
> Black's rook on c3 was sitting where your rook could take it, and you captured it with `Rxc3`, the engine's top choice. That swing turns being down 2 pawns of material into being up 3 pawns of material after Black's best reply.
>
> After `Rxc3`, the engine expects `Ne4` attacking your rook, and the line `Rb3 b5 Rxb5 Nxg3` still leaves you up 3 pawns of material with a 91% win chance. If you had played `Re5` instead, the line `Ne4 Rxd5 Nxg3 Rd7+ Kf8` leaves you down 2 pawns of material and your win chance drops to 9%. `Kd2` is also worse: after `Rxe3 Kxe3 Nh1` you lose pawns and end up down 3 pawns of material.
>
> Lesson: Before any other plan, always check whether an enemy piece can simply be captured for free, especially when your clock is low.


**engine_only** (passed: True)

> Recapture the rook and keep your winning edge
>
> After the queen trade and Black's knight grabbing your bishop on f2, you took back the rook on c3 with `Rxc3`. You now have a rook against Black's knight.
>
> The rook on c3 was hanging to your rook, so taking it restores the material balance in your favour: a rook is clearly stronger than a knight in an open endgame. The engine's line shows your rook next turning on Black's loose queenside pawns with `Rb3`, picking off weaknesses while staying active.
>
> Lesson: In trades and counter-captures, first collect the material that's on offer, then use your stronger piece to attack loose pawns.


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

> Playable bishop move, but striking at e5 was better
>
> You played `Bg4`, developing the bishop and pinning the knight on f3. It's a decent move, but it dropped your win chance from 51% to 42%.
>
> After `Bg4`, White can calmly play `c3` to defend the pawn on d4, then `Qb3`, which attacks your pawn on b7, so your bishop's absence from the queenside is felt. The engine preferred `f6` right away: after `exf6` `Nxf6` you get rid of White's advanced e5 pawn, develop your knight, and can follow with `e5`, keeping material level and the game even.
>
> Lesson: When your opponent has an advanced pawn cramping your position, consider challenging it with a pawn break before making other developing moves.


**engine_only** (passed: True)

> Pinning the knight, but slower than striking
>
> You played `Bg4`, pinning White's knight on f3 to the queen and adding pressure on the pawn on e5 indirectly, since that knight is its main defender.
>
> The pin is a natural developing move, but the engine preferred hitting White's centre at once with `f6`, opening lines for your pieces before White consolidates with `c3`. After `Bg4` White can answer with `c3` and `Qb3`, eyeing your loose pawn on b7 and the weakened light squares. The position stays balanced, though your chances dipped a little.
>
> Lesson: When your opponent has an overextended pawn centre, look to challenge it directly with pawn breaks before making quieter developing moves.


**ungrounded** (passed: False)

> Active pin that pressures White's center
>
> You developed your light-squared bishop to g4, pinning the knight on f3 to White's queen on d1. That knight is the main defender of White's pawns on d4 and e5.
>
> With the knight pinned, White's advanced center gets harder to hold, and your knight on c6 and bishop on g7 are already hitting d4. That is why you could follow up with `f6` and break open the center a few moves later. White's queen ended up exposed on d1, which you later punished with `Bxd1`.
>
> Lesson: When your opponent's center leans on one defender, pin or attack that defender to make the pawns hard to hold.

- illegal_move: `Bxd1` is not a legal move in any position of this moment. (played in the game, not counted as invented)
