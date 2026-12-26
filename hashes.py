from lab import *
import hashlib, csv, bisect, itertools


def h(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], "big")


def simulate(folder, n):
    keys = [f"K:{i:04}" for i in range(1000)]
    data = {"chave": keys, "H": list(map(h, keys))}
    summary = []
    for mode, v in [("faixa", 0), ("mod", 0), ("anel", 1), ("virtual", 16)]:
        prev = None
        for nodes in ["ABC"] if mode == "faixa" else ["ABC", "ABCD"]:
            ring = sorted((h(f"N:{a}:{i:02}"), a, i) for a in nodes for i in range(v))
            print(mode, nodes, "colisões", len(ring) - len({p[0] for p in ring}))
            dest = []
            for i, x in enumerate(data["H"]):
                if mode == "faixa":
                    a = nodes[i * 3 // 1000]
                elif mode == "mod":
                    a = nodes[x % len(nodes)]
                else:
                    a = ring[bisect.bisect_left(ring, (x,)) % len(ring)][1]
                dest.append(a)
            data[mode + nodes] = dest
            counts = [dest.count(k) for k in nodes]
            assert sum(counts) == len(set(keys)) == 1000
            moved = sum(a != b for a, b in zip(prev, dest)) if prev else None
            summary.append(
                [
                    mode,
                    nodes,
                    *counts,
                    *([""] * (4 - len(nodes))),
                    min(counts),
                    max(counts),
                    moved,
                    moved / 10 if prev else None,
                ]
            )
            prev = dest
    for name, rows in [
        ("chaves", [data.keys(), *zip(*data.values())]),
        (
            "metricas",
            [
                ["modo", "nos", "A", "B", "C", "D", "min", "max", "movidas", "%"],
                *summary,
            ],
        ),
    ]:
        with (folder / f"{name}{n}.csv").open("w", newline="") as f:
            csv.writer(f).writerows(rows)


def main(root, folder):
    for n in (1, 2):
        simulate(folder, n)
    for k in ("chaves", "metricas"):
        assert (folder / (k + "1.csv")).read_bytes() == (
            folder / (k + "2.csv")
        ).read_bytes()
    print("1000 destinos por configuração, arquivos idênticos")
    for w, r in [(1, 1), (2, 2), (3, 1)]:
        W, R = [list(map("".join, itertools.combinations("ABC", i))) for i in (w, r)]
        print(
            W,
            R,
            "interseção universal",
            all(set(a) & set(b) for a in W for b in R),
            "com dois",
            w <= 2,
            r <= 2,
        )
    print("partição", dict(A=1, B=1, C=0))
