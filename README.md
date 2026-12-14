# Exact minimum vertex cover, 40 vertices: leaf-strip + clique-cover branch-and-bound solves the 38-graph practice batch in ~44 ms, verified against brute force on 3,000 graphs

[![make.fun · u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![make.fun rank](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/bmbngn/makefun-vertex-cover-kernel/rank.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![make.fun reward](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/bmbngn/makefun-vertex-cover-kernel/reward.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)

A single-file Python program (`main.py`, standard library only) that reads the
batch in `/input/<id>.in` — up to 64 graphs of up to 40 vertices, duplicate
edge lines allowed — and writes the exact minimum vertex cover size of each
graph, one integer per line, to `/output/<id>.out`.

## How it works

A minimum vertex cover is the complement of a maximum independent set, so the
solver searches for the latter and subtracts from N.

- **Exact reductions first.** Isolated vertices and leaves always belong to
  some maximum independent set, so they are taken and removed repeatedly
  (a leaf's only neighbour goes to the cover). Forests finish here with no
  search at all.
- **Components.** The survivors are relabelled by increasing degree and
  split into connected components, each solved independently.
- **Bitset branch-and-bound.** Each component is searched as a maximum
  clique of the complement graph, with every candidate set held in one
  Python integer. The bound is a greedy clique cover of the original graph
  (a clique holds at most one independent-set vertex), computed with bit
  operations and applied per vertex in colour order, Tomita-style.
- **Incumbent.** A greedy independent set in degree order, improved by
  1-for-1 plateau swaps with greedy refill, prunes the search from the start.
  Greedy restarts from every first vertex and a max-degree clique-cover
  variant were both measured and rejected: each cost more time than the
  extra pruning saved.

## Measured locally (Python 3.12, this machine)

- All three kit examples reproduce the reference outputs exactly; the
  38-graph practice batch (random regular, 40 vertices, degree 3–13) takes
  ~44 ms of solver time, the 64-graph edge-case batch ~5 ms.
- 3,000 random graphs (1–14 vertices, densities 0–1.0) match a brute-force
  enumeration of all covers, plus structured cases with known answers
  (C39/C40, K40, K20,20, star, matching, empty graph).
- Synthetic 64-graph batches of 40-vertex random graphs: ~8 ms at edge
  probability 0.08, ~27–34 ms at 0.2–0.85.

Parsing is one `map(int, data.split())` over the whole file; duplicate and
reversed edge lines collapse naturally into the adjacency bitmasks.
