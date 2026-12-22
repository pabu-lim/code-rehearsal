import random
from common import build

SET, PID = "mobility-5", "nearest-kickboard"

def fast(kickboards, users, minBattery):
    taken = [False] * len(kickboards)
    out = []
    for ux, uy in users:
        best, bkey = 0, None
        for i, (x, y, b) in enumerate(kickboards):
            if taken[i] or b < minBattery: continue
            key = (abs(x - ux) + abs(y - uy), -b, i)
            if bkey is None or key < bkey: bkey, best = key, i + 1
        if best: taken[best - 1] = True
        out.append(best)
    return out

def brute(kickboards, users, minBattery):
    avail = {i + 1 for i, k in enumerate(kickboards) if k[2] >= minBattery}
    out = []
    for ux, uy in users:
        if not avail: out.append(0); continue
        cands = sorted(avail, key=lambda n: (abs(kickboards[n - 1][0] - ux) + abs(kickboards[n - 1][1] - uy),
                                             -kickboards[n - 1][2], n))
        avail.discard(cands[0]); out.append(cands[0])
    return out

def rand_case(rnd, nk, nu, R, bmin=0):
    kb = [[rnd.randint(-R, R), rnd.randint(-R, R), rnd.choice([rnd.randint(0, 100), 20, 50, 100])] for _ in range(nk)]
    us = [[rnd.randint(-R, R), rnd.randint(-R, R)] for _ in range(nu)]
    return (kb, us, rnd.choice([0, 20, 30, 50, rnd.randint(0, 100)]))

def stress(rnd):
    return rand_case(rnd, rnd.randint(1, 8), rnd.randint(1, 8), rnd.choice([2, 5, 100]))

examples = [
    ([[0, 0, 50], [3, 4, 80], [1, 1, 10], [-2, 0, 90]], [[1, 0], [1, 0], [5, 5], [0, 0]], 20),
    ([[2, 0, 30], [0, 2, 60], [-2, 0, 60]], [[0, 0]], 20),
    ([[0, 0, 19], [5, 5, 20]], [[0, 0], [0, 0]], 20),
]
rnd = random.Random(501)
B = 10**9
hidden = list(examples)
hidden += [
    ([[0, 0, 100]], [[0, 0], [0, 0]], 0),
    ([[0, 0, 0]], [[5, 5]], 0),
    ([[0, 0, 0]], [[5, 5]], 1),
    # 거리가 int 범위를 넘는 경우 (최대 40억)
    ([[B, -B, 100], [0, 0, 100]], [[-B, B]], 0),
    ([[B, B, 100], [-B, -B, 100], [B, -B, 50]], [[-B, B], [-B, B], [-B, B]], 0),
    ([[-B, -B, 70], [B, B, 70]], [[0, 0], [B, B]], 50),
    # 동점: 거리 같으면 배터리 많은 것, 그것도 같으면 번호 작은 것
    ([[1, 0, 40], [0, 1, 40], [-1, 0, 41], [0, -1, 39]], [[0, 0], [0, 0], [0, 0], [0, 0], [0, 0]], 0),
    ([[3, 3, 100]] * 5, [[0, 0]] * 6, 100),
]
for (nk, nu, R) in [(10, 10, 10), (50, 50, 100), (200, 300, 1000), (1000, 1000, 10**6), (1000, 1000, B), (1000, 1000, 3),
                    (1000, 1000, B)]:
    hidden.append(rand_case(rnd, nk, nu, R))
# 모서리에 몰린 큰 좌표 (int 넘침이 답을 바꾸는 경우가 많게)
kb = [[rnd.choice([-B, B]) - rnd.randint(0, 10) * (1 if rnd.random() < 0.5 else -1) for _ in range(2)] + [rnd.randint(0, 100)] for _ in range(1000)]
for k in kb:
    k[0] = max(-B, min(B, k[0])); k[1] = max(-B, min(B, k[1]))
us = [[rnd.choice([-B, B]), rnd.choice([-B, B])] for _ in range(1000)]
hidden.append((kb, us, 30))
for _c in hidden:
    kb, us, mb = _c
    assert 1 <= len(kb) <= 1000 and 1 <= len(us) <= 1000 and 0 <= mb <= 100
    assert all(-B <= v <= B for k in kb for v in k[:2]) and all(0 <= k[2] <= 100 for k in kb)
    assert all(-B <= v <= B for u in us for v in u)

meta = {"title": "킥보드 찾기", "tags": ["구현", "동점 처리", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<int>", "name": "solution",
                      "params": [{"name": "kickboards", "type": "vector<vector<int>>"},
                                 {"name": "users", "type": "vector<vector<int>>"}, {"name": "minBattery", "type": "int"}]}}

statement = r'''
## 문제 설명

공유 킥보드 앱이 사용자에게 킥보드를 하나씩 추천하려고 합니다. 킥보드에는 1번부터 차례로 번호가 붙어 있습니다.

킥보드 정보 `kickboards`의 각 원소 `[x, y, battery]`는 킥보드의 좌표와 남은 배터리(%)입니다. 사용자 목록 `users`의 각 원소 `[x, y]`는 사용자의 좌표입니다.

사용자는 `users`에 나온 순서대로 한 명씩 추천을 받으며, 추천 규칙은 다음과 같습니다.

1. 배터리가 `minBattery` **이상**이고, 앞 사용자에게 추천되지 않은 킥보드만 추천할 수 있습니다.
2. 그중 사용자와의 거리가 **가장 가까운** 킥보드를 추천합니다. 두 지점 (x1, y1), (x2, y2) 사이의 거리는 |x1 − x2| + |y1 − y2| 입니다.
3. 가장 가까운 킥보드가 여러 대라면 **배터리가 가장 많은** 킥보드를, 그것도 같다면 **번호가 가장 작은** 킥보드를 추천합니다.
4. 추천된 킥보드는 그 사용자가 가져가므로, 뒤의 사용자에게는 추천할 수 없습니다.
5. 추천할 킥보드가 없으면 0을 추천한 것으로 합니다.

각 사용자에게 추천한 킥보드 번호를 `users` 순서대로 담아 return 하도록 solution 함수를 완성해 주세요.

## 제한사항

- 1 ≤ `kickboards`의 길이 ≤ 1,000
  - -1,000,000,000 ≤ `x`, `y` ≤ 1,000,000,000
  - 0 ≤ `battery` ≤ 100
  - 같은 좌표에 킥보드가 여러 대 있을 수 있습니다.
- 1 ≤ `users`의 길이 ≤ 1,000
  - -1,000,000,000 ≤ `x`, `y` ≤ 1,000,000,000
- 0 ≤ `minBattery` ≤ 100

## 입출력 예

| kickboards | users | minBattery | result |
|---|---|---|---|
| [[0, 0, 50], [3, 4, 80], [1, 1, 10], [-2, 0, 90]] | [[1, 0], [1, 0], [5, 5], [0, 0]] | 20 | [1, 4, 2, 0] |
| [[2, 0, 30], [0, 2, 60], [-2, 0, 60]] | [[0, 0]] | 20 | [2] |
| [[0, 0, 19], [5, 5, 20]] | [[0, 0], [0, 0]] | 20 | [2, 0] |

## 입출력 예 설명

**입출력 예 #1**

- 3번 킥보드는 배터리가 10%라 추천할 수 없습니다.
- 첫 번째 사용자 (1, 0)과의 거리는 1번 1, 2번 6, 4번 3이므로 1번을 추천합니다.
- 두 번째 사용자 (1, 0)에게는 1번을 이미 추천했으므로, 남은 것 중 가장 가까운 4번(거리 3)을 추천합니다.
- 세 번째 사용자 (5, 5)에게는 2번(거리 3)을 추천합니다.
- 네 번째 사용자에게는 남은 킥보드가 없으므로 0입니다.

**입출력 예 #2**

- 세 킥보드 모두 거리가 2입니다. 배터리가 가장 많은 2번과 3번 중 번호가 작은 2번을 추천합니다.

**입출력 예 #3**

- 1번 킥보드는 배터리가 19%라 추천할 수 없고, 2번은 정확히 20%이므로 추천할 수 있습니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> solution(vector<vector<int>> kickboards, vector<vector<int>> users, int minBattery) {
    int n = kickboards.size();
    vector<bool> taken(n, false);
    vector<int> answer;
    for (auto& u : users) {
        int best = -1;
        long long bestDist = 0;  // 거리는 최대 40억이라 int를 넘는다
        for (int i = 0; i < n; i++) {
            if (taken[i] || kickboards[i][2] < minBattery) continue;
            long long d = llabs((long long)kickboards[i][0] - u[0]) + llabs((long long)kickboards[i][1] - u[1]);
            if (best == -1 || d < bestDist || (d == bestDist && kickboards[i][2] > kickboards[best][2])) {
                best = i;
                bestDist = d;
            }
        }
        if (best == -1) answer.push_back(0);
        else { taken[best] = true; answer.push_back(best + 1); }
    }
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=5000,
                    brute_limit=lambda a: len(a[0]) * len(a[1]) <= 200000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:40] for c in hid[3:11]])
