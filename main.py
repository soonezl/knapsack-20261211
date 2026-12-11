#!/usr/bin/env python3
"""0/1 Knapsack Blitz -- exact solver, Python 3.13 stdlib only.

Batch in, answers out. Each case: N items (weight, value) and a capacity W;
the answer is the largest total value of a subset weighing at most W, with
every item used at most once. No heuristics anywhere -- every method below
is exact, and the per-case pick is driven only by which of the brief's
four guaranteed bounds the case meets:

  (4) usable total weight <= W      -> everything fits, answer is total value
  (3) n <= 30                       -> meet in the middle
  (1) n * W <= 2_000_000            -> DP over capacities
  (2) n * total value <= 2_000_000  -> DP over values

Anything else falls back to a sparse Pareto-frontier DP, which is correct
for any case but can grow large; the bounds guarantee it never has to run.

File contract: read the batch from /input/<id>.in (or $MAKEFUN_INPUT_DIR),
write one answer line per case to /output/<id>.out (or
$MAKEFUN_OUTPUT_DIR). stdin/stdout is only a local-dev fallback -- in
grading stdin is closed and stdout is not read.
"""

import glob
import os
import sys
from bisect import bisect_right
from heapq import merge as _merge_sorted

_CAP = 2_000_000


def _relax_max(table, shift, gain):
    """table[j] = max(table[j], table[j-shift] + gain) for j >= shift.

    The slice on the left of zip is a fresh list, so the comprehension
    reads the pre-update row while the assignment lands afterwards.
    """
    table[shift:] = [
        cur if cur >= (cand := prev + gain) else cand
        for cur, prev in zip(table[shift:], table)
    ]


def _relax_min(table, shift, cost):
    """table[j] = min(table[j], table[j-shift] + cost) for j >= shift."""
    table[shift:] = [
        cur if cur <= (cand := prev + cost) else cand
        for cur, prev in zip(table[shift:], table)
    ]


class CaseSolver:
    """Exact 0/1 knapsack for a single case."""

    def __init__(self, items, capacity):
        self.cap = capacity
        kept = []
        tw = 0
        tv = 0
        for w, v in items:
            if w <= capacity and v > 0:
                kept.append((w, v))
                tw += w
                tv += v
        self.items = kept
        self.total_weight = tw
        self.total_value = tv

    def best(self):
        """Largest achievable total value within capacity."""
        if not self.items:
            return 0
        if self.total_weight <= self.cap:
            return self.total_value
        n = len(self.items)
        if n <= 30:
            # Meet in the middle costs ~2**(n/2); a dense DP costs
            # n * min(W, total value). Take the cheaper estimate.
            if (1 << (n // 2 + 1)) < n * min(self.cap, self.total_value):
                return self._split()
        if self.cap <= self.total_value:
            # Bound (1) must hold here: if n*W were over the cap, then
            # n*total_value >= n*W would be too, so bound (2) would fail
            # as well -- contradicting the brief's guarantee (and when
            # n <= 30 the lost MITM estimate above already bounds n*W).
            return self._by_capacity()
        if n * self.total_value <= _CAP:
            return self._by_value()
        if n * self.cap <= _CAP:
            return self._by_capacity()
        return self._frontier()

    def _by_capacity(self):
        """DP over capacities: table[j] = best value with weight <= j."""
        cap = self.cap
        table = [0] * (cap + 1)
        for w, v in self.items:
            _relax_max(table, w, v)
        return table[cap]

    def _by_value(self):
        """DP over values: table[j] = least weight reaching value j."""
        total = self.total_value
        cap = self.cap
        inf = 1 << 62  # above any possible total weight
        table = [inf] * (total + 1)
        table[0] = 0
        for w, v in self.items:
            _relax_min(table, v, w)
        return _largest_fitting(table, cap)

    def _split(self):
        """Meet in the middle for n <= 30."""
        items = self.items
        cap = self.cap
        mid = len(items) // 2
        left_sums = _subset_sums(items[:mid], cap)
        right_sums = sorted(_subset_sums(items[mid:], cap))
        # One pass over the sorted right sums: parallel weight list and
        # running-best value list for the binary search below.
        r_weights = []
        r_best = []
        top = -1
        for w, v in right_sums:
            r_weights.append(w)
            if v > top:
                top = v
            r_best.append(top)
        ans = 0
        for w, v in left_sums:
            i = bisect_right(r_weights, cap - w) - 1
            if i >= 0:
                s = v + r_best[i]
                if s > ans:
                    ans = s
        return ans

    def _frontier(self):
        """Sparse Pareto-frontier DP. Fallback only; correct for any case."""
        cap = self.cap
        states = [(0, 0)]  # (weight, value), weight asc, value strictly asc
        for w, v in self.items:
            grown = [(sw + w, sv + v) for sw, sv in states if sw + w <= cap]
            keep = []
            top = -1
            for sw, sv in _merge_sorted(states, grown):
                if sv > top:
                    top = sv
                    keep.append((sw, sv))
            states = keep
        return states[-1][1] if states else 0


def _subset_sums(part, cap):
    """All (weight, value) subset sums of part with weight <= cap.

    The comprehension is fully built before the in-place extend, so the
    doubling reads only the previous round's sums.
    """
    out = [(0, 0)]
    for w, v in part:
        out += [(sw + w, sv + v) for sw, sv in out if sw + w <= cap]
    return out


def _largest_fitting(table, cap):
    """Largest index j with table[j] <= cap (table is min-weight-per-value)."""
    for j in range(len(table) - 1, -1, -1):
        if table[j] <= cap:
            return j
    return 0


def _parse(data):
    """Flat ints -> list of (items, capacity) cases."""
    nums = iter(map(int, data.split()))
    try:
        t = next(nums)
    except StopIteration:
        return []
    cases = []
    for _ in range(t):
        n = next(nums)
        cap = next(nums)
        items = [(next(nums), next(nums)) for _ in range(n)]
        cases.append((items, cap))
    return cases


def _solve_text(data):
    return "\n".join(
        str(CaseSolver(items, cap).best()) for items, cap in _parse(data)
    ) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    ins = sorted(glob.glob(os.path.join(in_dir, "*.in")))
    if not ins:
        # Dev fallback: batch on stdin, answers on stdout.
        sys.stdout.write(_solve_text(sys.stdin.buffer.read()))
        return
    path = ins[0]
    case_id = os.path.basename(path)[:-3]
    with open(path, "rb") as f:
        answers = _solve_text(f.read())
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, case_id + ".out"), "w") as f:
        f.write(answers)


if __name__ == "__main__":
    main()
