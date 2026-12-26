# Game mechanics (iPhone app)

| Game | Input | Taps / drags on the sample board | Human time |
|---|---|---|---|
| Queens | tap once = X, twice = queen | 8 queens x 2 = 16 taps | 12 s |
| Tango | tap once = sun, twice = moon | 28 cells, 40 taps | 19 s |
| Mini Sudoku | tap cell, then tap digit on the keypad | 22 cells, 44 taps | ~36 s |
| Zip | one continuous drag | 1 drag, 16 corner points (27 on a 7x7 HARD board) | 18 s (7x7 HARD, 2026-12-11) |
| Patches | drag per rectangle, corner to opposite corner, from any corner | 6 drags | 6 s |
| Wend | drag per word, first letter to last | 5 drags | 15 s |
| Sumbreak | swipe a tile onto its neighbour; result lands where the swipe ends | 8 swipes (3x3), 15 (4x4), 24 (5x5) | 41 s (4x4, 2026-12-11) |
| Crossclimb | type words on the keyboard, drag rows to reorder | - | 28 s |
| Pinpoint | type a guess on the keyboard | - | - |

## Open questions
- Queens: how fast can a double tap be and still give a queen? Partly answered 2026-12-14: in a
  60 fps recording the X appears on the first tap and the queen 6 frames (0.10 s) later on the
  second, so 0.10 s works. The lower limit is still unknown; plan to spend one daily game
  deliberately tuning tap timing.
  2026-12-16: 8 queens, X to crown 0.067-0.10 s apart; 0.067 s (4 frames) worked. One double tap
  failed: the X appeared and vanished 0.08 s later with no crown; the retry 0.6 s later worked.
  Cause unknown. A machine should look at the cell after each double tap and retry if needed.
- Sumbreak: does one continuous drag through several tiles do several merges (1 -> 1 -> 2 in one
  stroke), or does each merge need its own swipe? On the real boards 3 to 10 of the 8-15 swipes start
  exactly where the previous one ended, so if strokes can continue, those become one movement.
  Also: how soon after one swipe is the next accepted (a merge animates for ~0.15-0.2 s)?
  2026-12-16: a swipe that began 0.12 s after the previous merge's animation ended (0.32 s after
  that swipe began) counted. 2026-12-17: 0.03 s after it ended (0.23 s after) counted too, on other tiles. Whether those two were one stroke can't be seen: screen recordings
  don't show touches. Needs a deliberate try on the phone.
  2026-12-25: three merges in a row, each starting from the tile that had just landed, began 0.30 and
  0.29 s apart; another such pair about 0.25 s apart. So a chain on one tile counts at that speed too.

## Answered
- Mini Sudoku (2026-12-11): cell first, then the digit. A digit cannot be picked first and
  then put in several cells, so it stays 2 taps per empty cell (44 on the sample), with a hop
  between the board and the keypad every time.
- Patches (2026-12-11): a drag can start anywhere; what counts is the finished rectangle, which
  must cover its clue cell and match the clue's shape and size. So each rectangle can be dragged
  from whichever corner is closest, and the rectangles can be done in any order.
- Sumbreak (2026-12-11): a swipe; the result lands at the end of the swipe
  (1 -> 1 leaves _ 2, 1 <- 1 leaves 2 _). Same for wildcards.

- Sumbreak, from the 2026-12-11 recording:
  - the daily board was 4x4, numbers only (1, 2, 4, 8, 16), adding up to 64
  - a merge animates for about 0.15-0.2 s; two swipes about 0.35 s apart both counted
  - Undo is a button below the board and can be pressed several times in a row
  - Reset asks for confirmation in a dialog; the timer seemed to pause while it was open (~1 s)
  - after ~7 s without a move a "Want some inspiration? Use a hint" banner appears
  - the winning merge is covered by the end animation (the last tile grows in the middle)

- Zip, from the 2026-12-11 recording:
  - dragging back along the line erases it cell by cell; that is how the player backtracks
  - the line turns blue when solved, then a results screen follows
  - after the daily game a "bonus" Zip may be offered (some numbers hidden); not part of the daily, ignored
- Wend:
  - the app shows how many words there are and how long each one is (read from the screen and used by the solver)
  - each correct word is confirmed as soon as it is traced, so a wrong word shows up at once;
    plan: if a traced word is not confirmed, switch to the next-best way of covering the board

## Seen in the 2026-12-13 recordings
- Human times that day: Sumbreak 11 s, Patches 18 s (top 1%), Zip 20 s (8x8 HARD), Wend 63 s,
  Mini Sudoku 94 s (top 50%).
- Sumbreak: about 2.3 s of looking before the first swipe, then 15 swipes in about 9 s (~0.6 s each).
- Wend: the first word (PREFIX, the one with the X) came after ~20 s. QUOTA was traced next: a real
  word on the board but not in the answer, and 5 letters long while the slots were 6-10, so the length
  hint alone rules it out. It got no confirmation and was erased ~12 s later.
- Patches: built from the edges inwards (bottom rows, right column, top row, left column, middle last);
  one rectangle (the orange 6) was redrawn twice, about 4 s.
- Mini Sudoku: notes (pencil marks) used throughout. A digit that repeats in a row, column or box is
  hatched red at once, so a wrong digit is visible immediately; that happened 3 times, twice in the
  last 10 s while trying values in the final cells. The puzzle has a name next to its number
  ("#489 Even+ Odd+ (Hard)"); no extra rule was visible.

## Crossclimb and Pinpoint, from the 2026-12-13 recording (parked games; data in `puzzles/parked/`)
- Crossclimb #957, 0:31 (no mistakes, top 5%, average 1:29). Ladder POWER-LOWER-LOSER-LASER-LAGER-WAGER-WATER.
  - The 5 middle rows can be filled in any order: tap a row, its clue shows above the keyboard.
  - Rows are reordered by dragging the handles at their sides.
  - Once the middle 5 are right and in ladder order, a "Middle rows complete!" banner appears and the top and
    bottom rows unlock with one shared clue (a two-word phrase; "the first word may be at the bottom").
  - Reveal row and Hint cost no time (the player's experience), so the player presses both at once at the start.
    LASER came from Reveal row: the whole word appears in one frame, 0.5 s after the board loads.
  - Hint fills in one letter of the selected row (here the first: L of LOSER, L of LOWER, P of POWER).
  - Both buttons then recharge, shown as a grey bar filling the button: Reveal row ~30 s (pressed at 3 s,
    ready again at 33 s), Hint ~9 s (pressed at 3.5 s, 21 s and 31.5 s; ready again ~9 s after each).
  - For a solver: one free word at the start shrinks its neighbours a lot (8 common words are one letter away
    from LASER, LAGER and LOSER among them), and a free letter every ~9 s narrows a row further.
  - The player skipped the golf clue (LOWER) at 6 s and came back to it at 21 s; it was the last middle word.
    Top + bottom took ~4 s once unlocked.
- Pinpoint #957: clues Furniture, Eight, Advice, Music, Cake (it's very easy to do); answer "words that follow
  'piece of'". Each wrong guess reveals the next clue (counter "1 of 5"); wrong guesses stay on screen struck
  through. Solved with all 5 clues (average 3). Scored by clues used, not by time.

## Seen on 2026-12-14 (screenshots and two recordings)
- Human times: Sumbreak 7 s, Wend 7 s (top 1%), Zip 6 s (top 10%), Patches 9 s (top 25%),
  Mini Sudoku 35 s (#490 "Inside Job": all givens in the middle 4x4, outer ring empty), Crossclimb 31 s (top 5%).
- Bonus Zip: after the daily Zip a "Congrats! You've unlocked a bonus Zip puzzle" card offers one more
  board, marked "Bonus Puzzle" next to the timer (here 7x7 with 14 walls, solved by the player in 0:14).
  After it: "Keep playing to unlock more special edition puzzles". Data in `puzzles/zip_06.json`.
- After sharing a result, LinkedIn shows a "Sending 2 messages. View messages" banner across the top of
  the next game for a few seconds. It hides the game's title, so game detection falls back to reading
  the whole screen (see notes/solvers.md).
- Crossclimb #958: ladder FLOW-GLOW-GROW-CROW-CROP-DROP-DRIP (4 letters). GROW came from Reveal row at
  the start again. Top + bottom clue: two verbs for how water leaves a faucet, one slow, one fast.
  Data in `puzzles/parked/crossclimb_03.json`.
- Tango #798: 12 s, no mistakes and no hints, top 1% (average 0:28).
- Queens #958 (7x7): 5 s, no mistakes and no hints, top 1% (average 0:26).
  - First ~1.5 s: a swipe down one column marks a line of X's in one move.
  - Then the 7 queens, one about every 0.45 s, smallest regions first: green (2 cells), red, yellow,
    blue, grey, and the two big regions (purple, orange) last.
  - X's appear by themselves around each new queen (its row, column, region and neighbours): an
    automatic-X setting is on, so the player never taps those.
  - Each queen is two taps 0.10 s apart (see Open questions).

## Seen on 2026-12-15 (screenshots and one recording)
- Human times: Wend 11 s, Patches 5 s, Zip 7 s, Crossclimb 50 s (top 25%, average 1:39),
  Tango 17 s and Queens 9 s (both no mistakes and no hints). No finished screens for Sumbreak (3x3,
  total 16) or Mini Sudoku (#491 "Square Up").
- Crossclimb #959: ladder LEAN-BEAN-BEAR-SEAR-SEAM-SLAM-SLIM. The middle five were in order by 0:35;
  the top and bottom took the last 15 s. Top + bottom clue: two words for someone who is thin.
  Data in `puzzles/parked/crossclimb_04.json`.
- Pinpoint #959: solved in 1 guess, "Shades of blue" from the first clue (Azure) alone. After a right
  guess the game turns over the remaining clues one by one (Midnight, Ultramarine, Sapphire, ...).
- Tango #799: 17 s, top 1% (average 0:47). Only one sign on the board (a single x).
- Queens #959 (8x8): 9 s (average 0:40).
  - First ~1 s: one swipe along row 3 marks five X's (the orange region lies wholly in that row).
  - Then three small regions 0.5 s apart: grey, orange, red.
  - Then a 3.5 s pause with no taps: the only long think of the game.
  - Then the other five 0.5 s apart: blue, tan, purple, yellow, green.
  - So over a third of the 9 s went on one pause to think; the solver needs under 1 ms.

## Seen on 2026-12-16 (six screenshots and three recordings: all nine games)
- Sumbreak #29 (3x3): 9 s, top 25% (average 0:23). First board with a x4 wildcard (a purple star).
  The x4 has to land on a 4: total without it is 20, and 20 + 3v = 32 only for v = 4.
  - 8 swipes, rebuilt from the recording with `video/sumbreak_moves.py`. Swipes start at 2.18, 2.90,
    3.22, 5.67, 7.70, 8.28, 8.63 s; the last merge at 9.12 s.
  - Two pauses to think, about 2 s each (3.4 -> 5.7 and 5.8 -> 7.7 s); the rest is motion.
  - A merge animates 0.13-0.20 s. Quickest pair: (0,0)->(1,0) then (1,0)->(1,1), starts 0.32 s apart.
  - The player's pointer path between swipes: 5.7 cell widths, 2 of 7 swipes start where the last
    ended. MML's order: 2.2 cell widths, 6 of 7 chained.
- Wend #191: 43 s (average 1:04). COCOON, DONOR, LOGO, ROOFTOP; 5x5 with 3 blocked squares.
- Patches #274: 7 s (average 0:18). First 7x7 board, 10 shapes, one of them 16 cells (4x4).
- The Wend and Patches boards were read from recording frames (588x1280), not screenshots.
- Zip (7x7, 14 numbers, no walls): screenshot only, no time. One answer; MML draws it in one drag.
- Mini Sudoku #492 "Slow Rise": 1:13 (average 1:32). The player used Notes. Finished board = solver.
- Crossclimb #960: 32 s, top 5% (average 1:12). Ladder SORE-PORE-PURE-CURE-CURL-HURL-HURT; top +
  bottom clue: two words that mean "feeling pain". Data in `puzzles/parked/crossclimb_05.json`.
- Pinpoint #960: 1 guess after the first clue (Dune). The guess typed was "sand movie theater desert"
  and it was accepted as "Things found in a desert". So a guess can hold several candidate words and
  one right word is enough. For a machine: put the likely categories in one guess.
- Tango #800: 43 s with no hints but not "no mistakes" (average 1:03). Finished board = solver.
- Queens #960 (8x8): 8 s, no mistakes, top 1% (average 0:50). Finished board = solver. Timeline:
  - Board in at 0 s; first touch 2.0 s later (reading the board).
  - Two quick drags of X's: up the rightmost column (6 cells in 0.15 s), then down the next one
    (4 cells in 0.10 s).
  - Then the 8 queens, 0.4-1.2 s apart: red, green, orange, blue, purple, grey, yellow, tan. The X's
    around each queen come by themselves (automatic X's are on).
  - Last crown 8.9 s after the board appeared. MML: 16 taps, no thinking time.

## Seen on 2026-12-17 to 2026-12-21 (15 screenshots and one recording)
- 2026-12-17, from the recording:
  - Sumbreak #30 (4x4, two x4, total 64): 0:19, average 0:36. Two false starts, each ended with a
    reset, took 10.6 s; the attempt that worked took 7 s for its 11 swipes.
    - Swipe starts in that attempt: 12.0, 12.48, 13.10, 13.57, 15.80, 16.37, 17.37, 17.60, 17.93, 18.67,
      19.07 s. Closest pair that both counted: 0.23 s apart (17.37 and 17.60, on different tiles).
      The second began 0.03 s after the first merge's animation ended. Before this: 0.32 s.
    - Pointer path between swipes: 7.2 cells; MML's plan: 4.8.
  - Wend #192: 0:21 (average 1:04). Patches #275 (8x8, 18 shapes): 0:20 (average 0:44). Zip #640: 0:04,
    top 1% (average 0:16), about 3.5 s of drawing for 36 cells. Mini Sudoku #493: 1:03 (average 2:12).
    All four finished boards = solver.
- 2026-12-19: Patches with a "Difficulty HARD" label over the board (first seen): 8x8, 14 shapes, 12 of
  them "any" and only one a fixed square. One answer.
- 2026-12-20: Sumbreak with four wildcards (two x2, two x4) and a 128: total 256, the biggest so far.
- 2026-12-21: Sumbreak, Wend, Mini Sudoku #497, Patches, Zip, Tango, Queens: screenshots only.
- Things that can cover a board: the volume slider (left edge, after the volume button), a notification
  or LinkedIn's own banner (title and clock), the small screenshot preview (bottom left).
- A full 4x4 of equal Sumbreak tiles can only end on one of the four centre cells (checked by trying
  every way to split it).

## Seen on 2026-12-22 (seven screenshots, no recording)
- Sumbreak (one empty square, total 32), Wend, Patches (6x6), Zip (6x6), Mini Sudoku #498 "Sums of 22",
  Tango, Queens (7x7, under the "Sending 2 messages" banner). No finished screens, no times.

## Seen on 2026-12-23 (12 screenshots and one recording)
- Sumbreak: first board with 3 columns x 4 rows (total 32). The gaps are bigger, so it reaches 69% of the
  screen height; 4x4 boards end above 58%. Start screenshot only.
- Zip bonus puzzle (first seen), 0:11. Offered as "Congrats! You've unlocked a bonus Zip puzzle" on the
  result page, under the win streak. 6x6, ten dots, four of them hidden behind a "?".
  - Its instructions sit above the board: "Some numbers are hidden - follow the correct path to reveal them".
  - A "?" turns into its number only when the line reaches it at the right moment. When the player came
    to a hidden dot too early it stayed "?", and the line could still go on. So a "?" that opens means the
    order is right so far.
  - The dot spins as it opens; the player kept drawing through that. No wait needed.
  - One answer, without knowing the hidden numbers. MML can draw it in one drag.
- Wend #198: 0:47 (average 1:12). Patches #281: 0:07, top 5% (average 0:36). Zip #646: 0:05, top 1%
  (average 0:14). Mini Sudoku #499: 0:53, top 10% (average 1:47). Tango #807: 0:20, no mistakes, top 5%
  (average 0:56). Queens #967: 0:10. Every finished board = solver.
- Crossclimb #967: 1:00, top 50% (average 1:17). About 20 s went on one word (DARN) and 16 s on the last
  (LAWN). Data in `puzzles/parked/crossclimb_06.json`.
- Pinpoint #967: 3 guesses (average 3): Pan, Nike, Demeter. Both wrong guesses followed the everyday
  meaning of the clue. Data in `puzzles/parked/pinpoint_04.json`.

## Seen on 2026-12-25 and 2026-12-26 (five screenshots and three recordings, 296x640)
- Sumbreak #38 (25 December): the first 5x5, 25 numbers, no wildcards, total 256. 0:18 (average 1:02),
  no undo, 24 swipes.
- Sumbreak, 26 December: 3 columns x 4 rows. The first '+2' wildcards (three), the first 3s, and the
  first total that is not a power of two (26). 0:35 with one reset.
  - It has to end on a wildcard: in all 3,024 winning orders the three '+2' go on a 1, on a 4 and last
    on the 24. On the six earlier boards with wildcards the last swipe had to be two equal numbers.
  - The player got stuck once with two 12s that did not touch and a '+2' between them; four undos.
  - Swiping a 3 onto a 2 shows "Numbers must be identical" and a "≠"; the board stays as it was.
- Sumbreak circles: every time a number doubles, its circle grows by the same step. Diameter in % of
  the screen width:
  - 3 columns: 11.0 for a 1, +2.3 per doubling. 4 columns: 8.9 and +1.6. 5 columns: 8.8 and about +1.
  - A 3 is on the same line, between 2 and 4 (14.7 with 3 columns).
  - Wildcards all have one size (15.2 with 3 columns, 11.8 with 4) and one colour, purple.
- Zip bonus puzzle, 25 December: 7x7, 17 numbers, 8 of them hidden. One answer. 0:09.
- Queens #969, 25 December: the regions draw a Christmas tree.
- Mini Sudoku: a wrong digit shows "This cell is incorrect".
- Times (average that day):
  - 25 December: Wend #200 0:23 (1:03), Patches #283 0:15 (0:46), Zip #648 0:19 (0:46), Mini Sudoku #501
    1:57 (1:49), Tango #809 0:35 (1:32), Queens #969 0:18 (1:29), Crossclimb #969 0:37 (1:22).
  - 26 December: Patches #284 0:36 (1:00), Zip #649 0:58 (1:09), Mini Sudoku #502 1:51 (2:51), Tango #810
    0:38 (1:07), Queens #970 0:35 (1:36), Crossclimb #970 0:38 (1:49).
  - Pinpoint #969 and #970: not solved, all five clues shown. Data for both days' Crossclimb and Pinpoint
    in `puzzles/parked/`.
- 12 of these 15 boards have a finished screen, and all 12 = solver. Wend #201 has none; both Sumbreak
  answers were replayed to one tile.

## Win signals
- Queens: crowns turn gold; Reset / Undo / Hint grey out.
- Tango: pieces glow; Reset greys out.
- Wend / Patches / Mini Sudoku: Undo and Hint grey out.
