#!/usr/bin/env python3
"""0/1 Knapsack Blitz -- exact solver, Python 3.13 stdlib only.

Reads one batch from <input>/<id>.in, writes one answer line per case to
<output>/<id>.out.  Input dir defaults to /input (env MAKEFUN_INPUT_DIR
overrides); output dir defaults to /output (env MAKEFUN_OUTPUT_DIR
overrides).  If no .in file is found, stdin/stdout are used instead.

Every answer is the EXACT optimum.  Per case the method is picked from the
four bounds the rules guarantee:

  (4) total usable weight <= W            -> answer is the total value
  (3) n <= 30                            -> meet in the middle
  (1) n * W <= 2_000_000                -> DP over capacities
  (2) n * total value <= 2_000_000      -> DP over values

The dense DPs run at near-C speed: each transition is one slice
assignment fed by a single list comprehension zipping the old slice with
the shifted old array, so the per-cell work is one tight comprehension
step (benchmarked ~2x faster than a nested map(max, map(add, ...)) form).
"""

import os
import sys
from bisect import bisect_right

# --------------------------------------------------------------------------
# exact methods
# --------------------------------------------------------------------------


def dp_weight(items, W):
    """Max value with capacity W.  dp[j] = best value using weight <= j."""
    dp = [0] * (W + 1)
    for w, v in items:
        # dp[w+i] = max(dp[w+i], dp[i] + v).  zip stops at the shorter side,
        # so the shifted pairs are exactly (dp[w+i], dp[i]); dp[w:] on the
        # left of zip is a copy, so the comprehension reads pre-transition
        # values while the assignment happens afterwards.
        dp[w:] = [a if a >= (y := b + v) else y for a, b in zip(dp[w:], dp)]
    return dp[W]


def dp_value(items, sum_v, W):
    """Min weight achieving each exact value; answer is the largest value
    whose min weight fits in W."""
    INF = 1 << 62  # > any possible total weight (n <= 20000, w <= 1e12)
    dp = [INF] * (sum_v + 1)
    dp[0] = 0
    for w, v in items:
        # dp[v+i] = min(dp[v+i], dp[i] + w); same zip trick as dp_weight.
        dp[v:] = [a if a <= (y := b + w) else y for a, b in zip(dp[v:], dp)]
    # Largest j with dp[j] <= W, scanned at C speed via a bool list.
    ok = [x <= W for x in dp]
    return sum_v - ok[::-1].index(True)


def meet_in_middle(items, W):
    """Exact meet in the middle for n <= 30."""
    h = len(items) // 2
    left, right = items[:h], items[h:]

    def subsets(part):
        subs = [(0, 0)]
        for w, v in part:
            subs += [(sw + w, sv + v) for sw, sv in subs if sw + w <= W]
        return subs

    right_subs = subsets(right)
    right_subs.sort(key=lambda p: p[0])
    rw = []
    best = []
    m = -1
    for w, v in right_subs:
        if v > m:
            m = v
            rw.append(w)
            best.append(v)
    ans = 0
    for w, v in subsets(left):
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            s = v + best[i]
            if s > ans:
                ans = s
    return ans


def pareto_dp(items, W):
    """Sparse Pareto-frontier DP.  Fallback only: correct for any case, but
    the frontier can grow large, so it is used only when no dense DP bound
    applies (the rules guarantee that never happens)."""
    states = [(0, 0)]  # (weight, value), weight asc, value strictly asc
    for w, v in items:
        new = [(sw + w, sv + v) for sw, sv in states if sw + w <= W]
        merged = sorted(states + new)
        pruned = []
        mv = -1
        for sw, sv in merged:
            if sv > mv:
                mv = sv
                pruned.append((sw, sv))
        states = pruned
    return states[-1][1] if states else 0


# --------------------------------------------------------------------------
# per-case dispatch
# --------------------------------------------------------------------------

def solve_case(items, W):
    # Drop unusable items (too heavy) and worthless ones (value 0 can never
    # improve an answer: any solution using one can drop it for free).
    # Single pass: filter and accumulate the totals bound (4) needs.
    usable = []
    total_w = 0
    total_v = 0
    for w, v in items:
        if w <= W and v > 0:
            usable.append((w, v))
            total_w += w
            total_v += v
    if not usable:
        return 0
    if total_w <= W:
        return total_v  # bound (4): everything fits
    n = len(usable)
    if n <= 30:
        # Meet in the middle costs ~2**(n/2); a dense DP costs
        # n * min(W, total_v).  Take whichever estimate is smaller.
        if (1 << (n // 2 + 1)) < n * (W if W < total_v else total_v):
            return meet_in_middle(usable, W)
    if W <= total_v:
        # Bound (1) must hold here: if it failed, bound (2) holds and
        # n * W <= n * total_v <= 2_000_000, contradiction.
        return dp_weight(usable, W)
    if n * total_v <= 2_000_000:
        return dp_value(usable, total_v, W)
    if n * W <= 2_000_000:
        return dp_weight(usable, W)
    return pareto_dp(usable, W)


# --------------------------------------------------------------------------
# batch driver
# --------------------------------------------------------------------------

def solve_batch(nums):
    """nums: flat ints, T then per case N W and N (weight value) pairs."""
    t = nums[0]
    p = 1
    out = []
    for _ in range(t):
        n = nums[p]
        W = nums[p + 1]
        p += 2
        items = []
        for _ in range(n):
            items.append((nums[p], nums[p + 1]))
            p += 2
        out.append(str(solve_case(items, W)))
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    in_path = None
    case_id = None
    try:
        names = sorted(os.listdir(in_dir))
    except OSError:
        names = []
    for name in names:
        if name.endswith(".in"):
            in_path = os.path.join(in_dir, name)
            case_id = name[:-3]
            break
    if in_path is None:
        # Dev fallback: batch on stdin, answers on stdout.
        data = sys.stdin.buffer.read()
        sys.stdout.write(solve_batch(list(map(int, data.split()))))
        return
    with open(in_path, "rb") as f:
        data = f.read()
    answers = solve_batch(list(map(int, data.split())))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, case_id + ".out"), "w") as f:
        f.write(answers)


if __name__ == "__main__":
    main()
