import heapq, random, json
from collections import deque
from p_fast_pass import fast as fp_fast, rand_graph
from p_ev_route import fast as ev_fast, rand_grid

def fp_greedy(n, roads, k):
    adj = [[] for _ in range(n + 1)]
    for a, b, t in roads: adj[a].append((b, t)); adj[b].append((a, t))
    dist = [float("inf")] * (n + 1); par = [0] * (n + 1); pw = [0] * (n + 1)
    dist[1] = 0; pq = [(0, 1)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]: continue
        for v, t in adj[u]:
            if d + t < dist[v]: dist[v] = d + t; par[v] = u; pw[v] = t; heapq.heappush(pq, (d + t, v))
    if dist[n] == float("inf"): return -1
    w, v = [], n
    while v != 1: w.append(pw[v]); v = par[v]
    w.sort(reverse=True)
    return dist[n] - sum(x // 2 for x in w[:k])

def ev_cellvis(maps, battery):
    n, m = len(maps), len(maps[0])
    for i, r in enumerate(maps):
        if "S" in r: s = (i, r.index("S"))
    vis = {s}; q = deque([(s[0], s[1], battery, 0)])
    while q:
        r, c, b, d = q.popleft()
        if maps[r][c] == "E": return d
        if b == 0: continue
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < n and 0 <= nc < m and maps[nr][nc] != "#" and (nr, nc) not in vis:
                vis.add((nr, nc)); q.append((nr, nc, battery if maps[nr][nc] == "C" else b - 1, d + 1))
    return -1

rnd = random.Random(99)
fp = []
for size in [(8, 14), (30, 60), (200, 500), (2000, 6000)]:
    tries = 0
    while tries < 5000:
        tries += 1
        n, m = size
        roads = rand_graph(rnd, n, m)
        k = rnd.randint(1, 5)
        if fp_greedy(n, roads, k) != fp_fast(n, roads, k):
            fp.append((n, roads, k)); break
ev = []
for (n, m, pw, pc, b) in [(6, 6, 0.25, 0.1, 4), (10, 12, 0.3, 0.06, 6), (25, 25, 0.25, 0.03, 10), (50, 50, 0.25, 0.02, 14), (50, 50, 0.3, 0.03, 9)]:
    for _ in range(20000):
        g = rand_grid(rnd, n, m, pw, pc)
        a = ev_fast(g, b)
        if a != -1 and ev_cellvis(g, b) != a:
            ev.append((g, b)); break
print("fast-pass extra:", [(c[0], len(c[1]), c[2], fp_fast(*c), fp_greedy(*c)) for c in fp])
print("ev extra:", [(len(c[0]), len(c[0][0]), c[1], ev_fast(*c), ev_cellvis(*c)) for c in ev])
json.dump({"fp": fp, "ev": ev}, open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "extra.json"), "w"))
