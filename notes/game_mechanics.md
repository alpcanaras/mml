# Game mechanics (iPhone app)

| Game | Input | Taps / drags on the sample board | Human time |
|---|---|---|---|
| Queens | tap once = X, twice = queen | 8 queens x 2 = 16 taps | 12 s |
| Tango | tap once = sun, twice = moon | 28 cells, 40 taps | 19 s |
| Mini Sudoku | tap cell, then tap digit on the keypad | 22 cells, 44 taps | ~36 s |
| Zip | one continuous drag | 1 drag, 16 corner points | ? |
| Patches | drag per rectangle (to confirm: corner to corner?) | 6 drags | 6 s |
| Wend | drag per word, first letter to last | 5 drags | 15 s |
| Sumbreak | swipe a tile onto its neighbour; result lands where the swipe ends | 8 swipes | ? |
| Crossclimb | type words on the keyboard, drag rows to reorder | - | 28 s |
| Pinpoint | type a guess on the keyboard | - | - |

## Open questions
- Queens: how fast can a double tap be and still give a queen? Unknown; plan to spend
  one daily game deliberately tuning tap timing.
- Mini Sudoku: can a digit be picked first and then several cells tapped? Probably yes,
  to be checked in the app (would cut 44 taps to ~28: 22 cells + 6 digit picks).
- Patches: must a drag start at the clue cell? Being checked.

## Answered
- Sumbreak (2026-12-11): a swipe; the result lands at the end of the swipe
  (1 -> 1 leaves _ 2, 1 <- 1 leaves 2 _). Same for wildcards.

## Win signals
- Queens: crowns turn gold; Reset / Undo / Hint grey out.
- Tango: pieces glow; Reset greys out.
- Wend / Patches / Mini Sudoku: Undo and Hint grey out.
