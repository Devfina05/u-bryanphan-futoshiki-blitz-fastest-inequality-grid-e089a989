"""Queue-Propagated Bitmask Futoshiki solver.

Reads a batch of Futoshiki puzzles (Latin-square grids with inequality
clues) and writes each solved grid.  In grading the batch is the single
``<id>.in`` file under the input directory (``MAKEFUN_INPUT_DIR`` or
``/input``) and the answer goes to the matching ``<id>.out`` under the
output directory (``MAKEFUN_OUTPUT_DIR`` or ``/output``).  Run by hand
with no input file present, it reads stdin and writes stdout instead.

Method: every cell carries a bitmask of its still-possible values
(bit ``v`` set means value ``v`` is possible).  A work queue holds the
cells whose mask just shrank; processing a cell removes its value from
its row/column peers once it is a singleton, and pushes each inequality
bound across to the other side (the larger cell must exceed the smaller
cell's minimum, the smaller cell must stay below the larger cell's
maximum).  Before search, longest inequality chains trim each domain
from both ends.  When propagation stalls, search branches on the cell
with the fewest remaining values (ties: most inequality neighbours).
"""

import os
import sys

_PEERS = {}


def peers_for(n):
    """Row/column peer indices for every cell of an n x n grid (cached)."""
    peers = _PEERS.get(n)
    if peers is None:
        peers = []
        for r in range(n):
            row_base = r * n
            for c in range(n):
                cell_peers = [row_base + cc for cc in range(n) if cc != c]
                cell_peers += [rr * n + c for rr in range(n) if rr != r]
                peers.append(cell_peers)
        _PEERS[n] = peers
    return peers


def propagate(dom, queue, peers, smaller_of, larger_of):
    """Drain the work queue, shrinking domains in place.

    ``smaller_of[i]`` lists cells that must be smaller than cell ``i``;
    ``larger_of[i]`` lists cells that must be larger than cell ``i``.
    Returns False as soon as some domain empties (contradiction).
    """
    in_queue = bytearray(len(dom))
    for i in queue:
        in_queue[i] = 1
    head = 0
    while head < len(queue):
        i = queue[head]
        head += 1
        in_queue[i] = 0
        mask = dom[i]
        if mask == 0:
            return False
        if mask & (mask - 1) == 0:
            # Singleton: its value leaves the whole row and column.
            for p in peers[i]:
                pm = dom[p]
                if pm & mask:
                    pm &= ~mask
                    if pm == 0:
                        return False
                    dom[p] = pm
                    if not in_queue[p]:
                        in_queue[p] = 1
                        queue.append(p)
        # Inequality bounds: neighbours that must be larger than i keep
        # only values above i's minimum; neighbours that must be smaller
        # than i keep only values below i's maximum.
        low = (mask & -mask).bit_length() - 1
        keep_above = ~((1 << (low + 1)) - 1)
        for j in larger_of[i]:
            jm = dom[j]
            trimmed = jm & keep_above
            if trimmed != jm:
                if trimmed == 0:
                    return False
                dom[j] = trimmed
                if not in_queue[j]:
                    in_queue[j] = 1
                    queue.append(j)
        high = mask.bit_length() - 1
        keep_below = (1 << high) - 1
        for j in smaller_of[i]:
            jm = dom[j]
            trimmed = jm & keep_below
            if trimmed != jm:
                if trimmed == 0:
                    return False
                dom[j] = trimmed
                if not in_queue[j]:
                    in_queue[j] = 1
                    queue.append(j)
    return True


def search(dom, peers, smaller_of, larger_of, degree):
    """Propagate, then branch MRV-first until every cell is a singleton.

    ``dom`` is already propagated by the caller except at the root,
    where the queue holds every cell.  Returns the solved domain list,
    or None on contradiction.
    """
    # Pick the undecided cell with fewest values; break ties toward the
    # cell touching the most inequalities, since fixing it prunes most.
    best = -1
    best_count = 99
    best_degree = -1
    for i, mask in enumerate(dom):
        count = mask.bit_count()
        if 1 < count < best_count or (
            count == best_count and degree[i] > best_degree
        ):
            best = i
            best_count = count
            best_degree = degree[i]
            if count == 2 and degree[i] >= 4:
                break
    if best < 0:
        return dom
    mask = dom[best]
    while mask:
        bit = mask & -mask
        mask ^= bit
        trial = dom[:]
        trial[best] = bit
        if propagate(trial, [best], peers, smaller_of, larger_of):
            solved = search(trial, peers, smaller_of, larger_of, degree)
            if solved is not None:
                return solved
    return None


def chain_bounds(n, smaller_of, larger_of):
    """Per-cell (lowest, highest) value allowed by inequality chains.

    A cell at the end of a chain of L strict inequalities below it can
    be no smaller than L + 1; symmetrically for chains above it.  The
    inequality graph of a solvable puzzle is acyclic, so memoised DFS
    gives the longest chain on each side.
    """
    cells = n * n
    below = [-1] * cells
    above = [-1] * cells

    def longest(i, neighbours, memo):
        if memo[i] < 0:
            memo[i] = 0  # guard; real puzzles have no cycles
            best = 0
            for j in neighbours[i]:
                cand = longest(j, neighbours, memo) + 1
                if cand > best:
                    best = cand
            memo[i] = best
        return memo[i]

    bounds = []
    for i in range(cells):
        low = longest(i, smaller_of, below) + 1
        high = n - longest(i, larger_of, above)
        bounds.append((low, high))
    return bounds


def solve_puzzle(n, givens, inequalities):
    """Solve one puzzle; return its values as a flat row-major list."""
    cells = n * n
    smaller_of = [[] for _ in range(cells)]
    larger_of = [[] for _ in range(cells)]
    for a, b in inequalities:  # value[a] < value[b]
        larger_of[a].append(b)
        smaller_of[b].append(a)
    degree = [len(smaller_of[i]) + len(larger_of[i]) for i in range(cells)]
    full = (1 << (n + 1)) - 2  # bits 1..n
    dom = []
    for i, (low, high) in enumerate(chain_bounds(n, smaller_of, larger_of)):
        given = givens[i]
        if given:
            dom.append(1 << given)
        else:
            dom.append(full & (((1 << (high + 1)) - 1) ^ ((1 << low) - 1)))
    peers = peers_for(n)
    if not propagate(dom, list(range(cells)), peers, smaller_of, larger_of):
        raise ValueError("unsolvable puzzle")
    solved = search(dom, peers, smaller_of, larger_of, degree)
    if solved is None:
        raise ValueError("unsolvable puzzle")
    return [mask.bit_length() - 1 for mask in solved]


def solve_batch(data):
    """Parse the whole input batch and render every solved grid."""
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 1
    out_lines = []
    for _ in range(nums[0]):
        n, k = nums[pos], nums[pos + 1]
        pos += 2
        cells = n * n
        givens = nums[pos:pos + cells]
        pos += cells
        inequalities = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            inequalities.append((r1 * n + c1, r2 * n + c2))
        values = solve_puzzle(n, givens, inequalities)
        for r in range(n):
            out_lines.append(" ".join(map(str, values[r * n:(r + 1) * n])))
    return "\n".join(out_lines) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if not os.environ.get("MAKEFUN_INPUT_DIR") and not sys.stdin.isatty():
        # Hand run with piped input.  In grading stdin is closed, so
        # this read returns empty at once and the file route below runs.
        piped = sys.stdin.buffer.read()
        if piped.strip():
            sys.stdout.write(solve_batch(piped))
            return
    in_name = None
    if os.path.isdir(in_dir):
        for name in sorted(os.listdir(in_dir)):
            if name.endswith(".in"):
                in_name = name
                break
    if in_name is None:
        # No mounted input file: hand-run mode over stdin/stdout.
        sys.stdout.write(solve_batch(sys.stdin.buffer.read()))
        return
    with open(os.path.join(in_dir, in_name), "rb") as fh:
        answer = solve_batch(fh.read())
    os.makedirs(out_dir, exist_ok=True)
    out_name = in_name[:-3] + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
