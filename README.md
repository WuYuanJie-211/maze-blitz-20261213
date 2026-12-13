# 64-Maze Blitz — Fastest Python Solver

[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/WuYuanJie-211/maze-blitz-20261213/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/WuYuanJie-211/maze-blitz-20261213/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty **64-Maze Blitz: Fastest Python Solver Wins**.
For each maze in a batch it finds the fewest 4-directional steps from `S`
to `E` (or `-1` when `E` is unreachable), reading `/input/<id>.in` and
writing `/output/<id>.out`.

## Approach

Two bidirectional breadth-first searches share one discipline: expand
whole levels, always expanding the side whose frontier is smaller, and
take the minimum meeting candidate over the level where the searches
first touch. Expanding complete levels keeps that first touch optimal
even when the two sides' depths drift apart, and expanding the smaller
frontier ends walled-pocket cases as soon as the pocket side runs dry.

- **Cell search** — BFS over a flat, wall-padded `bytearray`. Visited
  cells are re-marked in place (1 = from S, 2 = from E), so the inner
  loop is four neighbour probes on local variables: no tuples, sets or
  dicts per cell. One queue list per side with level markers avoids
  per-level allocation.
- **Bitset search** — the same search with Python big integers as
  bitsets (one bit per padded cell). A whole frontier expands with four
  shifts and a mask, moving thousands of cells per C-level operation
  on large, mostly-open grids. Far-side meeting distance is recovered
  from the stored per-level frontier bitsets.

The dispatcher sends large mazes with under 45% walls to the bitset
search and everything else to the cell search. If a bitset search runs
many levels with both frontiers staying thin — a long corridor in
disguise — it converts its state and finishes with the cell search.

Parsing is one `bytes.split()` over the whole file; rows are located
with C-speed `find`/`count`. Output is joined once and written with
mode 0644. The program is deterministic: no clocks, randomness or
environment reads.

## Measured speed

Whole-process wall time on the kit's practice test (40 mazes, ~212k
cells) is ~46 ms including interpreter start. Synthetic worst-case
batches at the hidden-test cell cap (~250k cells) run in 46–105 ms:
17 open 120×120 grids 68 ms, 20 serpentine 110×110 corridors 102 ms,
64 random 60×60 mazes 46 ms, a mixed perfect/spiral/open/pocket batch
75 ms. Against a plain unidirectional BFS over the same padded grid,
the bidirectional searches are at parity on one-cell corridors and
2–100× faster on open grids, braided mazes and walled-pocket cases
(the pocket case finishes when the small side's frontier empties
instead of flooding the open side).

## Run

```sh
python3 main.py            # reads /input/*.in, writes /output/*.out
python3 main.py < in.txt   # sample-check fallback when /input is absent
```

Python 3.13, standard library only.
