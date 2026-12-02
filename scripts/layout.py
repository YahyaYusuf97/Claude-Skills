"""Assign x/y pixel positions to nodes for the HTML template: a simple
layered (BFS-depth) layout. Not as pretty as hand-placed coordinates, but
good enough to read without crossed edges in the common case of mostly
linear flows with occasional branches.
"""

NODE_W = 205
COL_GAP = 60
ROW_H = 140


def layout(nodes, edges, start_id):
    children = {}
    for a, b, _ in edges:
        children.setdefault(a, []).append(b)

    level = {start_id: 0}
    order = [start_id]
    i = 0
    while i < len(order):
        cur = order[i]
        i += 1
        for ch in children.get(cur, []):
            if ch not in level:
                level[ch] = level[cur] + 1
                order.append(ch)
            else:
                level[ch] = max(level[ch], level[cur] + 1)

    by_level = {}
    for nid in order:
        by_level.setdefault(level[nid], []).append(nid)
    # Any node not reached by BFS (shouldn't normally happen) goes on its own
    # trailing row so nothing is silently dropped from the diagram.
    all_ids = [n["id"] for n in nodes]
    stray = [nid for nid in all_ids if nid not in level]
    if stray:
        by_level[max(by_level, default=-1) + 1] = stray

    pos = {}
    max_level = max(by_level)
    for lvl in range(max_level + 1):
        row = by_level.get(lvl, [])
        row_width = len(row) * NODE_W + (len(row) - 1) * COL_GAP
        start_x = max(20, 650 - row_width // 2)
        for idx, nid in enumerate(row):
            pos[nid] = (start_x + idx * (NODE_W + COL_GAP), 30 + lvl * ROW_H)

    for n in nodes:
        x, y = pos.get(n["id"], (20, 30 + (max_level + 1) * ROW_H))
        n["x"], n["y"] = x, y
    return nodes
