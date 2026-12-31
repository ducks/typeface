"""Compare reversible encodings of exactly the same 0.2 TFAC values."""

import json
import time
import tracemalloc
import zlib
from pathlib import Path

import cbor2
import msgpack


def dump(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":")).encode()


def components(x, whole):
    pool = {}

    def ref(v):
        key = dump(v)
        return pool.setdefault(key, len(pool))

    docs = {}
    for name, d in x["semantics"].items():
        boxes = d["components"]
        docs[name] = d | dict(
            components=ref(boxes) if whole else [ref(b) for b in boxes]
        )
    return dump([list(map(json.loads, pool)), x | dict(semantics=docs)])


def expand(b):
    pool, x = json.loads(b)
    for d in x["semantics"].values():
        ids = d["components"]
        d["components"] = pool[ids] if isinstance(ids, int) else [pool[i] for i in ids]
    return x


def transform(x, convert):
    if isinstance(x, dict):
        return {k: transform(v, convert) for k, v in x.items()}
    if isinstance(x, list):
        return [transform(v, convert) for v in x]
    return convert(x)


def strings(x):
    pool = {}

    def ref(v):
        return [pool.setdefault(v, len(pool))] if isinstance(v, str) else v

    body = transform(x, ref)
    return dump([list(pool), body])


def restore(b):
    pool, x = json.loads(b)

    def walk(v):
        if isinstance(v, dict):
            return {k: walk(w) for k, w in v.items()}
        if isinstance(v, list):
            if len(v) == 1 and type(v[0]) is int:
                return pool[v[0]]
            return [walk(w) for w in v]
        return v

    return walk(x)


def measure(fn, x):
    start = time.perf_counter_ns()
    y = fn(x)
    ms = (time.perf_counter_ns() - start) / 1e6
    tracemalloc.start()
    assert fn(x) == y
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return y, round(ms, 3), peak


for n in (100, 500, 1000):
    b = zlib.decompressobj().decompress(
        Path(f"benchmarks/tfac/{n}.z").read_bytes(), 1 << 20
    )
    assert len(b) == {100: 99244, 500: 492230, 1000: 983482}[n]
    x = json.loads(b)
    assert dump(x) == b
    for name, enc, dec in [
        ("json", dump, json.loads),
        ("boxes", lambda v: components(v, False), expand),
        ("templates", lambda v: components(v, True), expand),
        ("strings", strings, restore),
        ("cbor", lambda v: cbor2.dumps(v, canonical=True), cbor2.loads),
        ("msgpack", msgpack.packb, msgpack.unpackb),
        (
            "deflate",
            lambda v: zlib.compress(dump(v), 9),
            lambda a: json.loads(zlib.decompress(a)),
        ),
    ]:
        payload, e, ep = measure(enc, x)
        restored, d, dp = measure(dec, payload)
        assert dump(restored) == b
        print(
            "",
            n,
            name,
            len(payload),
            len(zlib.compress(payload, 9)),
            e,
            d,
            ep,
            dp,
            "",
            sep="|",
            flush=True,
        )
