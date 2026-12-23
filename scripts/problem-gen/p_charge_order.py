import heapq, random
from common import build_labeled

SET, PID = "mobility-11", "charge-order"

def fast(c, cars, maxWait):
    n = len(cars)
    order = sorted(range(n), key=lambda i: (cars[i][0], i))
    ends, waiting, wait = [], [], [0] * n     # ends: 충전이 끝나는 시각, waiting: (충전 시간, 도착, 번호)
    i, t = 0, 0
    while i < n or waiting:
        if waiting:                       # 기다리는 차가 있으면 충전기가 모두 찬 상태 → 가장 빨리 끝나는 시각으로
            t = max(t, ends[0])
        else:                             # 기다리는 차가 없으면 다음 도착 시각으로
            t = max(t, cars[order[i]][0])
        while ends and ends[0] <= t: heapq.heappop(ends)
        while i < n and cars[order[i]][0] <= t:
            k = order[i]; heapq.heappush(waiting, (cars[k][1], cars[k][0], k)); i += 1
        while waiting and len(ends) < c:
            d, a, k = heapq.heappop(waiting)
            wait[k] = t - a
            heapq.heappush(ends, t + d)
    return [k + 1 for k in range(n) if wait[k] > maxWait]

def brute(c, cars, maxWait):
    # 1분 단위로 시계를 돌리는 시뮬레이션 (작은 입력에서만)
    n = len(cars)
    remain = [0] * c          # 충전기마다 남은 충전 시간
    started = [None] * n
    t = 0
    while any(s is None for s in started):
        queue = [k for k in range(n) if started[k] is None and cars[k][0] <= t]
        queue.sort(key=lambda k: (cars[k][1], cars[k][0], k))
        for j in range(c):
            if remain[j] == 0 and queue:
                k = queue.pop(0); started[k] = t; remain[j] = cars[k][1]
        t += 1
        remain = [max(0, r - 1) for r in remain]
    return [k + 1 for k in range(n) if started[k] - cars[k][0] > maxWait]

def rand_cars(rnd, n, amax, dmax):
    return [[rnd.randint(0, amax), rnd.randint(1, dmax)] for _ in range(n)]

def stress(rnd):
    n = rnd.randint(1, 7)
    return (rnd.randint(1, 3), rand_cars(rnd, n, rnd.choice([0, 5, 20]), rnd.choice([1, 3, 8])), rnd.choice([0, 1, 2, 5, 10]))

def validate(c, cars, maxWait):
    assert 1 <= c <= 50000 and 1 <= len(cars) <= 50000 and 0 <= maxWait <= 10**9
    assert all(0 <= a <= 10**9 and 1 <= d <= 10**9 for a, d in cars)

examples = [
    (1, [[0, 5], [1, 3], [2, 1]], 3),
    (2, [[0, 5], [1, 3], [2, 1]], 0),
    (1, [[0, 2], [2, 2]], 0),
]
rnd = random.Random(1103)
G = 10**9
H = [("예시/경계-같음", examples[0]), ("예시", examples[1]), ("예시/빈 결과/경계-같음", examples[2])]
H += [
    ("최소/빈 결과", (1, [[0, 1]], 0)),
    ("최소", (1, [[0, 1], [0, 1]], 0)),
    ("경계-같음/빈 결과", (1, [[3, 4], [5, 1]], 2)),             # 대기 2분 = 기준 → 넘지 않음
    ("경계-초과", (1, [[3, 4], [4, 1]], 2)),                     # 대기 3분 > 2분
    ("경계-같음", (1, [[0, 3], [1, 2], [1, 2]], 2)),             # 충전 시간·도착이 같으면 번호 작은 차 먼저 → 3번만 2분 초과
    ("경계-같음", (1, [[0, 3], [2, 2], [1, 2]], 2)),             # 충전 시간이 같으면 먼저 온 차 먼저 → 2번만 2분 초과
    ("경계-초과", (2, [[0, 3], [0, 3], [3, 1], [4, 1]], 0)),     # 3분에 두 충전기가 동시에 빔
    ("빈 결과", (3, [[0, 10], [1, 10], [2, 10]], 0)),             # 충전기가 충분함
    ("빈 결과", (1, [[10, 5], [0, 5], [5, 5]], 0)),               # 도착 순서가 섞여 있어도 기다리지 않음
    ("int 초과/경계-같음", (1, [[0, G]] * 4, G)),                 # 대기 0, 10억(=기준), 20억, 30억 분 → [3, 4]
    ("int 초과", (1, [[0, G]] * 50000, G)),                       # 대기 시간 최대 약 5×10^13
    ("int 초과/경계-초과", (1, [[0, G], [0, G], [0, G], [G, G]], G)),  # 셋째 차는 20억~30억 분 충전, 넷째 차는 30억 분에 시작 (대기 20억 분)
    ("int 초과", (1, [[a, d] for a, d in zip(sorted(random.Random(7).sample(range(0, G), 40)), [G - i for i in range(40)])], G)),
    ("최대", (50000, rand_cars(rnd, 50000, G, G), 0)),
    ("최대/int 초과", (7, rand_cars(rnd, 49980, 10**6, 10**5) + [[10**6, G]] * 20, 10**9)),
]
for (c, n, amax, dmax, mw) in [(1, 10, 20, 5, 3), (2, 100, 500, 30, 20), (3, 1000, 10**4, 100, 100), (10, 5000, 10**5, 1000, 500),
                               (100, 10000, 10**6, 10**4, 1000), (1000, 20000, G, 10**7, 10**6)]:
    H.append(("무작위", (c, rand_cars(rnd, n, amax, dmax), mw)))

meta = {"title": "충전 순서", "tags": ["우선순위 큐", "시뮬레이션", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<int>", "name": "solution",
                      "params": [{"name": "c", "type": "int"}, {"name": "cars", "type": "vector<vector<int>>"},
                                 {"name": "maxWait", "type": "int"}]}}

statement = r'''
## 문제 설명

전기차 충전소에 충전기 `c`대가 있습니다. 충전하러 오는 차들의 정보가 `cars`로 주어지며, `cars[i]` = `[arrival, duration]`은 `i + 1`번 차가 `arrival`분에 도착하고 충전하는 데 `duration`분이 걸린다는 뜻입니다.

충전소는 다음 규칙으로 충전기를 배정합니다.

- 비어 있는 충전기가 있고 기다리는 차가 있으면 바로 한 대를 배정합니다. 차가 충전기를 쓰는 동안 다른 차는 그 충전기를 쓸 수 없습니다.
- 기다리는 차가 여러 대라면 **충전 시간이 가장 짧은 차**를 먼저 배정합니다. 충전 시간이 같으면 먼저 도착한 차, 그것도 같으면 번호가 작은 차를 먼저 배정합니다.
- 같은 시각에 충전이 끝나는 차와 도착하는 차가 있으면, 충전이 끝난 차가 먼저 충전기를 비우고 도착한 차가 대기에 들어간 뒤에 배정합니다.

차의 **대기 시간**은 충전을 시작한 시각에서 도착한 시각을 뺀 값입니다. 대기 시간이 `maxWait`분을 **넘은** 차들의 번호를 오름차순으로 담아 return 하도록 solution 함수를 완성해 주세요. 그런 차가 없다면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `c` ≤ 50,000
- 1 ≤ `cars`의 길이 ≤ 50,000
  - 0 ≤ `arrival` ≤ 1,000,000,000
  - 1 ≤ `duration` ≤ 1,000,000,000
  - `cars`는 도착 시각 순서로 정렬되어 있지 않을 수 있습니다.
- 0 ≤ `maxWait` ≤ 1,000,000,000

## 입출력 예

| c | cars | maxWait | result |
|---|---|---|---|
| 1 | [[0, 5], [1, 3], [2, 1]] | 3 | [2] |
| 2 | [[0, 5], [1, 3], [2, 1]] | 0 | [3] |
| 1 | [[0, 2], [2, 2]] | 0 | [] |

## 입출력 예 설명

**입출력 예 #1**

- 1번 차가 0분부터 5분까지 충전합니다. 5분에는 2번 차(3분)와 3번 차(1분)가 기다리고 있으므로 충전 시간이 짧은 3번 차가 먼저 5분부터 6분까지 충전하고, 2번 차는 6분에 시작합니다.
- 대기 시간은 1번 0분, 2번 5분, 3번 3분입니다. 3분을 넘은 차는 2번뿐입니다. (3번 차는 정확히 3분이라 넘지 않았습니다)

**입출력 예 #2**

- 1번 차는 0분에, 2번 차는 1분에 각각 다른 충전기에서 시작합니다. 3번 차는 2분에 와서 2번 차가 끝나는 4분까지 2분 기다립니다.

**입출력 예 #3**

- 1번 차가 2분에 충전을 끝내고, 같은 시각에 도착한 2번 차가 바로 충전을 시작하므로 대기 시간은 0분입니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> solution(int c, vector<vector<int>> cars, int maxWait) {
    int n = cars.size();
    vector<int> order(n);
    iota(order.begin(), order.end(), 0);
    sort(order.begin(), order.end(), [&](int a, int b) {
        return cars[a][0] != cars[b][0] ? cars[a][0] < cars[b][0] : a < b;
    });
    priority_queue<long long, vector<long long>, greater<>> ends;  // 충전이 끝나는 시각
    // 대기열: (충전 시간, 도착 시각, 번호)가 작은 차부터
    priority_queue<tuple<int, int, int>, vector<tuple<int, int, int>>, greater<>> waiting;
    vector<long long> wait(n, 0);  // 대기 시간은 int를 넘을 수 있다
    long long t = 0;
    int i = 0;
    while (i < n || !waiting.empty()) {
        if (!waiting.empty()) t = max(t, ends.top());           // 충전기가 모두 찼다 → 가장 빠른 종료 시각으로
        else t = max(t, (long long)cars[order[i]][0]);          // 기다리는 차가 없다 → 다음 도착 시각으로
        while (!ends.empty() && ends.top() <= t) ends.pop();     // 끝난 충전기를 먼저 비운다
        while (i < n && cars[order[i]][0] <= t) {                // 그다음 도착한 차를 대기열에
            int k = order[i++];
            waiting.push({cars[k][1], cars[k][0], k});
        }
        while (!waiting.empty() && (int)ends.size() < c) {       // 빈 충전기에 배정
            auto [d, a, k] = waiting.top(); waiting.pop();
            wait[k] = t - a;
            ends.push(t + d);
        }
    }
    vector<int> answer;
    for (int k = 0; k < n; k++)
        if (wait[k] > maxWait) answer.push_back(k + 1);
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=6000,
                            brute_limit=lambda a: len(a[1]) <= 12 and max(x for x, _ in a[1]) + sum(d for _, d in a[1]) <= 3000, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:40] for c in hid])
