#!/usr/bin/env python3
"""Exact minimum vertex cover for batches of graphs with at most 40 vertices.

Reads the single batch file in /input and writes one answer per graph to the
matching file in /output.  A minimum vertex cover is the complement of a
maximum independent set, so the solver searches for a maximum independent
set (equivalently a maximum clique of the complement graph) with a bitset
branch-and-bound whose bound is a greedy clique cover of the vertices that
remain: every clique of the original graph holds at most one independent-set
vertex, so the number of cliques in any cover bounds the answer.

Cheap exact reductions run first.  Isolated vertices belong to some maximum
independent set, and so does every leaf (taking the leaf instead of its only
neighbour never hurts), so both are taken and removed repeatedly; that alone
finishes forests.  What remains is split into connected components, which are
solved independently and summed.  Vertices are relabelled by increasing
degree before the search, which makes the greedy incumbent and the clique
cover both start from the sparsest vertices.
"""

import os


def _greedy_independent(adj, mask, first=-1):
    """Greedy independent set inside mask, optionally forced to start at first."""
    chosen = 0
    rest = mask
    if first >= 0:
        chosen |= 1 << first
        rest &= ~((1 << first) | adj[first])
    while rest:
        bit = rest & -rest
        chosen |= bit
        rest &= ~(bit | adj[bit.bit_length() - 1])
    return chosen


def _improve_independent(adj, mask, chosen):
    """Plateau local search: 1-for-1 swaps followed by greedy refill.

    A vertex outside the set with exactly one neighbour inside can swap with
    that neighbour; if the refill then adds a vertex, the set has grown.
    Every accepted move grows the set, so this terminates quickly, and a
    stronger incumbent prunes the branch-and-bound far more than it costs.
    """
    size = chosen.bit_count()
    improved = True
    while improved:
        improved = False
        outside = mask & ~chosen
        rest = outside
        while rest and not improved:
            bit = rest & -rest
            v = bit.bit_length() - 1
            rest &= ~bit
            blockers = adj[v] & chosen
            if blockers and blockers & (blockers - 1) == 0:
                trial = (chosen & ~blockers) | bit
                # Refill greedily with anything now unblocked.
                blocked = 0
                scan = trial
                while scan:
                    b = scan & -scan
                    blocked |= adj[b.bit_length() - 1]
                    scan &= ~b
                free = mask & ~trial & ~blocked
                while free:
                    b = free & -free
                    trial |= b
                    free &= ~(b | adj[b.bit_length() - 1])
                if trial.bit_count() > size:
                    chosen = trial
                    size = trial.bit_count()
                    improved = True
    return chosen


def maximum_independent_set(adj, mask):
    """Size of a maximum independent set inside ``mask`` (adj = neighbour masks)."""
    # Incumbent: one greedy pass in degree order, then plateau local search.
    # (Greedy restarts from every first vertex were measured and cost more
    # time than the extra pruning saved on the practice batch.)
    best = _improve_independent(adj, mask, _greedy_independent(adj, mask)).bit_count()
    if best == mask.bit_count():
        return best

    def expand(depth, cand):
        nonlocal best
        # Greedy clique cover of the original graph = greedy colouring of the
        # complement.  verts[i] can extend the current set by at most
        # colors[i] further vertices.
        verts = []
        colors = []
        color = 0
        rest = cand
        while rest:
            color += 1
            avail = rest
            while avail:
                bit = avail & -avail
                v = bit.bit_length() - 1
                verts.append(v)
                colors.append(color)
                rest &= ~bit
                # Stay inside the clique being built: only neighbours of v
                # (in the original graph) can still join it.
                avail &= adj[v] & ~bit
        for i in range(len(verts) - 1, -1, -1):
            if depth + colors[i] <= best:
                return
            v = verts[i]
            deeper = cand & ~adj[v] & ~(1 << v)
            if deeper:
                expand(depth + 1, deeper)
            elif depth + 1 > best:
                best = depth + 1
            cand &= ~(1 << v)

    expand(0, mask)
    return best


def cover_size(n, adj):
    """Minimum vertex cover size of one graph given as neighbour bitmasks."""
    alive = (1 << n) - 1
    taken = 0  # vertices forced into the independent set by reductions
    # Leaf / isolated stripping until the minimum degree is at least 2.
    changed = True
    while changed:
        changed = False
        rest = alive
        while rest:
            bit = rest & -rest
            v = bit.bit_length() - 1
            rest &= ~bit
            if not alive & bit:
                continue
            nbrs = adj[v] & alive
            if not nbrs:
                taken += 1
                alive &= ~bit
                changed = True
            elif nbrs & (nbrs - 1) == 0:
                taken += 1
                alive &= ~(bit | nbrs)
                changed = True
    if not alive:
        return n - taken
    # Relabel the survivors by increasing degree inside the surviving graph.
    verts = []
    rest = alive
    while rest:
        bit = rest & -rest
        verts.append(bit.bit_length() - 1)
        rest &= ~bit
    verts.sort(key=lambda v: (adj[v] & alive).bit_count())
    pos = {v: i for i, v in enumerate(verts)}
    k = len(verts)
    sub = [0] * k
    for i, v in enumerate(verts):
        m = 0
        nbrs = adj[v] & alive
        while nbrs:
            bit = nbrs & -nbrs
            m |= 1 << pos[bit.bit_length() - 1]
            nbrs &= ~bit
        sub[i] = m
    # Split into connected components and solve each on its own.
    independent = taken
    unseen = (1 << k) - 1
    while unseen:
        seed = unseen & -unseen
        comp_mask = seed
        frontier = seed
        while frontier:
            grown = 0
            rest = frontier
            while rest:
                bit = rest & -rest
                grown |= sub[bit.bit_length() - 1]
                rest &= ~bit
            frontier = grown & unseen & ~comp_mask
            comp_mask |= frontier
        unseen &= ~comp_mask
        independent += maximum_independent_set(sub, comp_mask)
    return n - independent


def main():
    # Grading runs with no arguments: the batch is the only file in /input
    # and the answer goes to the matching name in /output.  Optional
    # arguments (input path, output path) exist only for local testing.
    import sys
    if len(sys.argv) > 2:
        in_path, out_path = sys.argv[1], sys.argv[2]
    else:
        name = os.listdir("/input")[0]
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        in_path = "/input/" + name
        out_path = "/output/" + out_name
        os.makedirs("/output", exist_ok=True)
    with open(in_path, "rb") as fh:
        data = fh.read()
    nums = list(map(int, data.split()))
    answers = []
    idx = 1
    for _ in range(nums[0]):
        n = nums[idx]
        m = nums[idx + 1]
        idx += 2
        adj = [0] * n
        for _ in range(m):
            u = nums[idx]
            v = nums[idx + 1]
            idx += 2
            adj[u] |= 1 << v
            adj[v] |= 1 << u
        answers.append(str(cover_size(n, adj)))
    with open(out_path, "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
