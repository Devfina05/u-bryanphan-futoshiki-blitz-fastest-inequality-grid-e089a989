import os
import sys

_cache = {}


def layout(n):
    got = _cache.get(n)
    if got is not None:
        return got
    peers = []
    for r in range(n):
        for c in range(n):
            ps = [r * n + cc for cc in range(n) if cc != c]
            ps += [rr * n + c for rr in range(n) if rr != r]
            peers.append(ps)
    units = [[r * n + c for c in range(n)] for r in range(n)]
    units += [[r * n + c for r in range(n)] for c in range(n)]
    full = (1 << (n + 1)) - 2
    above = [full & ~((1 << (v + 1)) - 1) for v in range(n + 1)]
    below = [((1 << v) - 1) & full for v in range(n + 2)]
    got = (peers, units, full, above, below)
    _cache[n] = got
    return got


def solve(n, grid, cons):
    peers, units, full, above, below = layout(n)
    cells = n * n
    greater = [[] for _ in range(cells)]
    smaller = [[] for _ in range(cells)]
    for a, b in cons:
        greater[a].append(b)
        smaller[b].append(a)
    lo = [1] * cells
    hi = [n] * cells
    for _ in range(n):
        moved = False
        for a, b in cons:
            if lo[b] <= lo[a]:
                lo[b] = lo[a] + 1
                moved = True
            if hi[a] >= hi[b]:
                hi[a] = hi[b] - 1
                moved = True
        if not moved:
            break
    dom = [0] * cells
    for i, v in enumerate(grid):
        if v:
            dom[i] = 1 << v
        else:
            dom[i] = full & above[lo[i] - 1] & below[hi[i] + 1]

    def search(dom, stack):
        while True:
            while stack:
                i = stack.pop()
                d = dom[i]
                if not d:
                    return None
                if d & (d - 1) == 0:
                    for p in peers[i]:
                        if dom[p] & d:
                            nd = dom[p] & ~d
                            if not nd:
                                return None
                            dom[p] = nd
                            stack.append(p)
                low = (d & -d).bit_length() - 1
                high = d.bit_length() - 1
                keep = above[low]
                for j in greater[i]:
                    nd = dom[j] & keep
                    if nd != dom[j]:
                        if not nd:
                            return None
                        dom[j] = nd
                        stack.append(j)
                keep = below[high]
                for j in smaller[i]:
                    nd = dom[j] & keep
                    if nd != dom[j]:
                        if not nd:
                            return None
                        dom[j] = nd
                        stack.append(j)
            placed = False
            for unit in units:
                once = 0
                twice = 0
                assigned = 0
                for i in unit:
                    d = dom[i]
                    twice |= once & d
                    once |= d
                    if d & (d - 1) == 0:
                        assigned |= d
                if once != full:
                    return None
                fresh = once & ~twice & ~assigned
                while fresh:
                    bit = fresh & -fresh
                    fresh ^= bit
                    for i in unit:
                        if dom[i] & bit:
                            if dom[i] != bit:
                                dom[i] = bit
                                stack.append(i)
                                placed = True
                            break
            if not placed:
                break
        pick = -1
        best = 99
        for i, d in enumerate(dom):
            cnt = d.bit_count()
            if 1 < cnt < best:
                best = cnt
                pick = i
                if cnt == 2:
                    break
        if pick < 0:
            return dom
        d = dom[pick]
        while d:
            bit = d & -d
            d ^= bit
            child = dom[:]
            child[pick] = bit
            got = search(child, [pick])
            if got is not None:
                return got
        return None

    return search(dom, list(range(cells)))


def run(data):
    nums = list(map(int, data.split()))
    pos = 1
    out = []
    for _ in range(nums[0]):
        n, k = nums[pos], nums[pos + 1]
        pos += 2
        grid = nums[pos:pos + n * n]
        pos += n * n
        cons = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            cons.append((r1 * n + c1, r2 * n + c2))
        dom = solve(n, grid, cons)
        vals = [d.bit_length() - 1 for d in dom]
        for r in range(n):
            out.append(" ".join(map(str, vals[r * n:(r + 1) * n])))
    return ("\n".join(out) + "\n").encode()


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as fh:
            data = fh.read()
        stem = name[:-3] if name.endswith(".in") else name
        with open("/output/" + stem + ".out", "wb") as fh:
            fh.write(run(data))
    else:
        sys.stdout.buffer.write(run(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
