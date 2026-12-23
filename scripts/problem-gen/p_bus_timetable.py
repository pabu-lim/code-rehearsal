import heapq, random
from common import build_labeled

SET, PID = "mobility-9", "bus-timetable"

def depart(t, first, iv):
    if t <= first: return first
    return first + (t - first + iv - 1) // iv * iv

def fast(n, lines, t0):
    adj = [[] for _ in range(n + 1)]
    for a, b, f, iv, tr in lines: adj[a].append((b, f, iv, tr))
    INF = float("inf")
    dist = [INF] * (n + 1); dist[1] = t0
    pq = [(t0, 1)]
    while pq:
        t, u = heapq.heappop(pq)
        if t > dist[u]: continue
        if u == n: return t
        for v, f, iv, tr in adj[u]:
            arr = depart(t, f, iv) + tr
            if arr < dist[v]: dist[v] = arr; heapq.heappush(pq, (arr, v))
    return -1

def brute(n, lines, t0):
    # 바뀌지 않을 때까지 모든 노선으로 완화 (벨만-포드 방식). 기다리는 시간도 하나씩 세어 계산
    INF = float("inf")
    dist = [INF] * (n + 1); dist[1] = t0
    changed = True
    while changed:
        changed = False
        for a, b, f, iv, tr in lines:
            if dist[a] == INF: continue
            d = f
            while d < dist[a]: d += iv
            if d + tr < dist[b]: dist[b] = d + tr; changed = True
    return -1 if dist[n] == INF else dist[n]

def rand_lines(rnd, n, m, fmax, ivmax, trmax, connected=True):
    lines = []
    if connected:
        order = list(range(2, n + 1)); rnd.shuffle(order); seen = [1]
        for v in order:
            lines.append([rnd.choice(seen), v, rnd.randint(0, fmax), rnd.randint(1, ivmax), rnd.randint(1, trmax)]); seen.append(v)
    while len(lines) < m:
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b: lines.append([a, b, rnd.randint(0, fmax), rnd.randint(1, ivmax), rnd.randint(1, trmax)])
    rnd.shuffle(lines)
    return lines

def stress(rnd):
    n = rnd.randint(1, 6)
    lines = rand_lines(rnd, n, rnd.randint(0, 8) if n > 1 else 0, 20, 7, 10, rnd.random() < 0.5) if n > 1 else []
    return (n, lines, rnd.randint(0, 25))

def validate(n, lines, t0):
    assert 1 <= n <= 10000 and len(lines) <= 30000 and 0 <= t0 <= 10**9
    assert all(1 <= a <= n and 1 <= b <= n and a != b and 0 <= f <= 10**9 and 1 <= iv <= 10**9 and 1 <= tr <= 10**9 for a, b, f, iv, tr in lines)

examples = [
    (3, [[1, 2, 0, 10, 5], [2, 3, 15, 10, 5], [1, 3, 0, 30, 40]], 0),
    (3, [[1, 2, 0, 10, 5], [2, 3, 15, 10, 5], [1, 3, 0, 30, 40]], 1),
    (3, [[1, 2, 0, 5, 1]], 0),
]
rnd = random.Random(902)
G = 10**9
H = [("예시", examples[0]), ("예시/경계-같음", examples[1]), ("예시/빈 결과", examples[2])]
H += [
    ("최소", (1, [], 0)),                                  # 출발지가 곧 도착지
    ("최소", (2, [[1, 2, 0, 1, 1]], 0)),
    ("최소/빈 결과", (2, [[2, 1, 0, 1, 1]], 0)),           # 반대 방향 노선만 있음
    ("경계-같음", (2, [[1, 2, 100, 50, 1]], 150)),         # 150분 출발 차를 바로 탐
    ("경계-초과", (2, [[1, 2, 100, 50, 1]], 151)),         # 1분 늦어 200분 차를 탐
    ("경계-같음", (2, [[1, 2, 100, 50, 1]], 100)),         # 첫차 시각에 딱 맞춤
    ("경계-초과", (2, [[1, 2, 100, 50, 1]], 99)),          # 첫차 전에 도착해 첫차를 기다림
    ("경계-같음", (3, [[1, 2, 0, 10, 10], [2, 3, 10, 1000, 1], [1, 3, 0, 1000, 11]], 0)),   # 두 경로 도착 시각 같음
    ("큰 값", (2, [[1, 2, G, G, G]], G)),                   # 20억 (int 안)
    ("int 초과", (3, [[1, 2, 0, G, G], [2, 3, 1, G, G]], 1)),
    ("int 초과", (1001, [[i, i + 1, G, G, G] for i in range(1, 1001)], 0)),   # 정류장 1000개를 차례로: 약 2조
    ("경계-초과", (2, [[1, 2, 0, G, 1]], 1)),               # 1분 늦어 10억 분 기다림
    ("빈 결과", (4, [[1, 2, 0, 1, 1], [2, 1, 0, 1, 1], [3, 4, 0, 1, 1]], 0)),
]
for (n, m, fmax, ivmax, trmax, conn) in [(10, 20, 100, 30, 50, True), (100, 300, 10**4, 100, 1000, True),
                                         (1000, 3000, G, 10**6, 10**6, True), (5000, 15000, 1000, 60, 100, True),
                                         (10000, 10000, G, G, G, False), (3000, 9000, 50, 5, 20, True)]:
    H.append(("무작위", (n, rand_lines(rnd, n, m, fmax, ivmax, trmax, conn), rnd.randint(0, fmax))))
H.append(("최대/int 초과", (10000, rand_lines(rnd, 10000, 30000, G, G, G, True), G)))

meta = {"title": "환승 시간표", "tags": ["다익스트라", "시간 계산", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "long long", "name": "solution",
                      "params": [{"name": "n", "type": "int"}, {"name": "lines", "type": "vector<vector<int>>"},
                                 {"name": "t0", "type": "int"}]}}

statement = r'''
## 문제 설명

광역 버스 정류장 `n`곳에 1번부터 `n`번까지 번호가 붙어 있습니다. 승객은 `t0`분에 1번 정류장에 도착해서 `n`번 정류장까지 가려고 합니다.

버스 노선 정보 `lines`의 각 원소 `[a, b, first, interval, travel]`은 다음과 같은 **한 방향** 노선입니다.

- a번 정류장에서 b번 정류장으로 가는 버스가 `first`분에 처음 출발하고, 그 뒤로 `interval`분마다 출발합니다. (`first`, `first + interval`, `first + 2 × interval`, …)
- 버스를 타면 `travel`분 뒤에 b번 정류장에 도착합니다.
- 정류장에 도착한 시각과 버스 출발 시각이 같으면 그 버스를 바로 탈 수 있습니다.
- 갈아타는 데 걸리는 시간은 없으며, 정류장에서는 얼마든지 기다릴 수 있습니다.

`n`번 정류장에 도착하는 **가장 이른 시각**(분)을 return 하도록 solution 함수를 완성해 주세요. 갈 수 없다면 -1을 return 합니다. `n`이 1이면 `t0`를 return 합니다.

## 제한사항

- 1 ≤ `n` ≤ 10,000
- 0 ≤ `lines`의 길이 ≤ 30,000
  - `lines`의 원소는 `[a, b, first, interval, travel]` 형태입니다.
  - 1 ≤ a, b ≤ `n`, a ≠ b
  - 0 ≤ `first` ≤ 1,000,000,000
  - 1 ≤ `interval`, `travel` ≤ 1,000,000,000
- 0 ≤ `t0` ≤ 1,000,000,000

## 입출력 예

| n | lines | t0 | result |
|---|---|---|---|
| 3 | [[1, 2, 0, 10, 5], [2, 3, 15, 10, 5], [1, 3, 0, 30, 40]] | 0 | 20 |
| 3 | [[1, 2, 0, 10, 5], [2, 3, 15, 10, 5], [1, 3, 0, 30, 40]] | 1 | 20 |
| 3 | [[1, 2, 0, 5, 1]] | 0 | -1 |

## 입출력 예 설명

**입출력 예 #1**

- 0분에 1 → 2 버스를 타면 5분에 2번 정류장에 도착합니다. 2 → 3 버스는 15분에 출발하므로 기다렸다가 타면 20분에 도착합니다.
- 1 → 3 직행 버스는 0분에 출발해 40분에 도착합니다. 가장 이른 시각은 20분입니다.

**입출력 예 #2**

- 1분에 도착하면 1 → 2 버스는 10분에 출발하므로 15분에 2번 정류장에 도착합니다. 마침 15분에 출발하는 2 → 3 버스를 바로 타서 20분에 도착합니다.

**입출력 예 #3**

- 3번 정류장으로 가는 노선이 없으므로 -1을 return 합니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

long long solution(int n, vector<vector<int>> lines, int t0) {
    vector<vector<array<long long, 4>>> adj(n + 1);  // (도착 정류장, first, interval, travel)
    for (auto& l : lines) adj[l[0]].push_back({l[1], l[2], l[3], l[4]});
    const long long INF = LLONG_MAX;
    vector<long long> dist(n + 1, INF);  // 도착 시각은 int를 넘을 수 있다
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<>> pq;
    dist[1] = t0;
    pq.push({t0, 1});
    while (!pq.empty()) {
        auto [t, u] = pq.top(); pq.pop();
        if (t > dist[u]) continue;
        if (u == n) return t;
        for (auto& [v, first, iv, travel] : adj[u]) {
            // t분 이후(포함) 첫 출발 시각
            long long dep = t <= first ? first : first + (t - first + iv - 1) / iv * iv;
            long long arr = dep + travel;
            if (arr < dist[v]) {
                dist[v] = arr;
                pq.push({arr, (int)v});
            }
        }
    }
    return -1;
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=5000,
                            brute_limit=lambda a: len(a[1]) <= 40 and all(l[3] >= 1 for l in a[1]) and max([l[2] for l in a[1]] + [a[2]]) <= 10**5 and (max([a[2]] + [l[2] for l in a[1]]) // max(1, min([l[3] for l in a[1]] or [1])) <= 10**5),
                            validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])
