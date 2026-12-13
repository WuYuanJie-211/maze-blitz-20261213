# 64-Maze Blitz — Fastest Python Solver

[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/WuYuanJie-211/maze-blitz-20261213/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/WuYuanJie-211/maze-blitz-20261213/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty **64-Maze Blitz: Fastest Python Solver Wins**.
For each maze in a batch it finds the fewest 4-directional steps from `S`
to `E` (or `-1` when `E` is unreachable), reading `/input/<id>.in` and
writing `/output/<id>.out`.

## Approach

Three exact bidirectional breadth-first searches share one meeting
rule: the first expansion that steps onto a cell the other side's
frontier holds ends the search with the sum of the two frontier
depths. That sum is exact — had the meeting cell been reached by
the other side at a shallower depth, that side's expansion of the
shallower level would already have generated this side's frontier
cell and met then — so no search needs distance arrays, and a side
whose frontier runs dry proves the maze unreachable.

- **Bitset search** — Python big integers as bitsets (one bit per
  wall-padded cell). A whole frontier expands with four shifts and
  one AND against the side's unvisited mask, maintained
  incrementally (`ua ^= nb`); the meeting test is against the other
  side's frontier, which the argument above shows is exact. This is
  the fastest engine whenever frontiers run broad: open grids,
  caves, braided mazes, dense-wall mazes above the percolation
  threshold, and most small mazes.
- **Cell search** — BFS over a flat, wall-padded `bytearray`,
  marking reached cells in place (1 = from S, 2 = from E). Each
  side keeps its frontier as a list and the smaller frontier
  expands next; a single-cell frontier walks its corridor inline
  with no list work, so cost follows explored cells, not grid
  size. It wins where frontiers stay thin: tree-shaped mazes,
  serpentine corridors, and fragmented dense-wall mazes.
- **Lattice search** — when the maze is lattice-structured (every
  even/even cell a wall, every odd/odd cell open: perfect and
  lightly braided mazes), the search runs on the lattice graph
  instead: vertices are the odd/odd cells, edges cross one
  corridor cell (weight 2 steps), and `S`/`E` on corridor cells
  enter through their neighbouring vertices at base 1. Halving the
  vertex count makes it the fastest engine on tree-shaped lattice
  mazes. The structure check is exact, so non-lattice mazes never
  take this path. Edge corridors are handled explicitly: an open
  corridor cell on the grid's last row or column is a dead end,
  not a vertex, and expansion tests the corridor cell before the
  vertex beyond it, so border vertices never step outside the
  padded grid.

The dispatcher reads the maze's shape off the bit mask (built once
by a C-level translate plus a base-2 parse): open-cell count V and
adjacency count E. Tree-like mazes (E below V + V/16) that pass
the lattice check go to the lattice search; other mazes with
E below V + V/32 go to the cell search; the rest go to the bitset
search. The first engine then watches its own frontiers: a bitset
search whose frontiers are still thin after six rounds abandons
the maze to a fresh cell search, and a cell search whose
frontiers grow broad abandons it to a fresh bitset search. A
switch always restarts from `S`/`E` on pristine state — no
frontier or visited set is ever handed between engines — so a
misread shape costs a few rounds, never correctness. Mazes under
100 cells skip the mask and go straight to the cell search.

Parsing is one `bytes.split()` over the whole file; the padded
grid is built by a single `bytes.join`, and `S`/`E` come from
C-speed `find`. All file I/O goes through the builtin `posix`
module (no `os` import on the startup path); directories honour
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` with `/input` /
`/output` fallbacks, and stdin / stdout when no input file
exists. Output is written with mode 0644. The program is
deterministic: no clocks or randomness.

## Measured speed

In-process solve time (interleaved medians of 15 rounds) on
synthetic batches, previous solver → this one: 12 perfect 63×63
mazes 3.94 → 2.76 ms, 4 perfect 119×119 6.68 → 4.32 ms,
12 braided 63×63 1.30 → 0.99 ms, 12 open 100×100 grids
3.60 → 2.76 ms, 12 percolation-60% 2.21 → 1.87 ms,
8 percolation-70% 2.25 → 1.69 ms, 49 mixed small mazes
1.99 → 1.24 ms; total over 14 families 33.35 → 26.17 ms
(1.27×). The kit's 40-maze practice file: 9.06 → 7.52 ms
(1.20×). Whole-process runs (interpreter start included,
medians of 15 interleaved runs) on ~240,000-cell batches shaped
like the hidden tests: perfect/braided 41.6 ms wall, serpentine
74.2 ms, open grids 39.0 ms, dense random 39.8 ms, rooms
35.3 ms, caves 36.8 ms, kit practice 40.8 ms — every batch far
inside the 0.75 s per-test cap. Correctness was checked against
a plain BFS oracle on 2,493 mazes (perfect, braided, open,
cave, percolation at several densities, rooms, serpentine,
corridor-branch, pockets, lattice mazes with `S`/`E` on every
boundary and in open edge corridors at even and odd sizes,
lattice-disconnected, 2×2 / 2×120 / 120×2 / 120×120 extremes,
boxed-S/E, and an exhaustive 3×3 wall-pattern sweep), with each
engine and each engine-switch path checked separately (350
cell→bitset and 406 bitset→cell restarts exercised, 1,160
lattice runs), and on the kit's three public examples, all
matching; two runs are byte-identical, and a read-only-repo run
as uid 65534 exits 0 with 0644 output.

## Run

```sh
python3 main.py            # reads /input/*.in, writes /output/*.out
python3 main.py < in.txt   # sample-check fallback when /input is absent
```

Python 3.13, standard library only.
