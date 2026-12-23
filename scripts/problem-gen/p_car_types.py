import random
from collections import defaultdict
from common import build_labeled

SET, PID = "mobility-10", "car-type-segments"

def at_most(cars, k):
    if k <= 0: return 0
    cnt = defaultdict(int); distinct = 0; left = 0; total = 0
    for right, x in enumerate(cars):
        if cnt[x] == 0: distinct += 1
        cnt[x] += 1
        while distinct > k:
            y = cars[left]; cnt[y] -= 1
            if cnt[y] == 0: distinct -= 1
            left += 1
        total += right - left + 1
    return total

def fast(cars, k):
    return at_most(cars, k) - at_most(cars, k - 1)

def brute(cars, k):
    n, total = len(cars), 0
    for i in range(n):
        seen = set()
        for j in range(i, n):
            seen.add(cars[j])
            if len(seen) == k: total += 1
            elif len(seen) > k: break
    return total

def stress(rnd):
    n = rnd.randint(1, 10)
    vals = rnd.choice([[1, 2], [1, 2, 3], [7, 10**9, 5, 3], list(range(1, 11))])
    return ([rnd.choice(vals) for _ in range(n)], rnd.randint(1, n))

def validate(cars, k):
    assert 1 <= len(cars) <= 100000 and all(1 <= x <= 10**9 for x in cars) and 1 <= k <= len(cars)

examples = [
    ([1, 2, 1, 3], 2),
    ([5, 5, 5], 1),
    ([1, 2, 3], 3),
]
rnd = random.Random(1003)
G = 10**9
H = [("예시", examples[0]), ("예시", examples[1]), ("예시/경계-같음", examples[2])]
H += [
    ("최소", ([1], 1)),
    ("최소", ([G], 1)),
    ("경계-같음", ([4, 1, 4, 2], 3)),                  # 차종 수 = k → 전체 구간 포함
    ("경계-초과/빈 결과", ([4, 1, 4, 2], 4)),          # 차종 수보다 1 크면 0
    ("경계-초과/빈 결과", ([1, 1, 2, 2, 3, 3], 4)),
    ("빈 결과", ([9, 9, 9, 9], 2)),
    ("경계-같음", ([1, G, 1, G, 1], 2)),               # 큰 번호의 차종 (배열 인덱스로 쓰면 안 됨)
    ("int 초과", ([7] * 100000, 1)),                    # 5,000,050,000개
    ("int 초과", ([1, 2] * 50000, 2)),
    ("무작위", ([rnd.randint(1, 2) for _ in range(100000)], 1)),
    ("무작위", ([rnd.randint(1, 3) for _ in range(100000)], 2)),
    ("최대", (list(range(1, 100001)), 100000)),          # 모두 다름 → 전체 구간 1개
    ("최대", (list(range(1, 100001)), 1)),               # 길이 1 구간만
    ("최대", ([rnd.randint(1, 1000) for _ in range(100000)], 500)),
]
for (n, vals, k) in [(10, 3, 2), (100, 5, 3), (1000, 20, 10), (10000, 100, 50), (50000, 10, 5), (100000, 50000, 30000)]:
    cars = [rnd.randint(1, vals) for _ in range(n)]
    if rnd.random() < 0.5: cars = [x * 999_983 % G + 1 for x in cars]   # 큰 번호로 바꾸기
    H.append(("무작위", (cars, k)))

meta = {"title": "차종 구간 세기", "tags": ["투 포인터", "해시", "오버플로 주의"], "score": 100, "timeLimitSec": 1,
        "signature": {"returnType": "long long", "name": "solution",
                      "params": [{"name": "cars", "type": "vector<int>"}, {"name": "k", "type": "int"}]}}

statement = r'''
## 문제 설명

고속도로 요금소를 지나간 차량의 차종이 지나간 순서대로 정수 배열 `cars`에 기록되어 있습니다. 같은 수는 같은 차종입니다.

교통 분석팀은 연속으로 지나간 차량들 중에서 **차종이 정확히 `k`가지**인 구간이 몇 개인지 알고 싶습니다. 구간은 `cars`에서 연속된 한 부분으로, 시작 위치나 끝 위치가 다르면 다른 구간입니다.

차종이 정확히 `k`가지인 구간의 개수를 return 하도록 solution 함수를 완성해 주세요.

## 제한사항

- 1 ≤ `cars`의 길이 ≤ 100,000
- 1 ≤ `cars`의 원소 ≤ 1,000,000,000
- 1 ≤ `k` ≤ `cars`의 길이

## 입출력 예

| cars | k | result |
|---|---|---|
| [1, 2, 1, 3] | 2 | 4 |
| [5, 5, 5] | 1 | 6 |
| [1, 2, 3] | 3 | 1 |

## 입출력 예 설명

**입출력 예 #1**

- 차종이 2가지인 구간은 [1, 2], [1, 2, 1], [2, 1], [1, 3]의 4개입니다. [2, 1, 3]은 3가지라 세지 않습니다.

**입출력 예 #2**

- 모든 구간이 1가지 차종이므로 길이 1인 구간 3개, 길이 2인 구간 2개, 길이 3인 구간 1개로 모두 6개입니다.

**입출력 예 #3**

- 3가지 차종이 모두 들어간 구간은 전체 하나뿐입니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

// 차종이 k가지 이하인 구간의 수 (투 포인터)
long long atMost(const vector<int>& cars, int k) {
    if (k <= 0) return 0;
    unordered_map<int, int> cnt;  // 차종 번호가 최대 10억이라 배열 대신 해시
    cnt.reserve(cars.size() * 2);
    long long total = 0;          // 구간 수는 int를 넘을 수 있다
    int distinct = 0, left = 0;
    for (int right = 0; right < (int)cars.size(); right++) {
        if (cnt[cars[right]]++ == 0) distinct++;
        while (distinct > k)
            if (--cnt[cars[left++]] == 0) distinct--;
        total += right - left + 1;
    }
    return total;
}

long long solution(vector<int> cars, int k) {
    return atMost(cars, k) - atMost(cars, k - 1);
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=6000,
                            brute_limit=lambda a: len(a[0]) <= 1500, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])
