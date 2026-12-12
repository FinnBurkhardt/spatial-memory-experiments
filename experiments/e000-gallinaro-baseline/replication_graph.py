"""Store and replay the directed graph, including parallel contacts."""

from hashlib import sha256


def file_hash(path):
    with path.open("rb") as stream:
        return sha256_from_stream(stream)


def sha256_from_stream(stream):
    digest = sha256()
    for data in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(data)
    return digest.hexdigest()


def batches(nest, population, model):
    import numpy as np

    for start in range(0, len(population), 512):
        edges = nest.GetConnections(source=population[start:min(start + 512, len(population))], synapse_model=model)
        if len(edges):
            sources = np.atleast_1d(np.asarray(edges.source, dtype=np.int64))
            targets = np.atleast_1d(np.asarray(edges.target, dtype=np.int64))
            order = np.lexsort((targets, sources))
            yield np.column_stack((sources[order], targets[order]))


def fingerprint(nest, population, model):
    digest = sha256()
    for rows in batches(nest, population, model):
        digest.update(rows.tobytes())
    return digest.hexdigest()


def snapshot(nest, exc, path):
    import numpy as np

    size = len(nest.GetConnections(synapse_model="ee_sp"))
    graph = np.lib.format.open_memmap(path, mode="w+", dtype=np.int64, shape=(size, 2))
    offset = 0
    digest = sha256()
    for rows in batches(nest, exc, "ee_sp"):
        graph[offset:offset + len(rows)] = rows
        digest.update(rows.tobytes())
        offset += len(rows)
    if offset != size:
        raise RuntimeError("Graph snapshot did not capture every recurrent contact")
    graph.flush()
    return digest.hexdigest()


def restore(nest, path):
    import numpy as np

    graph = np.load(path, mmap_mode="r", allow_pickle=False)
    for begin in range(0, len(graph), 100_000):
        rows = graph[begin:begin + 100_000]
        nest.Connect(rows[:, 0].copy(), rows[:, 1].copy(), "one_to_one", "ee_sp")
