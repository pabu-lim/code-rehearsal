import random
from collections import deque
from common import build_labeled

SET, PID = "mobility-8", "carpool-groups"

def fast(n, fares, pairs, k):
    p = list(range(n + 1)); size = [1] * (n + 1); tot = [0] + list(fares)
    def f(x):
        while p[x] != x: p[x] = p[p[x]]; x = p[x]
        return x
    for a, b in pairs:
        a, b = f(a), f(b)
        if a == b: continue
        if size[a] < size[b]: a, b = b, a
        p[b] = a; size[a] += size[b]; tot[a] += tot[b]
    return sorted((tot[v] for v in range(1, n + 1) if f(v) == v and size[v] >= k), reverse=True)

def brute(n, fares, pairs, k):
    # BFS로 그룹 찾기 (모범 풀이와 다른 방법)
    adj = [[] for _ in range(n + 1)]
    for a, b in pairs: adj[a].append(b); adj[b].append(a)
    seen = [False] * (n + 1); out = []
    for s in range(1, n + 1):
        if seen[s]: continue
        seen[s] = True; q = deque([s]); mem = []
        while q:
            u = q.popleft(); mem.append(u)
            for v in adj[u]:
                if not seen[v]: seen[v] = True; q.append(v)
        if len(mem) >= k: out.append(sum(fares[u - 1] for u in mem))
    out.sort(); out.reverse()
    return out

def rand_case(rnd, n, m, fmax, k):
    fares = [rnd.randint(1, fmax) for _ in range(n)]
    pairs = []
    for _ in range(m):
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b: pairs.append([a, b])
    return (n, fares, pairs, k)

def stress(rnd):
    n = rnd.randint(1, 8)
    return rand_case(rnd, n, rnd.randint(0, 8) if n > 1 else 0, rnd.choice([5, 1000, 10**9]), rnd.randint(1, n))

def validate(n, fares, pairs, k):
    assert 1 <= n <= 50000 and len(fares) == n and all(1 <= x <= 10**9 for x in fares)
    assert len(pairs) <= 50000 and all(1 <= a <= n and 1 <= b <= n and a != b for a, b in pairs) and 1 <= k <= n

examples = [
    (5, [3000, 5000, 2000, 7000, 1000], [[1, 2], [2, 3], [4, 5]], 2),
    (5, [3000, 5000, 2000, 7000, 1000], [[1, 2], [2, 3], [4, 5]], 3),
    (3, [10, 20, 30], [], 2),
]
rnd = random.Random(802)
G = 10**9
H = [("예시", examples[0]), ("예시/경계-같음", examples[1]), ("예시/빈 결과", examples[2])]
H += [
    ("최소", (1, [1], [], 1)),
    ("최소/빈 결과", (2, [5, 5], [], 2)),
    ("경계-같음", (4, [1, 2, 3, 4], [[1, 2], [3, 4], [2, 1]], 2)),          # 크기 2인 그룹 두 개
    ("경계-초과/빈 결과", (4, [1, 2, 3, 4], [[1, 2], [3, 4], [2, 1]], 3)),   # k가 1 넘으면 없음
    ("경계-같음", (6, [1] * 6, [[1, 2], [2, 3], [3, 1], [4, 5]], 3)),        # 고리 모양 (같은 그룹 쌍 반복)
    ("int 초과", (3, [G, G, G], [[1, 2], [2, 3]], 1)),                       # 합 30억
    ("int 초과", (5, [G] * 5, [[1, 2], [2, 3], [4, 5]], 1)),           # 30억, 20억
    ("int 초과/경계-같음", (5000, [G] * 5000, [[i, i + 1] for i in range(1, 5000)], 5000)),  # 한 그룹 5천 명, 합 5조
    ("int 초과/경계-초과/빈 결과", (5000, [G] * 5000, [[i, i + 1] for i in range(2, 5000)], 5000)),
    ("동점", (6, [5, 5, 5, 5, 1, 9], [[1, 2], [3, 4], [5, 6]], 2)),
    ("빈 결과", (5, [7, 7, 7, 7, 7], [[1, 2], [3, 4]], 3)),
]
for (n, m, fmax, kk) in [(10, 8, 100, 2), (100, 60, 10**6, 3), (1000, 900, G, 5), (5000, 3000, G, 2), (10000, 9500, G, 10),
                         (10000, 3000, 1000, 1), (10000, 15000, G, 100)]:
    H.append(("무작위", rand_case(rnd, n, m, fmax, kk)))
H.append(("최대/int 초과", rand_case(rnd, 50000, 50000, G, 3)))

meta = {"title": "합승 그룹", "tags": ["유니온 파인드", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<long long>", "name": "solution",
                      "params": [{"name": "n", "type": "int"}, {"name": "fares", "type": "vector<int>"},
                                 {"name": "pairs", "type": "vector<vector<int>>"}, {"name": "k", "type": "int"}]}}

statement = r'''
## 문제 설명

택시 합승 서비스에 1번부터 `n`번까지 승객 `n`명이 신청했습니다. `fares[i]`는 `i + 1`번 승객이 혼자 탈 때 내는 요금입니다.

합승 기록 `pairs`의 각 원소 `[a, b]`는 a번과 b번 승객이 같은 차를 타기로 했다는 뜻입니다. a와 b가 같은 차를 타고 b와 c가 같은 차를 타면 a, b, c는 모두 같은 차를 탑니다. 이렇게 같은 차를 타는 승객들을 하나의 **그룹**이라고 합니다. 아무와도 합승하지 않은 승객은 혼자서 한 그룹입니다.

회사는 **`k`명 이상**인 그룹에만 할인 쿠폰을 주려고 합니다. 그런 그룹마다 소속 승객들의 요금 합계를 구해, **큰 순서대로** 배열에 담아 return 하도록 solution 함수를 완성해 주세요. 그런 그룹이 없다면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `n` ≤ 50,000
- `fares`의 길이는 `n`이며, 1 ≤ `fares[i]` ≤ 1,000,000,000
- 0 ≤ `pairs`의 길이 ≤ 50,000
  - `pairs`의 원소는 `[a, b]` 형태이며, 1 ≤ a, b ≤ `n`, a ≠ b 입니다. 같은 쌍이 여러 번 나올 수 있습니다.
- 1 ≤ `k` ≤ `n`

## 입출력 예

| n | fares | pairs | k | result |
|---|---|---|---|---|
| 5 | [3000, 5000, 2000, 7000, 1000] | [[1, 2], [2, 3], [4, 5]] | 2 | [10000, 8000] |
| 5 | [3000, 5000, 2000, 7000, 1000] | [[1, 2], [2, 3], [4, 5]] | 3 | [10000] |
| 3 | [10, 20, 30] | [] | 2 | [] |

## 입출력 예 설명

**입출력 예 #1**

- 그룹은 {1, 2, 3}(요금 합 10,000)과 {4, 5}(요금 합 8,000)입니다. 둘 다 2명 이상이므로 큰 순서대로 [10000, 8000]입니다.

**입출력 예 #2**

- 3명 이상인 그룹은 {1, 2, 3}뿐입니다.

**입출력 예 #3**

- 합승한 승객이 없어 모든 그룹이 1명이므로 빈 배열을 return 합니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> parent, sz;
int findRoot(int x) {
    while (parent[x] != x) { parent[x] = parent[parent[x]]; x = parent[x]; }
    return x;
}

vector<long long> solution(int n, vector<int> fares, vector<vector<int>> pairs, int k) {
    parent.resize(n + 1);
    sz.assign(n + 1, 1);
    iota(parent.begin(), parent.end(), 0);
    vector<long long> total(n + 1, 0);  // 그룹 요금 합은 int를 넘을 수 있다
    for (int i = 1; i <= n; i++) total[i] = fares[i - 1];
    for (auto& pr : pairs) {
        int a = findRoot(pr[0]), b = findRoot(pr[1]);
        if (a == b) continue;
        if (sz[a] < sz[b]) swap(a, b);
        parent[b] = a;
        sz[a] += sz[b];
        total[a] += total[b];
    }
    vector<long long> answer;
    for (int v = 1; v <= n; v++)
        if (findRoot(v) == v && sz[v] >= k) answer.push_back(total[v]);
    sort(answer.rbegin(), answer.rend());
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=5000,
                            brute_limit=lambda a: a[0] <= 30000, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:40] for c in hid[3:16]])
