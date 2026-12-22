import random
from fractions import Fraction
from common import build

SET, PID = "mobility-4", "section-speed"

def sec(s):
    h, m, x = map(int, s.split(":")); return h * 3600 + m * 60 + x

def fast(records, length, limit):
    entered = {}
    bad = set()
    for r in records:
        t, car, kind = r.split()
        if kind == "IN":
            entered[car] = sec(t)
        else:
            d = sec(t) - entered.pop(car)
            # 평균 속도(km/h) = length / 1000 / (d / 3600) > limit  ⇔  length * 3600 > limit * 1000 * d
            if length * 3600 > limit * 1000 * d:
                bad.add(car)
    return sorted(bad)

def brute(records, length, limit):
    bad = []
    for i, r in enumerate(records):
        t, car, kind = r.split()
        if kind != "IN": continue
        for j in range(i + 1, len(records)):
            t2, car2, kind2 = records[j].split()
            if car2 == car:
                if kind2 == "OUT":
                    speed = Fraction(length, 1000) / Fraction(sec(t2) - sec(t), 3600)
                    if speed > limit and car not in bad: bad.append(car)
                break
    return sorted(bad, key=lambda s: s.encode("utf-8"))

HANGUL = "가나다라마거너더러머버서어저고노도로모보소오조구누두루무부수우주하허호배"

def rand_car(rnd, used):
    while True:
        c = f"{rnd.randint(1, 999) if rnd.random() < 0.5 else rnd.randint(10, 99)}{rnd.choice(HANGUL)}{rnd.randint(1000, 9999)}"
        if c not in used: used.add(c); return c

def hms(x): return f"{x // 3600:02d}:{x % 3600 // 60:02d}:{x % 60:02d}"

def gen_log(rnd, ncars, max_pass, length, limit, day=(0, 86399)):
    used, events = set(), []
    # 제한 속도와 딱 같은 통과 시간 (정수로 나누어떨어지면)
    exact = length * 3600 / (limit * 1000)
    for _ in range(ncars):
        car = rand_car(rnd, used)
        t = rnd.randint(day[0], day[0] + (day[1] - day[0]) // 3)
        for _ in range(rnd.randint(1, max_pass)):
            if t >= day[1] - 2: break
            r = rnd.random()
            if r < 0.15 and exact == int(exact) and exact >= 1: dur = int(exact)
            elif r < 0.3 and exact >= 2: dur = max(1, int(exact) + rnd.choice([-1, 1]))
            else: dur = max(1, int(exact * rnd.uniform(0.5, 2.0)))
            if t + dur > day[1]: break
            events.append((t, car, "IN"))
            if rnd.random() < 0.08:  # 아직 구간 안에 있는 차 (OUT 없음)
                break
            events.append((t + dur, car, "OUT"))
            t = t + dur + rnd.randint(1, 3600)
    events.sort(key=lambda e: e[0])
    return [f"{hms(t)} {c} {k}" for t, c, k in events]

def stress(rnd):
    length = rnd.choice([100, 500, 1000, 2000, rnd.randint(1, 5000)])
    limit = rnd.choice([30, 50, 60, 80, 100, rnd.randint(1, 200)])
    return (gen_log(rnd, rnd.randint(1, 4), 3, length, limit), length, limit)

examples = [
    (["08:00:00 12가3456 IN", "08:00:10 34나5678 IN", "08:01:00 12가3456 OUT", "08:01:22 34나5678 OUT", "08:02:00 12가3456 IN"], 2000, 100),
    (["10:00:00 1가1111 IN", "10:01:00 1가1111 OUT"], 1000, 60),
    (["09:00:00 99허9999 IN", "09:01:00 99허9999 OUT", "09:30:00 99허9999 IN", "09:30:20 99허9999 OUT",
      "09:31:00 5다1234 IN", "09:31:30 5다1234 OUT"], 500, 50),
]
rnd = random.Random(401)
hidden = list(examples)
hidden += [
    (["00:00:00 1가1000 IN", "00:00:01 1가1000 OUT"], 1, 3),       # 1m를 1초 → 3.6km/h > 3
    (["00:00:00 1가1000 IN", "00:00:01 1가1000 OUT"], 1, 4),
    (["23:59:58 1가1000 IN", "23:59:59 1가1000 OUT"], 100000, 200),
    (["12:00:00 2나2000 IN", "12:00:36 2나2000 OUT"], 1000, 100),  # 정확히 100km/h → 아님
    (["12:00:00 2나2000 IN", "12:00:35 2나2000 OUT"], 1000, 100),
    (["07:00:00 3다3000 IN", "07:00:30 3다3000 OUT", "07:10:00 3다3000 IN", "07:10:10 3다3000 OUT"], 300, 50),
    (["07:00:00 3다3000 IN", "07:00:05 4라4000 IN", "07:00:05 3다3000 OUT", "07:00:06 4라4000 OUT"], 100, 100),
    (["06:00:00 100가1234 IN", "06:00:00 99가1234 IN", "06:00:10 100가1234 OUT", "06:00:10 99가1234 OUT"], 1000, 1),
    (["06:00:00 11허1111 IN", "06:00:00 11가1111 IN", "06:00:10 11허1111 OUT", "06:00:10 11가1111 OUT"], 1000, 1),
    (["05:00:00 7가7777 IN"], 100, 1),
]
for (ncars, mp, length, limit) in [(5, 2, 2000, 100), (20, 3, 1500, 80), (100, 4, 3000, 110), (500, 5, 777, 60),
                                   (2000, 5, 12345, 90), (5000, 5, 2000, 100), (9000, 2, 500, 30), (100, 3, 1, 1)]:
    hidden.append((gen_log(rnd, ncars, mp, length, limit), length, limit))
for _c in hidden:
    assert 1 <= len(_c[0]) <= 30000, len(_c[0])

meta = {"title": "구간 단속", "tags": ["구현", "문자열 파싱", "해시맵"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<string>", "name": "solution",
                      "params": [{"name": "records", "type": "vector<string>"}, {"name": "length", "type": "int"},
                                 {"name": "limit", "type": "int"}]}}

statement = r'''
## 문제 설명

고속도로의 **구간 단속** 시스템은 구간 시작 지점과 끝 지점에 있는 카메라로 차량이 구간을 지나는 데 걸린 시간을 재고, 구간의 **평균 속도**가 제한 속도를 넘은 차량을 찾습니다.

카메라 기록 `records`의 각 원소는 `"HH:MM:SS 차량번호 IN"` 또는 `"HH:MM:SS 차량번호 OUT"` 형식의 문자열입니다. `IN`은 구간에 들어온 시각, `OUT`은 구간을 빠져나간 시각입니다.

- 구간의 길이는 `length`미터, 제한 속도는 시속 `limit`km입니다.
- 한 번 구간을 지날 때의 평균 속도는 (구간 길이) ÷ (`OUT` 시각 − `IN` 시각)입니다. 이 값이 제한 속도보다 **큰** 경우만 단속합니다. 제한 속도와 같으면 단속하지 않습니다.
- 같은 차량이 하루에 여러 번 구간을 지날 수 있으며, 한 번이라도 단속되면 단속 대상입니다.
- 기록이 끝날 때까지 `OUT` 기록이 없는 차량(아직 구간 안에 있는 차량)의 마지막 `IN`은 판단하지 않습니다.

단속 대상 차량번호를 **사전 순서**로 정렬해 담아 return 하도록 solution 함수를 완성해 주세요. 단속 대상이 없다면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `records`의 길이 ≤ 30,000
- `records`의 원소는 `"HH:MM:SS 차량번호 IN"` 또는 `"HH:MM:SS 차량번호 OUT"` 형식이며, 각 항목은 공백 하나로 구분됩니다.
  - 시각은 `00:00:00` 이상 `23:59:59` 이하이며, `records`는 시각 순서로 정렬되어 있습니다. 같은 시각의 기록이 여러 개 있을 수 있습니다.
  - 차량번호는 숫자 2~3자리, 한글 1글자, 숫자 4자리를 이어 붙인 문자열입니다. (예: `"12가3456"`, `"123호4567"`)
  - 각 차량의 기록은 `IN`, `OUT`, `IN`, `OUT`, … 순서로 번갈아 나오며 `IN`으로 시작합니다. 같은 차량의 `OUT` 시각은 직전 `IN` 시각보다 1초 이상 늦습니다.
- 1 ≤ `length` ≤ 100,000
- 1 ≤ `limit` ≤ 200
- 차량번호의 사전 순서는 문자열 비교 결과를 따릅니다. (C++ `string`의 `<` 비교)

## 입출력 예

| records | length | limit | result |
|---|---|---|---|
| ["08:00:00 12가3456 IN", "08:00:10 34나5678 IN", "08:01:00 12가3456 OUT", "08:01:22 34나5678 OUT", "08:02:00 12가3456 IN"] | 2000 | 100 | ["12가3456"] |
| ["10:00:00 1가1111 IN", "10:01:00 1가1111 OUT"] | 1000 | 60 | [] |
| ["09:00:00 99허9999 IN", "09:01:00 99허9999 OUT", "09:30:00 99허9999 IN", "09:30:20 99허9999 OUT", "09:31:00 5다1234 IN", "09:31:30 5다1234 OUT"] | 500 | 50 | ["5다1234", "99허9999"] |

## 입출력 예 설명

**입출력 예 #1**

- 12가3456은 2,000m를 60초에 지났으므로 시속 120km로 단속 대상입니다. 08:02:00의 `IN`은 아직 `OUT`이 없어 판단하지 않습니다.
- 34나5678은 72초에 지났으므로 정확히 시속 100km입니다. 제한 속도와 같으므로 단속하지 않습니다.

**입출력 예 #2**

- 1,000m를 60초에 지났으므로 시속 60km로, 제한 속도와 같아 단속하지 않습니다.

**입출력 예 #3**

- 99허9999는 첫 통과가 시속 30km, 두 번째 통과가 시속 90km이므로 단속 대상입니다.
- 5다1234는 500m를 30초에 지났으므로 시속 60km로 단속 대상입니다.
- 사전 순서로 정렬하면 `"5다1234"`가 `"99허9999"`보다 앞입니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

int toSec(const string& s) {
    return stoi(s.substr(0, 2)) * 3600 + stoi(s.substr(3, 2)) * 60 + stoi(s.substr(6, 2));
}

vector<string> solution(vector<string> records, int length, int limit) {
    unordered_map<string, int> entered;
    set<string> caught;
    for (const string& r : records) {
        stringstream ss(r);
        string t, car, kind;
        ss >> t >> car >> kind;
        if (kind == "IN") {
            entered[car] = toSec(t);
        } else {
            long long d = toSec(t) - entered[car];
            // 평균 속도 = (length / 1000) / (d / 3600) > limit  ⇔  length * 3600 > limit * 1000 * d
            if ((long long)length * 3600 > (long long)limit * 1000 * d) caught.insert(car);
        }
    }
    return vector<string>(caught.begin(), caught.end());
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=4000,
                    brute_limit=lambda a: len(a[0]) <= 3000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:60] for c in hid[3:13]])
    print("records 수:", [len(c["input"][0]) for c in hid[13:]])
