#!/usr/bin/env python3
"""Benchmark a reversed-label trie model, not the Shadowrocket binary."""
from __future__ import annotations

import random
import statistics
import timeit
import tracemalloc
from pathlib import Path


def index(suffixes):
    root = {}
    for domain in suffixes:
        node = root
        for label in reversed(domain.split(".")):
            node = node.setdefault(label, {})
        node[None] = True
    return root


def matches(root, host):
    node = root
    for label in reversed(host.split(".")):
        node = node.get(label)
        if node is None:
            return False
        if None in node:
            return True
    return False


def benchmark():
    lines = (Path(__file__).resolve().parents[1] / "shadowrocket.conf").read_text().splitlines()
    all_names = sorted({s.split(",")[1] for s in lines if s.startswith("DOMAIN-SUFFIX,")})
    rng = random.Random(17)
    small = rng.sample(all_names, 1000)
    # Reuse the same hits, sibling misses and unknown TLD misses at both sizes.
    full = index(all_names)
    hits = ["www." + name for name in small]
    siblings = ["probe-unlisted-17." + name.split(".", 1)[-1] for name in small]
    misses = [name for name in siblings if not matches(full, name)][:500]
    misses.extend(f"probe-{i}.invalid" for i in range(1000 - len(misses)))
    del full
    queries = hits + misses
    rng.shuffle(queries)
    print("Python suffix model only. Median of 9 runs, same 1000 hits and 1000 misses.")
    sizes = [small, all_names]
    measurements = []
    for names in sizes:
        build_ms = statistics.median(timeit.repeat(lambda: index(names), number=1, repeat=9)) * 1000
        tracemalloc.start()
        tree = index(names)
        allocated = tracemalloc.get_traced_memory()[0]
        tracemalloc.stop()
        assert all(matches(tree, name) for name in hits)
        assert not any(matches(tree, name) for name in misses)
        measurements.append((tree, build_ms, allocated, []))

    def query_batch(tree):
        for name in queries:
            matches(tree, name)

    # Alternate the order so changes in system load affect both indexes.
    for i in range(9):
        for tree, _, _, times in measurements[::(-1 if i % 2 else 1)]:
            times.append(timeit.timeit(lambda: query_batch(tree), number=100))

    for names, (_, build_ms, allocated, times) in zip(sizes, measurements):
        ns = statistics.median(times) * 1e9 / (100 * len(queries))
        print(f"{len(names):6} distinct suffixes  build {build_ms:.2f} ms  "
              f"index {allocated/2**20:.2f} MiB  lookup {ns:.0f} ns")


if __name__ == "__main__":
    benchmark()
