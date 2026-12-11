# Solvers

Own solvers live in `solvers/` (plus `queens/`). Check them all with
`.venv/bin/python check_solvers.py`.

## Status (2026-12-10, M2 MacBook Pro, Python 3.11)

| Game | Ours | Method | Sample board | Time |
|---|---|---|---|---|
| Queens | `queens/solver.py` | row-by-row search + fastest tap order | 8x8, unique | 0.2 ms |
| Tango | `solvers/tango.py` | cell-by-cell search with rule checks | 6x6, unique | 0.3 ms |
| Mini Sudoku | `solvers/minisudoku.py` | most-constrained-cell-first search | 6x6, unique | 0.1 ms |
| Zip | `solvers/zip_path.py` | path search, connectivity + dead-end cuts | 7x7, unique | 7 ms |
| Patches | `solvers/patches.py` | candidate rectangles + exact cover | 6x6, unique | 0.3 ms |
| Sumbreak | `solvers/sumbreak.py` | move search with memory, connectivity cut | 3x3 | 0.1 ms |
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

Wend needs the word list: `scripts/fetch_wordlist.sh` (not stored in the repo).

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
