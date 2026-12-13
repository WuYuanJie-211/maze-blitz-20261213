# 64-Maze Blitz — Fastest Python Solver

[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/WuYuanJie-211/maze-blitz-20261213/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/WuYuanJie-211/maze-blitz-20261213/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty **64-Maze Blitz: Fastest Python Solver Wins**.
For each maze in a batch it finds the fewest 4-directional steps from `S`
to `E` (or `-1` when `E` is unreachable), reading `/input/<id>.in` and
writing `/output/<id>.out`.

## Approach

Two bidirectional breadth-first searches share one meeting rule: the
sides expand one whole level at a time in strict alternation, and the
first expansion that steps onto a cell the other side already reached
ends the search with the sum of the two depths. Strict alternation
makes that sum exact — had a shorter path existed, the other side's
previous expansion would already have touched this side — so neither
search needs distance arrays or stored frontier history, and a side
whose frontier runs dry proves the maze unreachable, ending
walled-pocket cases as soon as the pocket side is exhausted.

- **Cell search** — BFS over a flat, wall-padded `bytearray`, marking
  reached cells in place (1 = from S, 2 = from E). Each side keeps
  its frontier as a list; while both frontiers hold a single cell
  (a corridor) whole rounds walk inline with no list work, so cost
  follows explored cells, not grid size. Frontier sizes are cached
  in locals and a turn counter replaces flag juggling in the level
  loop.
- **Bitset search** — the same alternation with Python big integers
  as bitsets (one bit per padded cell). A whole frontier expands with
  four shifts; each side maintains its unvisited mask incrementally
  (`ua ^= nb`), so an expansion costs one AND against the frontier
  instead of a fresh complement.
- **One-sided search** — a lean single-frontier BFS with the same
  inline corridor walk. On tree-shaped mazes it beats the two-sided
  search: one mark value to test per neighbour instead of two, and
  no second frontier to maintain.

The dispatcher reads the maze's shape off the bit mask (built once
by a C-level translate plus a base-2 parse): open-cell count V,
adjacency count E, and the dead-end share. Trees (E = V − 1:
perfect mazes, bare corridors) go to the one-sided search. Before
that, an endpoint with no open neighbour settles the maze as
unreachable, and a bounded probe from E (48 claims) exhausts
walled pockets early. Everything else follows the dead-end share,
which predicts frontier breadth: under ~20% (or under a quarter
walls outright) the frontiers stay broad and bitsets win; above
it they thin and die, and the cell search wins on explored cells.

Parsing is one `bytes.split()` over the whole file; the padded grid
is built by a single `bytes.join`, and `S`/`E` come from C-speed
`find`. Input/output directories honour `MAKEFUN_INPUT_DIR` /
`MAKEFUN_OUTPUT_DIR` with `/input` / `/output` fallbacks, and stdin /
stdout when no input directory exists. Output is written with mode
0644. The program is deterministic: no clocks or randomness.

## Measured speed

In-process solve time (best of 7) on synthetic batches, previous
solver → this one: 12 perfect 63×63 mazes 6.00 → 4.46 ms,
4 perfect 119×119 9.00 → 6.08 ms, 12 braided mazes 6.21 → 2.55 ms,
12 open grids 2.76 → 2.43 ms, 12 percolation-30% 2.65 → 2.13 ms,
12 percolation-40% 0.76 → 0.23 ms, 12 percolation-50% 0.55 →
0.26 ms, 12 room grids 1.91 → 1.59 ms, serpentine corridors
unchanged (2.42 → 2.53 ms at 63×63); total 37.44 → 27.61 ms
(1.36×). The kit's 40-maze practice file: 10.79 → 8.85 ms.
Correctness was checked against a plain BFS oracle on 2,016
mazes (including 2×2, 2×120, 120×2, boxed-S/E, diagonal-only and
walled-pocket edge cases) and on the kit's three public examples,
all matching; two runs are byte-identical.

## Run

```sh
python3 main.py            # reads /input/*.in, writes /output/*.out
python3 main.py < in.txt   # sample-check fallback when /input is absent
```

Python 3.13, standard library only.
