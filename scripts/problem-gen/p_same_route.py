import random, string
from collections import Counter
from common import build_labeled

SET, PID = "mobility-9", "same-route"

def fast(trips):
    cnt = Counter()
    for t in trips:
        s = tuple(t.split("-"))
        cnt[min(s, s[::-1])] += 1
    return sum(c * (c - 1) // 2 for c in cnt.values())

def brute(trips):
    # 모든 쌍을 직접 비교 (정방향 또는 역방향이 같으면 같은 노선)
    seqs = [t.split("-") for t in trips]
    n = 0
    for i in range(len(seqs)):
        for j in range(i + 1, len(seqs)):
            if seqs[i] == seqs[j] or seqs[i] == list(reversed(seqs[j])): n += 1
    return n

def rand_stop(rnd, pool=None):
    if pool: return rnd.choice(pool)
    return "".join(rnd.choice(string.ascii_uppercase + string.digits) for _ in range(rnd.randint(1, 10)))

def rand_trip(rnd, pool, maxlen):
    s = [rand_stop(rnd, pool) for _ in range(rnd.randint(1, maxlen))]
    if rnd.random() < 0.3: s = s[::-1]
    return "-".join(s)

def stress(rnd):
    pool = [rand_stop(rnd) for _ in range(rnd.randint(1, 3))]
    return ([rand_trip(rnd, pool, 3) for _ in range(rnd.randint(1, 8))],)

def validate(trips):
    assert 1 <= len(trips) <= 100000 and sum(len(t) for t in trips) <= 1_000_000
    for t in trips:
        st = t.split("-")
        assert 1 <= len(st) <= 20 and all(1 <= len(x) <= 10 and all(c in string.ascii_uppercase + string.digits for c in x) for x in st)

examples = [
    (["A-B-C", "C-B-A", "A-B", "B-A", "A-C-B"],),
    (["SEOUL", "SEOUL", "SEOUL"],),
    (["A-B-C", "A-B-C-D", "B-C-A"],),
]
rnd = random.Random(901)
H = [("예시/경계-같음", examples[0]), ("예시", examples[1]), ("예시/빈 결과/경계-초과", examples[2])]
H += [
    ("최소/빈 결과", (["A"],)),
    ("최소", (["A", "A"],)),
    ("경계-같음", (["A-B-A", "A-B-A"],)),                       # 거꾸로 해도 같은 노선 (한 번만 셈)
    ("경계-같음", (["X1-Y2-Z3", "Z3-Y2-X1", "X1-Y2-Z3"],)),     # 3개가 모두 같은 노선 → 3쌍
    ("경계-초과/빈 결과", (["A-B", "A-B-B"],)),                 # 정류장이 하나 더 있으면 다른 노선
    ("경계-초과/빈 결과", (["AB-C", "A-BC"],)),                 # 이어 붙이면 같은 글자지만 다른 노선
    ("경계-초과/빈 결과", (["A-B-C", "B-A-C", "A-C-B"],)),      # 같은 정류장, 다른 순서
    ("빈 결과", (["P-Q", "Q-R", "R-P"],)),
    ("int 초과", (["A-B"] * 100000,)),                          # 49억 9995만 쌍
    ("int 초과", (["A-B"] * 35000 + ["B-A"] * 35000,)),          # 7만 개가 모두 같은 노선 → 24억여 쌍
    ("int 초과/경계-같음", (["Q"] * 65536 + ["W"] * 1,)),       # 65536개 → 2,147,450,880쌍 (int 최댓값 근처)
    ("int 초과", (["Q"] * 65537,)),                             # 2,147,516,416쌍 > int 최댓값
]
for (n, npool, maxlen) in [(10, 3, 3), (100, 5, 4), (1000, 10, 5), (5000, 30, 6), (20000, 6, 4), (10000, 1000, 3)]:
    pool = [rand_stop(rnd) for _ in range(npool)]
    H.append(("무작위", ([rand_trip(rnd, pool, maxlen) for _ in range(n)],)))
pool = ["S1", "S2", "S3", "S4"]
H.append(("최대/int 초과", ([rand_trip(rnd, pool, 2) for _ in range(100000)],)))

meta = {"title": "같은 노선 찾기", "tags": ["해시", "문자열 파싱", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "long long", "name": "solution",
                      "params": [{"name": "trips", "type": "vector<string>"}]}}

statement = r'''
## 문제 설명

버스 회사가 기사들이 제출한 운행 경로를 정리하다가, 사실상 같은 노선이 중복으로 등록된 것을 발견했습니다.

운행 경로 `trips`의 각 원소는 지나간 정류장 이름을 순서대로 `-`로 이어 붙인 문자열입니다. (예: `"SEOUL-SUWON-OSAN"`)

두 경로는 다음 중 하나이면 **같은 노선**입니다.

- 정류장 순서가 완전히 같다.
- 한 경로를 거꾸로 읽은 순서가 다른 경로와 완전히 같다. (예: `"A-B-C"`와 `"C-B-A"`)

정류장의 종류가 같더라도 순서가 다르거나 정류장 수가 다르면 다른 노선입니다.

`trips`에서 서로 다른 두 경로를 고르는 방법 중, 두 경로가 **같은 노선인 경우의 수**를 return 하도록 solution 함수를 완성해 주세요. (i번째와 j번째 경로를 고르는 것과 j번째와 i번째를 고르는 것은 같은 방법입니다)

## 제한사항

- 1 ≤ `trips`의 길이 ≤ 100,000
- 모든 `trips[i]`의 길이의 합 ≤ 1,000,000
- 각 경로의 정류장 수는 1 이상 20 이하입니다.
- 정류장 이름은 알파벳 대문자와 숫자로 이루어진 길이 1 이상 10 이하의 문자열입니다.

## 입출력 예

| trips | result |
|---|---|
| ["A-B-C", "C-B-A", "A-B", "B-A", "A-C-B"] | 2 |
| ["SEOUL", "SEOUL", "SEOUL"] | 3 |
| ["A-B-C", "A-B-C-D", "B-C-A"] | 0 |

## 입출력 예 설명

**입출력 예 #1**

- `"A-B-C"`와 `"C-B-A"`, `"A-B"`와 `"B-A"`가 각각 같은 노선입니다. `"A-C-B"`는 정류장 순서가 달라 다른 노선입니다.

**입출력 예 #2**

- 세 경로가 모두 같으므로 두 개를 고르는 방법 3가지가 모두 같은 노선입니다.

**입출력 예 #3**

- 정류장 수가 다르거나 순서가 달라 같은 노선이 없습니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

long long solution(vector<string> trips) {
    unordered_map<string, long long> cnt;
    for (const string& t : trips) {
        vector<string> stops;
        stringstream ss(t);
        string s;
        while (getline(ss, s, '-')) stops.push_back(s);
        string fwd, bwd;
        for (size_t i = 0; i < stops.size(); i++) {
            fwd += (i ? "-" : "") + stops[i];
            bwd += (i ? "-" : "") + stops[stops.size() - 1 - i];
        }
        cnt[min(fwd, bwd)]++;  // 정방향·역방향 중 작은 쪽을 대표로
    }
    long long answer = 0;
    for (auto& [key, c] : cnt) answer += c * (c - 1) / 2;  // c가 크면 int로는 넘친다
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=6000,
                            brute_limit=lambda a: len(a[0]) <= 1500, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])
