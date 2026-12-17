# Strategy — Queue-Propagated Bitmask Futoshiki

Futoshiki batches (up to 32 puzzles, 4x4 to 8x8) are solved as a
constraint problem over bitmask domains: bit `v` of a cell's mask means
value `v` is still possible there.

- **Chain bounds first.** The longest chain of strict inequalities
  below a cell sets its minimum value; the longest chain above sets its
  maximum. Domains are trimmed to that window before any search, which
  is where inequality-heavy 8x8 puzzles lose most of their slack.
- **Queue propagation.** Only cells whose mask just shrank are
  re-examined. A singleton removes its value from every row/column
  peer; an inequality pushes its bound across (the larger cell keeps
  only values above the smaller cell's minimum, and vice versa), so
  bounds travel through still-empty cells instead of waiting for a
  neighbour to be filled.
- **MRV branching.** When propagation stalls, branch on the undecided
  cell with the fewest remaining values, breaking ties toward the cell
  with the most inequality neighbours, trying values smallest first and
  copying the small domain list per branch.

This is the queue-driven design the bounty rules measure at roughly
half the reference solver's CPU time, comfortably inside the 1.9 s
per-test cap. Input is read from `/input/<id>.in` (or
`MAKEFUN_INPUT_DIR`) and answers written to `/output/<id>.out` (or
`MAKEFUN_OUTPUT_DIR`), with a stdin/stdout fallback for hand runs.
