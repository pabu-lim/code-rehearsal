from collections import defaultdict
import random, string
from common import build

SET, PID = "mobility-1", "taxi-fare"

def fare_fast(t, d):
    f = 4000
    if d > 2000:
        f += ((d - 2000 + 149) // 150) * 100
    hh, mm = map(int, t.split(":"))
    m = hh * 60 + mm
    if m >= 22 * 60 or m < 4 * 60:
        f = f * 12 // 10 // 100 * 100
    return f

def fast(records):
    tot = defaultdict(int)
    for r in records:
        name, t, d = r.split()
        tot[name] += fare_fast(t, int(d))
    return [f"{n} {v}" for n, v in sorted(tot.items(), key=lambda x: (-x[1], x[0]))]

def fare_brute(t, d):
    # 미터 단위로 직접 세기
    f, extra = 4000, 0
    for meter in range(2001, d + 1):
        extra += 1
        if extra == 1:
            f += 100          # 새 150m 구간 시작
        if extra == 150:
            extra = 0
    night = {f"{h:02d}:{m:02d}" for h in list(range(22, 24)) + list(range(0, 4)) for m in range(60)}
    if t in night:
        f = int(f * 1.2 + 1e-9)
        f -= f % 100
    return f

def brute(records):
    names = sorted({r.split()[0] for r in records})
    tot = {n: sum(fare_brute(r.split()[1], int(r.split()[2])) for r in records if r.split()[0] == n) for n in names}
    order = sorted(names, key=lambda n: (-tot[n], n))
    return [f"{n} {tot[n]}" for n in order]

def rand_name(rnd, pool=None):
    if pool: return rnd.choice(pool)
    return "".join(rnd.choice(string.ascii_lowercase) for _ in range(rnd.randint(1, 10)))

def rand_time(rnd):
    edge = ["21:59", "22:00", "03:59", "04:00", "00:00", "23:59", "12:00"]
    if rnd.random() < 0.4: return rnd.choice(edge)
    return f"{rnd.randint(0,23):02d}:{rnd.randint(0,59):02d}"

def rand_dist(rnd, big=False):
    edge = [1, 1999, 2000, 2001, 2149, 2150, 2151, 2300, 2301]
    if rnd.random() < 0.4: return rnd.choice(edge)
    return rnd.randint(1, 100000 if big else 6000)

def gen_records(rnd, n, names):
    return [f"{rnd.choice(names)} {rand_time(rnd)} {rand_dist(rnd)}" for _ in range(n)]

def stress(rnd):
    names = [rand_name(rnd) for _ in range(rnd.randint(1, 4))]
    return (gen_records(rnd, rnd.randint(1, 8), names),)

examples = [
    (["kim 08:10 1500", "lee 23:30 2151", "kim 21:59 3000", "park 03:59 2000"],),
    (["amy 04:00 2300", "bob 22:00 2300"],),
    (["b 12:00 1000", "a 12:00 1000"],),
]
rnd = random.Random(1)
hidden = [
    examples[0], examples[1], examples[2],
    (["solo 12:00 2000"],),
    (["solo 12:00 2001"],),
    (["x 21:59 2150", "y 22:00 2150", "z 03:59 2151", "w 04:00 2151"],),
    (["nightowl 00:00 100000", "nightowl 23:59 1"],),
    (["a 10:00 2150", "b 10:00 2000", "c 10:00 2151"],),
    (["tie 22:30 2000", "tie 09:00 2000", "zed 12:00 4300", "abc 01:00 3150"],),
]
for n, k in [(20, 3), (50, 10), (200, 30), (1000, 5), (1000, 200), (1000, 1000)]:
    names = list({rand_name(rnd) for _ in range(k)})
    hidden.append((gen_records(rnd, n, names),))
# 이름 길이 10, 모든 기록 같은 사람
hidden.append(([f"abcdefghij {rand_time(rnd)} {rand_dist(rnd)}" for _ in range(1000)],))

meta = {"title": "택시 요금 정산", "tags": ["구현", "문자열 파싱", "정렬"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<string>", "name": "solution",
                      "params": [{"name": "records", "type": "vector<string>"}]}}

statement = r'''
## 문제 설명

택시 회사에서 하루 동안의 운행 기록으로 승객별 요금을 정산하려고 합니다. 요금은 다음 규칙으로 계산합니다.

- **기본요금**: 4,000원이며, 처음 **2,000m**까지 포함됩니다.
- **거리 요금**: 2,000m를 넘는 거리는 **150m마다 100원**이 추가됩니다. 150m보다 짧게 남은 거리도 150m로 계산합니다.
  - 예) 2,151m → 초과 151m → 150m 2번 → 4,000 + 200 = 4,200원
- **심야 할증**: 승차 시각이 **22:00 이상이거나 04:00 미만**이면, 위에서 계산한 요금에 **20%를 더한 뒤 100원 미만을 버립니다**.
  - 예) 4,200원 → 5,040원 → 5,000원

운행 기록 `records`의 각 원소는 `"승객이름 승차시각 이동거리"` 형식의 문자열입니다. 한 승객이 여러 번 탈 수 있으며, 승객별 요금은 모든 운행 요금의 합입니다.

승객별 총 요금을 `"승객이름 총요금"` 형식의 문자열로 만들어 **총요금이 많은 순서대로**, 총요금이 같으면 **이름의 사전 순서대로** 담아 return 하도록 solution 함수를 완성해 주세요.

## 제한사항

- 1 ≤ `records`의 길이 ≤ 1,000
- `records`의 원소는 `"승객이름 승차시각 이동거리"` 형식이며, 각 항목은 공백 하나로 구분됩니다.
  - 승객이름은 알파벳 소문자로만 이루어진 길이 1 이상 10 이하의 문자열입니다.
  - 승차시각은 `"HH:MM"` 형식이며 `00:00` 이상 `23:59` 이하입니다.
  - 이동거리는 1 이상 100,000 이하의 정수이며 단위는 m입니다.

## 입출력 예

| records | result |
|---|---|
| ["kim 08:10 1500", "lee 23:30 2151", "kim 21:59 3000", "park 03:59 2000"] | ["kim 8700", "lee 5000", "park 4800"] |
| ["amy 04:00 2300", "bob 22:00 2300"] | ["bob 5000", "amy 4200"] |
| ["b 12:00 1000", "a 12:00 1000"] | ["a 4000", "b 4000"] |

## 입출력 예 설명

**입출력 예 #1**

| 기록 | 계산 | 요금 |
|---|---|---|
| kim 08:10 1500 | 기본요금 | 4,000 |
| lee 23:30 2151 | 4,000 + 200 = 4,200 → 심야 4,200 × 1.2 = 5,040 → 5,000 | 5,000 |
| kim 21:59 3000 | 초과 1,000m → 150m 7번 → 4,000 + 700 | 4,700 |
| park 03:59 2000 | 4,000 → 심야 4,800 | 4,800 |

kim의 총요금은 4,000 + 4,700 = 8,700원입니다.

**입출력 예 #2**

- 04:00에 탄 amy는 심야 할증이 없고, 22:00에 탄 bob은 심야 할증이 붙습니다.

**입출력 예 #3**

- 두 승객의 총요금이 같으므로 이름의 사전 순서대로 담습니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<string> solution(vector<string> records) {
    map<string, long long> total;
    for (const string& r : records) {
        stringstream ss(r);
        string name, t;
        int d;
        ss >> name >> t >> d;
        long long fare = 4000;
        if (d > 2000) fare += (long long)((d - 2000 + 149) / 150) * 100;
        int m = stoi(t.substr(0, 2)) * 60 + stoi(t.substr(3, 2));
        if (m >= 22 * 60 || m < 4 * 60) fare = fare * 12 / 10 / 100 * 100;
        total[name] += fare;
    }
    vector<pair<long long, string>> v;
    for (auto& [name, f] : total) v.push_back({-f, name});
    sort(v.begin(), v.end());
    vector<string> answer;
    for (auto& [f, name] : v) answer.push_back(name + " " + to_string(-f));
    return answer;
}
'''

if __name__ == "__main__":
    build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=3000,
          brute_limit=lambda a: sum(int(r.split()[2]) for r in a[0]) < 3_000_000)
