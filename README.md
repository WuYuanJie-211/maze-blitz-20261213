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
  follows explored cells, not grid size.
- **Bitset search** — the same alternation with Python big integers
  as bitsets (one bit per padded cell). A whole frontier expands with
  four shifts and two masks, moving thousands of cells per C-level
  operation on open grids.

The dispatcher sends mazes of at least 600 cells with under ~42%
walls to the bitset search and everything else to the cell search:
past that wall share the frontiers thin out (corridors, percolation
mazes) and per-level bitset cost stops paying.

Parsing is one `bytes.split()` over the whole file; `S`/`E` and the
wall count come from C-speed `find`/`count` on the padded grid.
Input/output directories honour `MAKEFUN_INPUT_DIR` /
`MAKEFUN_OUTPUT_DIR` with `/input` / `/output` fallbacks, and stdin /
stdout when no input directory exists. Output is written with mode
0644. The program is deterministic: no clocks or randomness.

## Measured speed

In-process solve time (best of 20) on synthetic batches mirroring the
hidden tests, old solver → this one: 19 open grids 8.6 → 6.0 ms,
64 random mazes 10.8 → 4.0 ms, 37 dense mazes 13.7 → 7.7 ms,
29 room grids 8.0 → 5.1 ms, 39 serpentine corridors 65.6 → 40.6 ms,
31 perfect mazes 24.1 → 20.9 ms, 26 pocket mazes 1.9 → 0.6 ms
(cell path), one 120×120 maze 1.9 → 1.8 ms; total 137.7 → ~93 ms.
Correctness was checked against a plain BFS oracle on 2,070 mazes
(including 2×2, 2×120, boxed-S and diagonal-only edge cases) and on
the kit's three public examples, all matching; two runs are
byte-identical.

## Run

```sh
python3 main.py            # reads /input/*.in, writes /output/*.out
python3 main.py < in.txt   # sample-check fallback when /input is absent
```

Python 3.13, standard library only.
