# Game mechanics (iPhone app)

| Game | Input | Taps / drags on the sample board | Human time |
|---|---|---|---|
| Queens | tap once = X, twice = queen | 8 queens x 2 = 16 taps | 12 s |
| Tango | tap once = sun, twice = moon | 28 cells, 40 taps | 19 s |
| Mini Sudoku | tap cell, then tap digit on the keypad | 22 cells, 44 taps | ~36 s |
| Zip | one continuous drag | 1 drag, 16 corner points | ? |
| Patches | drag per rectangle (to confirm: corner to corner?) | 6 drags | 6 s |
| Wend | drag per word, first letter to last | 5 drags | 15 s |
| Sumbreak | merge two touching tiles (to confirm: drag or two taps?) | 8 moves | ? |
| Crossclimb | type words on the keyboard, drag rows to reorder | - | 28 s |
| Pinpoint | type a guess on the keyboard | - | - |

## Open questions
- Queens: does a very fast double tap reliably give a queen?
- Mini Sudoku: can a digit be picked first and then several cells tapped?
- Patches: must a drag start at the clue cell?
- Sumbreak: exact wildcard rule (where does the result land?), drag vs. taps.

## Win signals
- Queens: crowns turn gold; Reset / Undo / Hint grey out.
- Tango: pieces glow; Reset greys out.
- Wend / Patches / Mini Sudoku: Undo and Hint grey out.
