# Solvers

Own solvers live in `solvers/` (plus `queens/`). Check them all with
`.venv/bin/python check_solvers.py`.

## Status (2026-12-10, M2 MacBook Pro, Python 3.11)

| Game | Ours | Method | Sample board | Time |
|---|---|---|---|---|
| Queens | `queens/solver.py` | row-by-row search + fastest tap order | 8x8, unique | 0.2 ms |
| Tango | `solvers/tango.py` | cell-by-cell search with rule checks | 6x6, unique | 0.3 ms |
| Mini Sudoku | `solvers/minisudoku.py` | most-constrained-cell-first search | 6x6, unique | 0.1 ms |
| Zip | `solvers/zip_path.py` (+ `zip_human.py` rules first) | path search, connectivity + dead-end cuts | 7x7, unique | 7 ms |
| Patches | `solvers/patches.py` | candidate rectangles + exact cover | 6x6, unique | 0.3 ms |
| Sumbreak | `solvers/sumbreak.py` | pairing level by level (search kept for - and / wildcards), then shortest pointer route | 3x3 to 10x10 | 2-40 ms (real) |
| Wend | `solvers/wend.py` | trie walk + exact cover, ranked by word frequency | 5x5 (2 covers, best one correct) | 9 ms |
| Crossclimb | - | needs a language model for the clues | | |
| Pinpoint | - | needs a language model | | |

### Tango, human-style (`solvers/tango_human.py`, `explain_tango.py`)
Player's own rules first (tier 1), then line logic (tier 2), then "try it" (tier 3), search last.
Each piece is logged with the rule that placed it. tango_01: solved by tier 1 alone, 19 steps, 0.4 ms.

`experiments/tango_rules.py`, 300 + 300 generated puzzles (2026-12-11):

| | tier 1 alone | + line logic | + try it | guessing |
|---|---|---|---|---|
| generous (8.5 givens + 14 signs) | 79% | 16% | 5% | 0% |
| minimal (4.1 givens + 5.7 signs) | 13% | 51% | 37% | 0% |

### Sumbreak, real 4x4 board (2026-12-11, `puzzles/sumbreak_02.json`)
From a screen recording; every move rebuilt with `video/sumbreak_moves.py`.

- 20 legal first swipes, only 5 keep the board winnable. Of 30,820 reachable positions, 200 are winnable.
- 756,756 winning swipe orders, but all follow ONE plan (`experiments/sumbreak_plans.py`): the board
  splits into two connected halves of 32, each into connected 16s, and so on down to 5 starting pairs.
  For each starting pair only one swipe direction works (the result must land next to its next partner).
- The player's first swipe (8 onto 8, bottom right) was already a dead end; 6 more moves and an Undo
  later, Reset at 0:24. After the reset: no wrong move except one direction trap (16 landing at the
  wrong end), undone after 3.7 s. Finished in 0:41.
- Rule this suggests: work down from the total. Last tile = sum of the board, so first find the two
  connected halves with equal sums, then halve again. Two equal neighbours are only a real pair if
  they sit in the same group.

### Sumbreak, the counting + halves + direction method (2026-12-12, `experiments/sumbreak_method.py`)
Players pick one swipe at a time and never undo. Finish rates, 200 generated boards per kind
(always solvable, built backwards from one tile); real boards played 20 times each:

| Player | 3x3 | 4x4 | 4x4, holes + two x2 | real 01 | real 02 | real 03 |
|---|---|---|---|---|---|---|
| local rules (island, chain, edge, small) | 56% | 26% | 19% | 30% | 0% | 0% |
| + count | 66% | 26% | 35% | 40% | 0% | 10% |
| + count + halves, 1 level | 74% | 36% | 42% | 100% | 0% | 45% |
| + count + halves, 2 levels | 88% | 44% | 53% | 100% | 0% | 60% |
| + count + halves, all levels, no landing | 94% | 74% | 74% | 100% | 0% | 100% |
| + count + halves, all levels + landing | **100%** | **100%** | **100%** | 100% | 100% | 100% |

- Count: the final tile is the smallest power of 2 above the total that the x2s can reach; the gap is
  a sum of one power of 2 per x2 (59 -> 64: 5 = 4 + 1; 112 with two x2 -> 128: 16 = 8 + 8, not 16 then 128).
  A x2 only doubles a value from that sum. First version (lowest 1-bit of the total, one x2 at a time)
  missed the 8 + 8 case and failed 7% of two-x2 boards.
- A x2 that doubles v acts exactly like a tile worth v (v + v = 2v), so halves work unchanged once the
  count has fixed v; only two wildcards may never merge with each other.
- Halves with landing cells is a complete method: a full halving whose last tiles touch at every level can
  always be played out (finish one half, then the other, merge). No board needed Undo.
- Landing (direction) matters: without it, 74% on 4x4, and 0% on the real 2026-12-11 board, which has one
  plan and one working direction per pair.
- The count never blocked a needed move on these boards (with or without it: 100%).
- Cost: 3-15 ms per board in Python, the same range as the search solver.
- Not covered: +N / -N / divide wildcards (not seen on a real board yet), boards larger than 4x4.

### Sumbreak, real board #26 (2026-12-13, `puzzles/sumbreak_04.json`)
Board: 1 1 1 1 / 2 x2 64 2 / 4 4 x2 2 / 2 2 1 1. Numbers add up to 88, two x2: count gives 128 with the
gap 40 = 32 + 8, so one x2 doubles an 8 and the other a 32. Halves: 128 = the 64 tile + the rest
(24 + 40 = 64); 64 = 32 x2; 32 = 16 (left seven tiles) + 16 (right six tiles, which add up to 8, x2).

- Solved by the player in 0:11 with no mistakes and no hints, in exactly that plan: left block to 16, right
  block to 8, x2 on the 8, 16 + 16, x2 on the 32, 64 + 64. All 15 swipes were winning moves.
- Trap density: at the first swipe only 4 of the 30 legal swipes keep the board winnable; at every
  later step all but 1 to 4 of them lose. 20,000 games of random legal swipes: none finished.
- Players without Undo, 40 games each: local rules, + count, + halves 1 or 2 levels: 0%;
  halves at all levels (with or without landing, with or without count): 100%, 5-9 ms per game.
- The search solver needs 145 ms here (27 ms on the 2026-12-11 board), the slowest board so far.

### Sumbreak, pairing solver (2026-12-16)
The old search stalled on bigger boards. Generated boards (built backwards, so always solvable), over 5 s
counted as a failure:

| Board | search (old) | halving (tried) | pairing (now) |
|---|---|---|---|
| 5x5, no holes | 25/30 solved, up to 2.9 s | 30/30, up to 0.9 s | 30/30, under 1 ms |
| 6x6, 2 holes | 14/30 | 10/30 | 30/30, up to 4 ms |
| 6x6, 3 holes, two x2 | 10/30 | 16/30 | 30/30, up to 2 ms |
| 8x8 / 10x10, holes and x2s | - | - | 20/20 and 10/10, up to 70 ms |

- Pairing is the player's count-and-pair method made exact. The smallest number on the board can only
  merge with an equal number or a wildcard, and tiles that do not touch now never will, so every
  smallest tile must pair with a touching partner now; then the next smallest. Where each merged tile
  lands is left open (a group keeps the cells its last tile could be on) and fixed at the end. Search
  only branches on which tiles pair, not on swipe order or direction, which is why it scales.
- Halving (cut the board into two connected halves of equal value, again and again) is complete too but
  enumerates too many halves on 6x6; dropped.
- Swipe order: a merge tree allows many orders. The swipes now come in the order that moves the pointer
  least: finish the receiving group, then the moving group, whose last swipe ends exactly where the
  joining swipe starts (or the nearest ready swipe, whichever is shorter). On the six real boards the
  pointer travel between swipes went from 83 to 39 cell widths; 3 to 10 swipes per board now start
  where the previous one ended.
- The check now replays every swipe under the rules (legal, touching, one tile left) instead of only
  checking that an answer exists. Real boards: 0.1 ms each (sumbreak_04 was 147 ms).
- Open: does the game accept one continuous drag through several merges? If so, a chain of swipes that
  start where the last ended could be a single stroke.

### Zip, human-style (`solvers/zip_human.py`, `explain_zip.py`, 2026-12-11)
The line is seen as links between cells. Tier 1 rules: cell full, corner rule (a cell with only as
many open sides as links it needs uses them all), no loop, number order, pocket rule (a group of
cells with one or two doors). Tier 2: try it. Last: search, with every closed side as a wall.
The corner rule is the pocket rule for a pocket of one cell.

| Board | Solved by | Links drawn by the corner rule | Time (plain search) |
|---|---|---|---|
| zip_02 (7x7 HARD) | rules alone, 19 steps | 48 of 48 | 1.3 ms (11.5 ms) |
| zip_01 (7x7) | rules + 1 try | 48 of 48 | 4.6 ms (3.0 ms) |

`experiments/zip_rules.py`, 30 + 30 generated 7x7 puzzles with every unneeded number removed
(about 9-11 numbers, like the real ones; probably harder than LinkedIn's, which are made for people):

| | rules alone | + try it | search | tries per board |
|---|---|---|---|---|
| with walls (avg 3.6) | 17% | 77% | 7% | 6.3 (6.4 without pocket rule) |
| no walls | 3% | 83% | 13% | 7.7 (7.8 without pocket rule) |

- The corner rule draws about 90% of all links; the pocket rule almost never fires (11 sides in
  60 boards). Bigger pockets with only two doors are rare; one-cell pockets are the corner rule.
- Speed: rules, then search (no try it) beats plain search: avg 13 vs 36 ms, slowest 41 vs 273 ms
  (with walls); avg 35 vs 57 ms, slowest 206 vs 340 ms (no walls). `play.py` now uses it.
  "Try it" is slow in Python (median 115-315 ms) and is only for explaining.

### Zip, real 7x7 HARD board (2026-12-11, `puzzles/zip_02.json`)
From a screen recording. Reader and solver both correct; unique path, solved in 16 ms, one drag
through 27 corners (48 steps, roughly 46 cm of line drawn on the phone).

The player's 18 s, from the video:
- four attempts; the first started about 1.5 s in
- attempts 1 and 3: 2 -> 3 in a straight line. That leaves the two cells above that line, closed
  in by the walls, unreachable. The path has to wiggle up through them.
- attempt 2: wiggle right, but 3 -> 4 along the bottom row. That strands the bottom-right corner,
  whose only neighbours are 5 and the bottom row, so the bottom row belongs to the 4 -> 5 stretch.
- attempt 4: careful 1 -> 3 (about 2.5 s for 9 cells), then the remaining 40 cells in about 3 s
  (around 14 cells, roughly 13 cm, per second).
- Rules this suggests: (1) a corner cell with two free neighbours must be passed straight through,
  between those two; (2) a pocket behind walls must be entered on the way between the numbers it
  touches.
- Caution for future analysis: which cells are covered is not enough to judge an attempt; the order
  matters (attempt 2 covered exactly the right cells in the wrong order).

Wend needs the word list: `scripts/fetch_wordlist.sh` (not stored in the repo).

## Screen readers (2026-12-11)

`play.py <screenshot>`: detects the game from its title, reads the board, solves it and writes the
moves (taps / drags in iPhone points) to `out/<name>_plan.json` plus a picture `out/<name>_plan.png`.
`check_readers.py` compares every reader with the hand-typed puzzles (Queens included since 2026-12-13, through a wrapper around its own reader).

- Text (digits, letters) is read with Apple's Vision framework via `bin/ocr` (build: `scripts/build_ocr.sh`).
  Scattered single characters are read badly, so each cell's ink is cropped tight and set side by
  side like a typed word; results are mapped back by order (a separator letter splits multi-digit cells).
- Colours/shapes without text recognition: Tango pieces (hue), Tango signs (dark centre = x),
  Patches shapes (aspect + how full the box is), Wend walls (grey cells), Zip dots and walls.
- Timing on the M2: game detection ~260 ms (one recognition call), board reading 5 ms (Tango) to ~300 ms
  (games that need text). Next speed step: recognise digits/letters by template instead of Vision.
- 2026-12-13: 19 boards, all pass (8 game days of screenshots plus one frame cut from a screen recording,
  884x1920, which the Mini Sudoku reader handled unchanged and where it skipped a digit the player had
  already typed). Two fixes that day: Wend boards with a thick frame (the last grid line was 8 px off,
  so the grid size was not found) and Wend word-length rows (grouped by gaps, not by rounding).
- 2026-12-14: 31 boards, all pass. Two fixes that day:
  - Zip digits are now read inside the black circle itself. The circle has a fixed size on screen
    (about 8% of the screen width), so on a 6x6 board a crop sized by the cell reached past the circle
    and 10, 9, 7 and 3 were misread. The circle is the biggest dark blob holding the cell centre, so
    wall bars next to it (the bonus board boxes two dots in) are left out.
  - When the title is hidden (LinkedIn's banner after sharing), game detection reads the whole screen
    and looks for a game's own "How to play" lines ("connect the dots" = Zip) or its name. Costs ~400 ms
    more, only in that case.
- 2026-12-15: 38 boards, all pass with no code changes: a 3x3 Sumbreak, an 8x8 Queens, a Tango with a
  single sign, a 6-wall Zip, and a Patches board with square and wide shapes without numbers.
- 2026-12-16: 45 boards, all pass (Wend and the first 7x7 Patches read from 588x1280 recording
  frames). Fixes that day:
  - Zip, 14 numbers: the text reader dropped one separator (between "3" and "10"), so the count was
    off by one and every number came back unread. When the count is off, `ocr_slots` now reads the
    two halves again on their own (and halves again if needed). Costs ~0.6 s extra, only then.
  Then three fixes from the first x4 wildcard:
  - The text reader returned the x4 as "х4" with the Cyrillic letter х, which looks the same. The
    tile was marked unreadable and the solver crashed. Look-alike signs (Cyrillic х/Х, Greek χ, ✕, *)
    now map to x, in one function `sumbreak_value` that the screen reader and the video tool share.
  - An unreadable tile now gives "board misread" instead of a crash.
  - `video/sumbreak_moves.py` treated every wildcard as an unreadable tile, so it found no swipes on a
    board that had one. Only tiles marked "?" count as unreadable now.
- 2026-12-22: 60 boards (61 screenshots), all pass; 15 new ones from 2026-12-17 to 2026-12-21. Fixes:
  - Patches: a pale grey-brown clue (colour strength 28-54 of 255) fell under the cut-off of 60 and was
    missed, so the board had no answer. The cut-off is now 15; empty cells measure 0.
  - Patches: a square clue with a number was read as "any", because the white digit counted as a notch.
    The outline is filled in before it is measured.
  - The volume slider touching the board made it look wider than it is ("grid size not found"). The board
    is always square and centred, so the side further from the screen edge is taken as the real one.
  - A notification over the title: only a line that is exactly the game's name and centred counts as a
    title now, so a message that mentions another game is not taken for it. Without a title, the
    game is told from what is under the board; Wend by its word slots, Sumbreak by its tiles.
    `experiments/title_banner.py` covers the title of every sample with a wrong game: 60/60 right.
  - Sumbreak: a shortest-path search looked for a shorter pointer route over all ways to win, not only
    the first merge tree. Shorter on 2 of 11 real boards. Replaced later that day, see the next point.
  - Both check scripts take name filters, so parts can run side by side.
- 2026-12-22, later: that day's seven boards, all read and solved on the first run (67 boards, 68
  screenshots). The Queens title was under LinkedIn's banner; the board alone was enough.
  - Sumbreak: `shortest` is now a beam search. All answers have the same number of swipes, so it goes
    swipe by swipe and keeps the 20 boards reached with the least travel that can still be won. The
    old search stopped after 150 boards, mostly before it had finished a single route.
    - Real boards: the shortest route on 11 of 12 (checked by searching every order). Shorter than one
      merge tree on 5: sumbreak_01 4.8 -> 2.2, _04 6.7 -> 5.7, _07 2.2 -> 2.0, _09 10.8 -> 9.7,
      _12 7.7 -> 7.1 cells. Still 0.2 too long on sumbreak_02.
    - 120 random boards: 1.3 cells above the shortest with the old search, 0.1 with this one.
    - Cost: about 15 ms, worst 45, against about 10 before. `keep=40` is exact on all 12 in about 20 ms, worst 60.

- 2026-12-23: eight more boards (75 boards, 76 screenshots). Three failed at first:
  - Sumbreak 3x4: the reader stopped at 58% of the screen height and lost the bottom row. Now 72%.
  - Queens 8x8: the frame was measured along one row of pixels in the middle of the board. With a thick
    region border on that row the frame looked 122 px wide. Now the whole height counts (median).
  - Zip bonus puzzle: hidden numbers are read as "?". `zip_path` lets the line onto a "?" only when the next
    number is not shown anywhere; the rule solver treats it the same way. If the last number is hidden,
    the line may end on any "?".
    - Tested by hiding random numbers on the known boards, 120 times: 97 still had one answer, all right.
    - `play.py` refuses a board where the hidden numbers leave more than one answer.
    - A number the reader cannot make out is now also passed on as "?", so one bad digit no longer has
      to lose the board.
  - Without a title the bonus puzzle is told by its dots, since its instructions are above the board.
  - Sumbreak route on the new board: 6.2 cells, the shortest possible (7.1 with one merge tree).
- 2026-12-26: 15 more boards, from 25 and 26 December (90 boards, 91 screenshots). The five screenshots
  were read and solved on the first run. Frames of small recordings (296 pixels wide) were not: of 57,
  15 were right, 27 refused, and 15 were read wrong without any warning. Fixes:
  - `play.py` only plays a board that has exactly one answer (`answer`). A misread board nearly always
    has none, or several. Only Sumbreak and Wend may have more. For Zip this needed `zip_human.answers`,
    which costs about 3 ms, 26 at most.
  - The board's outline ran on into the buttons below it. `inside_frame_line` looks for the frame line
    itself, from the outside. Boxes now differ by at most 0.7% between picture sizes.
  - Tango: an '=' was read as 'x', because its gap was looked for at a fixed grey level. Now it is
    compared with the sign's own darkest pixel.
  - Zip walls, Queens lines, Patches shapes and size numbers: distances and cut-offs follow the size and
    colours of the picture, not fixed pixel counts and grey levels.
  - Wend: the word slots always sit at the same place below the board, so those places are looked at.
  - Text less than 24 pixels tall is enlarged before the ink is cut out. An "A" counts as a 4.
  - `experiments/title_banner.py`: 90/90 right.
  - Now all 57 frames are right. `experiments/small_pictures.py` shrinks every sample:
    588 pixels wide 76/76 right, 444 80/80, 296 78/80 with 2 refused, none wrong. (Before, on the first 75
    boards: 52 right and 8 wrong at 444, 24 right and 11 wrong at 296.)
  - Sumbreak has many ways to win, so counting answers does not protect it. `check_by_size` reads each
    number a second time from the size of its circle (rule in `game_mechanics.md`), in about 1.5 ms.
    `experiments/sumbreak_sizes.py` misreads one number on purpose, 340 times: without the check 337
    are refused and 3 played wrong; with it 271 are put right, 68 refused, 1 played wrong (a '+2' read
    as '+7': wildcards all have one size).
  - Sumbreak: `solve` stops when `pairing` finds no answer; it used to go on with the full search. On
    the 5x5 board with one number misread, that was still running after 6 s in 18 of 58 cases; pairing
    needs less than 1 ms. Pairing against trying every swipe, on 126,175 random boards (2x2 to 3x4,
    numbers, xN, +N): the same verdict every time.
  - Sumbreak routes: 26 December 6.06 cells, the shortest possible. 25 December (5x5) 14.90; the shortest
    is 14.49 (all orders tried).
    - `shortest` does not start above 16 squares. A search with a work limit saved 1.5-2 cells on
      made-up 5x5 boards for 45-100 ms, but nothing on the real one, so it is not used.
    - 100 made-up 4x4 boards: the shortest route on 73 of the 90 that could be searched in full; 6.51
      cells on average against 6.45. Trying every order takes longer than that saves.
  - `video/sumbreak_moves.py`: reads the number inside each tile, can start in the middle of a game, tells
    a reset by the number of tiles, and shows a last merge with a wildcard.

## Existing open-source solvers (checked 2026-12-10)

Usable code (license allows reuse):
- kocagozhkn/linkedin-games-solver (MIT, JS browser extension): all nine games, incl. Sumbreak,
  Wend (word list + exact cover), Crossclimb/Pinpoint via an LLM. Reads the web page, not images.
  Its Wend word list (`wend-words.js`) is built from wordfreq (CC BY-SA 4.0).
- Oscar-sandbox/linkedin-zip-solver (MIT, Python): screenshot parsing with OpenCV + OCR, then backtracking.
- Oscar-sandbox/linkedin-tango-solver (MIT, Python): screenshot parsing with OpenCV + backtracking.
- oguzhanygtr/LinkedinZipSolver (MIT, C++): fast Zip solver, plain-text input.
- mspiegel/queens-without-backtracking (Apache-2.0, Rust): Queens by deduction rules only.
- wesleyyliu/queens-solver (MIT, Python): Queens via SAT / CP-SAT.

Reference only (no license, so no copying):
- mahyingqi123/linkedin-games-solver: userscript for eight games (notes that web Zip accepts arrow keys).
- Aldo-f/wend-solver: Wend with screenshot wall detection, Algorithm X.
- ajnirp/tango (GPL-3.0, Rust).
- zhangdianyany99/sumbreak-grid-heuristics: Sumbreak rule notes.

## Next
- Board readers (screenshot -> puzzle file) for each game; the Oscar-sandbox parsers are a good start for Zip and Tango.
- Crossclimb and Pinpoint: language-model step.
