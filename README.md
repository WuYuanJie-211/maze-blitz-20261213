# 64-Maze Blitz — Fastest Python Solver

[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/WuYuanJie-211/maze-blitz-20261213/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/WuYuanJie-211/maze-blitz-20261213/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty **64-Maze Blitz: Fastest Python Solver Wins**.
For each maze in a batch it finds the fewest 4-directional steps from `S`
to `E` (or `-1` when `E` is unreachable), reading `/input/<id>.in` and
writing `/output/<id>.out`.

## Approach

Four exact engines share one meeting rule for the bidirectional
searches: the first expansion that steps onto a cell the other
side's frontier holds ends the search with the sum of the two
frontier depths. That sum is exact — had the meeting cell been
reached by the other side at a shallower depth, that side's
expansion of the shallower level would already have generated
this side's frontier cell and met then — so no search needs
distance arrays, and a side whose frontier runs dry proves the
maze unreachable.

- **Lattice bitboard** — when the maze is lattice-structured
  (every even/even cell a wall, every odd/odd cell open: perfect
  and lightly braided mazes), the search runs on the dense
  vertex graph: one bit per odd/odd vertex, horizontal and
  vertical edge masks kept separately, so a frontier expands
  with four shifts, four ANDs, and one AND against the side's
  unvisited mask. Vertex steps weigh 2 cell steps; `S`/`E` on
  corridor cells enter through their neighbouring vertices at
  base 1, and a vertex on the grid's edge never steps outside
  the vertex grid because the edge masks simply have no bit
  there. Small vertex grids take this engine; large ones take a
  vertex-stepping cell BFS over the same graph (expansion tests
  the corridor cell before the vertex beyond it, so border
  vertices never leave the padded grid).
- **Bitboard** — Python big integers as bitsets over the
  wall-padded cell grid. A whole frontier expands with four
  shifts and one AND against the side's unvisited mask,
  maintained incrementally (`ua ^= nb`); the meeting test is
  against the other side's frontier. Fastest whenever frontiers
  run broad: open grids, caves, braided mazes, dense-wall mazes
  above the percolation threshold. A search whose frontiers are
  still thin after 6 and 14 rounds abandons the maze to a flat
  engine.
- **Segment Dijkstra** — for near-tree mazes whose branch cells
  are few: branch cells (open cells with both a horizontal and
  a vertical open neighbour) become graph nodes, and corridor
  runs between them are resolved with `bytes.find` scans instead
  of cell-by-cell steps, so a 120-cell serpentine costs one
  scan per turn. Dijkstra over the branch graph with exact
  corridor lengths gives the same distances as cell BFS.
- **Cell search** — bidirectional BFS over a flat, wall-padded
  `bytearray`, marking reached cells in place (1 = from S,
  2 = from E); the smaller frontier expands next, and a
  single-cell frontier walks its corridor inline with no list
  work. It covers sparse mazes (open density under 25%), small
  mazes, and branchy corridor graphs the other engines decline;
  a search whose frontiers grow broad abandons the maze to the
  bitboard.

The dispatcher first tests lattice structure directly on the
rows (C-level slices and `count`, no grid built); lattice mazes
go to the lattice engines. Otherwise it builds the padded grid
and bit mask once (a C-level translate plus a base-2 parse) and
reads the shape off the mask: open-cell count V, adjacency
count E, branch-cell count, open density. Tree-like mazes
(E below V + V/32) with few branch cells go to segment
Dijkstra, other tree-like or sparse mazes start with the cell
search, and the rest go to the bitboard. Every switch restarts
from `S`/`E` on pristine state — no frontier or visited set is
handed between engines — so a misread shape costs a few rounds,
never correctness. Mazes under 100 cells skip the mask and go
straight to the cell search.

Parsing is one `bytes.split()` over the whole file; the padded
grid is built by a single `bytes.join`, and `S`/`E` come from
C-speed `find`. Startup is lean: all file I/O goes through the
builtin `posix` module (no `os` or `sys` import on the file
path), the input is read with 256 KB `posix.read` calls, and
directories honour `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`
with `/input` / `/output` fallbacks, plus stdin / stdout when
no input file exists. Output is written with mode 0644. The
program is deterministic: no clocks or randomness.

## Measured speed

Profile of the previous solver on a mixed ~48,000-cell batch
(whole process ~62 ms): interpreter startup ~27 ms, module
compile ~5 ms, parse + mask + dispatch ~3 ms, engines the
rest — with perfect-maze lattice searches and serpentine
corridors the slowest families. This version attacks those:
lattice mazes moved from per-cell vertex stepping to the dense
vertex bitboard, and near-tree corridor mazes moved from
level-by-level BFS to segment Dijkstra.

In-process solve time (interleaved medians, previous solver →
this one) on synthetic batches: 12 perfect 63×63 mazes
4.17 → 3.27 ms, 12 serpentine 120×120 6.43 → 1.90 ms,
8 rooms 100×100 0.82 → 0.77 ms, and parity (within 2%) on
perfect 119×119, braided 63×63, open 100×100, caves, and
percolation families; total over all families
19.47 → 16.05 ms (1.21×). Whole-process wall clock
(interpreter start included, interleaved medians): a
288-maze ~192,000-cell mixed batch 117.3 → 105.7 ms (1.11×),
a 72-maze batch 54.1 → 52.8 ms; startup on an empty batch is
32.5 ms (the larger engine set costs ~2 ms more compile than
the previous solver, repaid on any batch with lattice or
corridor mazes). Correctness was checked against a plain BFS
oracle on 2,680 mazes (perfect at several sizes including
large lattice-cell cases, braided, open, cave, percolation,
rooms, serpentine in both orientations with walled-off
variants, thin trees, pockets, lattice mazes with `S`/`E` on
every boundary and in open edge corridors at even and odd
sizes, adjacent `S`/`E`, 2×2 / 2×120 / 120×2 / 120×120
extremes, boxed-S/E, and an exhaustive 3×3 wall-pattern
sweep), and on the kit's three public examples, all matching;
two runs are byte-identical, and a read-only-repo run as
uid 65534 exits 0 with 0644 output.

## Run

```sh
python3 main.py            # reads /input/*.in, writes /output/*.out
python3 main.py < in.txt   # sample-check fallback when /input is absent
```

Python 3.13, standard library only.
