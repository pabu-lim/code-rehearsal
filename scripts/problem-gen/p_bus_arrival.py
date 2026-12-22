import random
from common import build

SET, PID = "mobility-3", "bus-arrival"

def tm(s):
    h, m = map(int, s.split(":")); return h * 60 + m

def fast(buses, now):
    t = tm(now)
    out = []
    for b in buses:
        route, first, last, iv = b.split()
        f, l, iv = tm(first), tm(last), int(iv)
        if t <= f:
            nxt = f
        else:
            k = (t - f + iv - 1) // iv
            nxt = f + k * iv
        if nxt <= l:
            out.append((nxt - t, route))
    out.sort()
    return [f"{r} {'곧 도착' if d == 0 else str(d) + '분'}" for d, r in out]

def brute(buses, now):
    t = tm(now)
    out = []
    for b in buses:
        route, first, last, iv = b.split()
        cur = tm(first)
        while cur < t:
            cur += int(iv)
        if cur <= tm(last):
            out.append((cur - t, route))
    out = sorted(out, key=lambda x: (x[0], x[1]))
    res = []
    for d, r in out:
        res.append(r + " " + ("곧 도착" if d == 0 else f"{d}분"))
    return res

def hm(x): return f"{x // 60:02d}:{x % 60:02d}"

def rand_route(rnd, used):
    while True:
        kind = rnd.random()
        if kind < 0.6: r = str(rnd.randint(1, 9999))
        elif kind < 0.8: r = rnd.choice("NMG") + str(rnd.randint(1, 99))
        else: r = rnd.choice(["A", "B", "BX", "M"]) + str(rnd.randint(1, 999))
        if r not in used: used.add(r); return r

def rand_buses(rnd, n, now_m):
    used, out = set(), []
    for _ in range(n):
        f = rnd.randint(0, 1439)
        if rnd.random() < 0.3: f = max(0, min(1439, now_m + rnd.randint(-30, 30)))
        l = rnd.randint(f, 1439)
        iv = rnd.choice([1, 5, 7, 10, 12, 15, 20, 30, 45, 60, 90, 120, 180, rnd.randint(1, 180)])
        if rnd.random() < 0.2: l = f + ((l - f) // iv) * iv   # 막차가 배차 간격에 딱 맞는 경우
        out.append(f"{rand_route(rnd, used)} {hm(f)} {hm(l)} {iv}")
    return out

def stress(rnd):
    now = rnd.randint(0, 1439)
    return (rand_buses(rnd, rnd.randint(1, 6), now), hm(now))

examples = [
    (["101 05:30 23:00 15", "9 06:00 22:00 20", "N13 23:30 23:59 10", "7 05:00 08:00 30"], "21:58"),
    (["A1 10:00 10:00 5"], "10:00"),
    (["5 06:00 07:00 30"], "07:01"),
]
rnd = random.Random(301)
hidden = list(examples)
hidden += [
    (["1 00:00 23:59 1"], "23:59"),
    (["1 00:00 23:59 1"], "00:00"),
    (["2 00:00 23:58 2"], "23:59"),
    (["3 12:00 13:00 180"], "11:00"),
    (["3 12:00 13:00 180"], "12:01"),
    (["10 08:00 09:00 7", "9 08:00 09:00 7", "100 08:00 09:00 7", "09 08:00 09:00 7"], "08:15"),
    (["M5 06:00 23:00 13", "M50 06:00 23:00 13", "M6 06:00 23:00 13"], "06:00"),
    (["7 05:00 05:00 60", "8 23:59 23:59 1"], "05:00"),
    (["7 05:00 05:00 60", "8 23:59 23:59 1"], "05:01"),
]
for n in [5, 10, 30, 60, 100, 100, 100]:
    now = rnd.randint(0, 1439)
    hidden.append((rand_buses(rnd, n, now), hm(now)))

meta = {"title": "버스 도착 안내", "tags": ["구현", "시간 계산", "정렬"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<string>", "name": "solution",
                      "params": [{"name": "buses", "type": "vector<string>"}, {"name": "now", "type": "string"}]}}

statement = r'''
## 문제 설명

정류장 전광판에 노선별로 다음 버스가 도착하기까지 남은 시간을 보여 주려고 합니다.

노선 정보 `buses`의 각 원소는 `"노선번호 첫차 막차 배차간격"` 형식의 문자열입니다. 버스는 이 정류장에 **첫차 시각**에 처음 도착하고, 그 뒤로 **배차간격**(분)마다 도착합니다. 도착 시각이 **막차 시각을 넘으면** 더 이상 오지 않습니다.

- 예) `"101 05:30 06:00 20"` → 05:30, 05:50에 도착하고, 06:10은 막차 시각(06:00)을 넘으므로 오지 않습니다.

현재 시각 `now`를 기준으로, 노선마다 **지금 이후(지금 포함) 가장 먼저 도착하는 버스**까지 남은 시간을 구합니다.

- 남은 시간이 0분이면 `"노선번호 곧 도착"`, 그 외에는 `"노선번호 N분"` 형식으로 나타냅니다.
- 오늘 더 이상 오는 버스가 없는 노선은 표시하지 않습니다.
- **남은 시간이 짧은 순서**로, 남은 시간이 같으면 **노선번호의 사전 순서**로 정렬합니다. (노선번호는 문자열로 비교합니다. 예: `"101"`이 `"9"`보다 앞)

전광판에 표시할 문자열을 순서대로 담아 return 하도록 solution 함수를 완성해 주세요. 표시할 노선이 없다면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `buses`의 길이 ≤ 100
- `buses`의 원소는 `"노선번호 첫차 막차 배차간격"` 형식이며, 각 항목은 공백 하나로 구분됩니다.
  - 노선번호는 알파벳 대문자와 숫자로 이루어진 길이 1 이상 5 이하의 문자열이며, 서로 다릅니다.
  - 첫차와 막차는 `"HH:MM"` 형식이며 `00:00` 이상 `23:59` 이하, 첫차 ≤ 막차입니다.
  - 배차간격은 1 이상 180 이하의 정수입니다.
- `now`는 `"HH:MM"` 형식이며 `00:00` 이상 `23:59` 이하입니다. 날짜가 바뀌는 경우는 생각하지 않습니다.

## 입출력 예

| buses | now | result |
|---|---|---|
| ["101 05:30 23:00 15", "9 06:00 22:00 20", "N13 23:30 23:59 10", "7 05:00 08:00 30"] | "21:58" | ["101 2분", "9 2분", "N13 92분"] |
| ["A1 10:00 10:00 5"] | "10:00" | ["A1 곧 도착"] |
| ["5 06:00 07:00 30"] | "07:01" | [] |

## 입출력 예 설명

**입출력 예 #1**

- 101번: 05:30부터 15분마다 도착하므로 22:00에 도착합니다. 2분 남았습니다.
- 9번: 06:00부터 20분마다 도착하므로 22:00에 도착하며, 막차 시각과 같으므로 도착합니다. 2분 남았습니다.
- N13번: 첫차가 23:30이므로 92분 남았습니다.
- 7번: 막차 시각(08:00)이 지났으므로 표시하지 않습니다.
- 101번과 9번은 남은 시간이 같으므로 노선번호의 사전 순서대로 `"101"`이 앞에 옵니다.

**입출력 예 #2**

- 10:00에 첫차이자 막차가 도착하므로 `"A1 곧 도착"`입니다.

**입출력 예 #3**

- 07:00 버스가 마지막이므로 표시할 노선이 없습니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

int toMin(const string& s) { return stoi(s.substr(0, 2)) * 60 + stoi(s.substr(3, 2)); }

vector<string> solution(vector<string> buses, string now) {
    int t = toMin(now);
    vector<pair<int, string>> board;
    for (const string& b : buses) {
        stringstream ss(b);
        string route, first, last;
        int iv;
        ss >> route >> first >> last >> iv;
        int f = toMin(first), l = toMin(last);
        int next = f;
        if (t > f) next = f + (t - f + iv - 1) / iv * iv;
        if (next <= l) board.push_back({next - t, route});
    }
    sort(board.begin(), board.end());
    vector<string> answer;
    for (auto& [d, route] : board)
        answer.push_back(route + " " + (d == 0 ? string("곧 도착") : to_string(d) + "분"));
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=5000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"][:3] for c in hid[3:12]])
