import random, string
from datetime import datetime
from common import build_labeled

SET, PID = "mobility-8", "driver-hours"
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]   # 2027년 (윤년 아님)
CUM = [sum(DAYS[:i]) for i in range(12)]

def to_sec(md, hms):
    m, d = map(int, md.split("/")); h, mi, s = map(int, hms.split(":"))
    return ((CUM[m - 1] + d - 1) * 24 + h) * 3600 + mi * 60 + s

def fmt(sec):
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"

def fast(logs, limitHours):
    tot = {}
    for r in logs:
        name, d1, t1, d2, t2 = r.split()
        tot[name] = tot.get(name, 0) + to_sec(d2, t2) - to_sec(d1, t1)
    ok = [(v, n) for n, v in tot.items() if v >= limitHours * 3600]
    ok.sort(key=lambda x: (-x[0], x[1]))
    return [f"{n} {fmt(v)}" for v, n in ok]

def brute(logs, limitHours):
    # 표준 datetime으로 시간 차 계산 (모범 풀이와 다른 방법)
    tot = {}
    for r in logs:
        name, d1, t1, d2, t2 = r.split()
        a = datetime.strptime(f"2027/{d1} {t1}", "%Y/%m/%d %H:%M:%S")
        b = datetime.strptime(f"2027/{d2} {t2}", "%Y/%m/%d %H:%M:%S")
        tot[name] = tot.get(name, 0) + int((b - a).total_seconds())
    names = sorted(tot, key=lambda n: (-tot[n], n))
    out = []
    for n in names:
        if tot[n] >= limitHours * 3600:
            v = tot[n]; out.append(n + " " + "%02d:%02d:%02d" % (v // 3600, v // 60 % 60, v % 60))
    return out

YEAR_SEC = 365 * 86400
def from_sec(x):
    day, rem = divmod(x, 86400)
    m = 0
    while day >= DAYS[m]: day -= DAYS[m]; m += 1
    return f"{m + 1:02d}/{day + 1:02d}", f"{rem // 3600:02d}:{rem % 3600 // 60:02d}:{rem % 60:02d}"

def rec(name, a, b):
    d1, t1 = from_sec(a); d2, t2 = from_sec(b)
    return f"{name} {d1} {t1} {d2} {t2}"

def rand_logs(rnd, n, names, maxdur):
    out = []
    for _ in range(n):
        a = rnd.randrange(0, YEAR_SEC - 1)
        if rnd.random() < 0.2:   # 월말·연말·2월 말 같은 경계 근처에서 시작
            a = max(0, min(YEAR_SEC - 2, rnd.choice([CUM[m] * 86400 for m in range(1, 12)] + [59 * 86400 - 1, YEAR_SEC - 3600]) - rnd.randint(0, 7200)))
        b = min(YEAR_SEC - 1, a + rnd.randint(1, maxdur))
        out.append(rec(rnd.choice(names), a, b))
    return out

def rand_names(rnd, k):
    s = set()
    while len(s) < k: s.add("".join(rnd.choice(string.ascii_lowercase) for _ in range(rnd.randint(1, 10))))
    return sorted(s)

def stress(rnd):
    names = rand_names(rnd, rnd.randint(1, 4))
    logs = rand_logs(rnd, rnd.randint(1, 6), names, rnd.choice([60, 7200, 86400 * 3, 86400 * 40]))
    return (logs, rnd.choice([0, 1, 2, 5, 24, 100, rnd.randint(0, 2000)]))

def validate(logs, limitHours):
    assert 1 <= len(logs) <= 20000 and 0 <= limitHours <= 10_000_000
    for r in logs:
        name, d1, t1, d2, t2 = r.split()
        assert 1 <= len(name) <= 10 and name.islower() and to_sec(d1, t1) < to_sec(d2, t2)

examples = [
    (["kim 01/31 23:00:00 02/01 01:30:00", "lee 03/01 08:00:00 03/01 09:00:00", "kim 12/31 23:59:00 12/31 23:59:59"], 1),
    (["kim 01/31 23:00:00 02/01 01:30:00", "lee 03/01 08:00:00 03/01 09:00:00", "kim 12/31 23:59:00 12/31 23:59:59"], 3),
    (["b 01/01 00:00:00 01/02 00:00:00", "a 02/28 00:00:00 03/01 00:00:00"], 24),
]
rnd = random.Random(801)
H = [("예시/경계-같음", examples[0]), ("예시/빈 결과", examples[1]), ("예시/경계-같음", examples[2])]
H += [
    ("최소", (["a 01/01 00:00:00 01/01 00:00:01"], 0)),
    ("최소/빈 결과", (["a 01/01 00:00:00 01/01 00:00:01"], 1)),
    ("경계-같음", (["z 06/30 23:00:00 07/01 00:00:00"], 1)),
    ("경계-초과", (["z 06/30 23:00:01 07/01 00:00:00"], 1)),          # 1초 모자람
    ("경계-초과", (["z 06/30 22:59:59 07/01 00:00:00"], 1)),          # 1초 넘음
    ("경계-같음", (["x 02/28 23:59:59 03/01 00:00:00", "x 01/01 00:00:00 01/01 00:59:59"], 1)),  # 2월 28일 다음은 3월 1일
    ("경계-같음", (["y 01/01 00:00:00 12/31 23:59:59"], 8759)),        # 1년 거의 전체: 8759시간 59분 59초
    ("경계-초과/빈 결과", (["y 01/01 00:00:00 12/31 23:59:59"], 8760)),
    ("동점", (["bb 05/05 10:00:00 05/05 12:00:00", "a 05/05 10:00:00 05/05 12:00:00", "ab 05/06 10:00:00 05/06 12:00:00"], 2)),
    ("int 초과", (["k 01/01 00:00:00 12/31 23:59:59"] * 100, 0)),      # 합계 31억 초 이상
    # 운행 1,250번 × 8,000시간 = 정확히 10,000,000시간 (360억 초)
    ("int 초과/경계-같음", ([rec("big", 0, 3600 * 8000)] * 1250, 10_000_000)),
    ("int 초과/경계-초과/빈 결과", ([rec("big", 0, 3600 * 8000 - 1)] + [rec("big", 0, 3600 * 8000)] * 1249, 10_000_000)),
    ("빈 결과", (["p 03/03 03:03:03 03/03 04:03:02", "q 04/04 04:04:04 04/04 05:04:03"], 1)),
]
for (n, k, maxdur, lim) in [(10, 3, 86400, 2), (100, 10, 86400 * 2, 24), (1000, 50, 86400 * 5, 200), (5000, 300, 86400, 100),
                            (10000, 2000, 7200, 3), (20000, 5000, 86400 * 30, 5000)]:
    H.append(("무작위", (rand_logs(rnd, n, rand_names(rnd, k), maxdur), lim)))
names = rand_names(rnd, 10)
H.append(("최대/int 초과", (rand_logs(rnd, 20000, names, YEAR_SEC), 10_000_000)))
H.append(("최대/int 초과", (rand_logs(rnd, 20000, names, YEAR_SEC), 100_000)))

meta = {"title": "기사별 운행 시간", "tags": ["시간 계산", "문자열 파싱", "정렬", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<string>", "name": "solution",
                      "params": [{"name": "logs", "type": "vector<string>"}, {"name": "limitHours", "type": "int"}]}}

statement = r'''
## 문제 설명

화물 운송 회사가 2027년 한 해 동안의 운행 기록으로 기사별 총 운행 시간을 계산하려고 합니다.

운행 기록 `logs`의 각 원소는 `"이름 출발날짜 출발시각 도착날짜 도착시각"` 형식의 문자열입니다. 날짜는 `MM/DD`, 시각은 `HH:MM:SS` 형식입니다. 한 번의 운행은 날짜나 달이 바뀌어도 이어질 수 있으며, 운행 시간은 도착 시각에서 출발 시각을 뺀 값입니다.

- 2027년은 윤년이 아니므로 2월은 28일까지입니다.
- 한 기사가 여러 번 운행할 수 있으며, 기사의 총 운행 시간은 모든 운행 시간의 합입니다.

총 운행 시간이 `limitHours`시간 **이상**인 기사들을 찾아 `"이름 총운행시간"` 형식의 문자열로 담아 return 하도록 solution 함수를 완성해 주세요.

- 총운행시간은 `"시:분:초"` 형식이며, 분과 초는 두 자리, 시는 **최소 두 자리**로 씁니다. (예: `"05:03:09"`, `"123:00:00"`)
- 총 운행 시간이 긴 순서대로, 같다면 이름의 사전 순서대로 담습니다.
- 그런 기사가 없다면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `logs`의 길이 ≤ 20,000
- `logs`의 원소는 `"이름 MM/DD HH:MM:SS MM/DD HH:MM:SS"` 형식이며, 각 항목은 공백 하나로 구분됩니다.
  - 이름은 알파벳 소문자로 이루어진 길이 1 이상 10 이하의 문자열입니다.
  - 날짜와 시각은 2027년 안의 올바른 값이며, 도착은 항상 출발보다 늦습니다.
- 0 ≤ `limitHours` ≤ 10,000,000

## 입출력 예

| logs | limitHours | result |
|---|---|---|
| ["kim 01/31 23:00:00 02/01 01:30:00", "lee 03/01 08:00:00 03/01 09:00:00", "kim 12/31 23:59:00 12/31 23:59:59"] | 1 | ["kim 02:30:59", "lee 01:00:00"] |
| ["kim 01/31 23:00:00 02/01 01:30:00", "lee 03/01 08:00:00 03/01 09:00:00", "kim 12/31 23:59:00 12/31 23:59:59"] | 3 | [] |
| ["b 01/01 00:00:00 01/02 00:00:00", "a 02/28 00:00:00 03/01 00:00:00"] | 24 | ["a 24:00:00", "b 24:00:00"] |

## 입출력 예 설명

**입출력 예 #1**

- kim은 1월 31일 23:00부터 2월 1일 01:30까지 2시간 30분, 12월 31일에 59초를 운행해 총 2시간 30분 59초입니다.
- lee는 정확히 1시간을 운행했습니다. 1시간 **이상**이므로 포함합니다.

**입출력 예 #2**

- 총 운행 시간이 3시간 이상인 기사가 없으므로 빈 배열을 return 합니다.

**입출력 예 #3**

- 2027년 2월은 28일까지이므로 a의 운행은 정확히 24시간입니다. b도 24시간이므로 이름의 사전 순서대로 a가 먼저입니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

const int DAYS[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};  // 2027년

long long toSec(const string& md, const string& hms) {
    int m = stoi(md.substr(0, 2)), d = stoi(md.substr(3, 2));
    int h = stoi(hms.substr(0, 2)), mi = stoi(hms.substr(3, 2)), s = stoi(hms.substr(6, 2));
    long long day = d - 1;
    for (int i = 0; i < m - 1; i++) day += DAYS[i];
    return ((day * 24 + h) * 60 + mi) * 60 + s;
}

vector<string> solution(vector<string> logs, int limitHours) {
    map<string, long long> total;  // 합계는 int를 넘을 수 있다
    for (const string& r : logs) {
        stringstream ss(r);
        string name, d1, t1, d2, t2;
        ss >> name >> d1 >> t1 >> d2 >> t2;
        total[name] += toSec(d2, t2) - toSec(d1, t1);
    }
    long long limit = (long long)limitHours * 3600;  // 곱셈도 int를 넘을 수 있다
    vector<pair<long long, string>> v;
    for (auto& [name, sec] : total)
        if (sec >= limit) v.push_back({-sec, name});
    sort(v.begin(), v.end());
    vector<string> answer;
    for (auto& [neg, name] : v) {
        long long sec = -neg;
        char buf[64];
        snprintf(buf, sizeof buf, "%02lld:%02lld:%02lld", sec / 3600, sec % 3600 / 60, sec % 60);
        answer.push_back(name + " " + buf);
    }
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=4000, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:50] for c in hid[3:16]])
