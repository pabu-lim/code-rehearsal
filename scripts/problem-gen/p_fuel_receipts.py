import random, string
from fractions import Fraction
from common import build_labeled

SET, PID = "mobility-11", "fuel-receipts"

def tenths(s):
    if "." in s:
        a, b = s.split(".")
        return int(a) * 10 + int(b)
    return int(s) * 10

def fast(receipts, month, budget):
    tot = {}
    for r in receipts:
        date, car, liters, price = r.split("|")
        if date[:7] != month: continue
        tot[car] = tot.get(car, 0) + tenths(liters) * int(price) // 10
    ok = sorted(((v, c) for c, v in tot.items() if v > budget), key=lambda x: (-x[0], x[1]))
    return [c for _, c in ok]

def brute(receipts, month, budget):
    # 분수로 정확히 계산 (모범 풀이와 다른 방법)
    y, m = month.split("-")
    tot = {}
    for r in receipts:
        parts = r.split("|")
        yy, mm, dd = parts[0].split("-")
        if (yy, mm) != (y, m): continue
        amount = Fraction(parts[2]) * int(parts[3])
        tot[parts[1]] = tot.get(parts[1], 0) + (amount.numerator // amount.denominator)
    return sorted([c for c in tot if tot[c] > budget], key=lambda c: (-tot[c], c))

def rand_car(rnd, used=None):
    while True:
        c = "".join(rnd.choice(string.ascii_uppercase + string.digits) for _ in range(rnd.randint(1, 10)))
        if used is None or c not in used:
            if used is not None: used.add(c)
            return c

DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
def rand_date(rnd, years, months):
    y = rnd.choice(years); m = rnd.choice(months)
    return f"{y}-{m:02d}-{rnd.randint(1, DAYS[m - 1]):02d}"

def rand_liters(rnd, maxl):
    t = rnd.randint(1, maxl * 10)
    form = rnd.random()
    if t % 10 == 0 and form < 0.4: return str(t // 10)
    if t % 10 == 0 and form < 0.7: return f"{t // 10}.0"
    return f"{t // 10}.{t % 10}"

def rand_receipts(rnd, n, cars, years, months, maxl, maxp):
    return [f"{rand_date(rnd, years, months)}|{rnd.choice(cars)}|{rand_liters(rnd, maxl)}|{rnd.randint(1, maxp)}" for _ in range(n)]

def stress(rnd):
    cars = [rand_car(rnd) for _ in range(rnd.randint(1, 3))]
    rec = rand_receipts(rnd, rnd.randint(1, 6), cars, [2026, 2027], [2, 3], rnd.choice([1, 5, 100]), rnd.choice([3, 10, 2000]))
    return (rec, rnd.choice(["2027-03", "2026-03", "2027-02"]), rnd.choice([0, 1, 5, 10, 100, 1000, rnd.randint(0, 50000)]))

def validate(receipts, month, budget):
    assert 1 <= len(receipts) <= 50000 and 0 <= budget <= 10**15 and len(month) == 7
    for r in receipts:
        d, car, l, p = r.split("|")
        assert len(d) == 10 and 1 <= len(car) <= 10 and 1 <= tenths(l) <= 1_000_000 and 1 <= int(p) <= 100000

examples = [
    (["2027-03-01|A1|10.5|1500", "2027-03-15|B2|20|1000", "2027-04-01|A1|100|2000", "2027-03-31|A1|3.0|1000"], "2027-03", 15000),
    (["2027-03-01|A1|10.5|1500", "2027-03-15|B2|20|1000", "2027-04-01|A1|100|2000", "2027-03-31|A1|3.0|1000"], "2027-03", 20000),
    (["2026-03-10|C3|0.1|9", "2027-03-10|C3|1.5|7"], "2027-03", 9),
]
rnd = random.Random(1101)
H = [("예시", examples[0]), ("예시/빈 결과/경계-같음", examples[1]), ("예시", examples[2])]
H += [
    ("최소", (["2027-01-01|A|0.1|1"], "2027-01", 0)),                 # 0.1 × 1 = 0.1 → 0원, 0보다 크지 않음
    ("최소/빈 결과", (["2027-01-01|A|1|1"], "2027-01", 1)),
    ("경계-같음/빈 결과", (["2027-05-05|K9|2.5|400"], "2027-05", 1000)),   # 정확히 1000원 → 넘지 않음
    ("경계-초과", (["2027-05-05|K9|2.5|401"], "2027-05", 1000)),           # 1002원 (1002.5 → 버림)
    ("경계-초과", (["2027-05-05|K9|2.5|400", "2027-05-06|K9|0.1|10"], "2027-05", 1000)),  # 1원 넘음
    ("경계-같음", (["2027-12-31|Z|0.5|3", "2027-12-01|Z|0.5|3"], "2027-12", 1)),          # 1.5→1원 두 번 = 2원
    ("빈 결과", (["2026-07-01|A|10|1000", "2028-07-01|A|10|1000"], "2027-07", 0)),        # 다른 해의 7월
    ("빈 결과", (["2027-07-01|A|10|1000"], "2027-08", 0)),
    ("소수 형식", (["2027-02-28|X|7|1000", "2027-02-28|Y|7.0|1000", "2027-02-28|Z|7.1|1000"], "2027-02", 6999)),
    ("int 초과", (["2027-09-09|BIG|100000.0|100000"], "2027-09", 0)),       # 100억 원
    ("int 초과", (["2027-09-09|BIG|99999.9|99999"] * 3 + ["2027-09-09|SMALL|1|1"], "2027-09", 2_147_483_647)),
    ("int 초과/경계-같음", (["2027-09-09|BIG|100000|100000"] * 2, "2027-09", 20_000_000_000)),   # 정확히 200억
    ("int 초과/경계-초과", (["2027-09-09|BIG|100000|100000"] * 2 + ["2027-09-10|BIG|0.1|10"], "2027-09", 20_000_000_000)),
    ("경계-초과/소수 계산", (["2027-04-02|D1|2.3|1500", "2027-04-03|D2|4.1|1500", "2027-04-04|D3|2.2|1500"], "2027-04", 3449)),   # 3450원, 6150원, 3300원
    ("동점", (["2027-06-01|B|1|500", "2027-06-02|A|0.5|1000", "2027-06-03|C|2|250"], "2027-06", 100)),
]
for (n, ncars, maxl, maxp, budget) in [(10, 3, 50, 2000, 1000), (100, 10, 80, 2000, 30000), (1000, 50, 100, 2000, 100000),
                                       (5000, 200, 1000, 100000, 10**7), (20000, 1000, 200, 3000, 50000)]:
    cars = [rand_car(rnd) for _ in range(ncars)]
    H.append(("무작위", (rand_receipts(rnd, n, cars, [2026, 2027, 2028], list(range(1, 13)), maxl, maxp), "2027-" + f"{rnd.randint(1, 12):02d}", budget)))
cars = [rand_car(rnd) for _ in range(30)]
H.append(("최대/int 초과", (rand_receipts(rnd, 50000, cars, [2027], [10], 100000, 100000), "2027-10", 10**12)))

meta = {"title": "주유 영수증 정리", "tags": ["문자열 파싱", "구현", "정렬", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<string>", "name": "solution",
                      "params": [{"name": "receipts", "type": "vector<string>"}, {"name": "month", "type": "string"},
                                 {"name": "budget", "type": "long long"}]}}

statement = r'''
## 문제 설명

물류 회사가 주유 영수증으로 차량별 한 달 주유비를 계산해, 예산을 넘은 차량을 찾으려고 합니다.

영수증 목록 `receipts`의 각 원소는 `"날짜|차량번호|주유량|단가"` 형식의 문자열입니다.

- 날짜는 `YYYY-MM-DD` 형식입니다.
- 주유량은 리터 단위이며, 정수(`"45"`)이거나 소수점 아래 한 자리까지 있는 수(`"45.0"`, `"45.5"`)입니다.
- 단가는 1리터의 가격(원)이며 정수입니다.
- 영수증 한 장의 금액은 **주유량 × 단가에서 1원 미만을 버린 값**입니다. (예: 2.5리터 × 401원 = 1002.5원 → 1002원)

`month`(`"YYYY-MM"` 형식)에 해당하는 영수증만 모아 차량별 주유비 합계를 구하고, 합계가 `budget`원을 **넘은** 차량번호를 담아 return 하도록 solution 함수를 완성해 주세요.

- 합계가 큰 순서대로, 같다면 차량번호의 사전 순서대로 담습니다.
- 그런 차량이 없다면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `receipts`의 길이 ≤ 50,000
- `receipts`의 원소는 `"날짜|차량번호|주유량|단가"` 형식입니다.
  - 날짜는 2000년 이후의 올바른 날짜입니다.
  - 차량번호는 알파벳 대문자와 숫자로 이루어진 길이 1 이상 10 이하의 문자열입니다.
  - 0.1 ≤ 주유량 ≤ 100,000.0
  - 1 ≤ 단가 ≤ 100,000
- `month`는 `"YYYY-MM"` 형식입니다.
- 0 ≤ `budget` ≤ 1,000,000,000,000,000

## 입출력 예

| receipts | month | budget | result |
|---|---|---|---|
| ["2027-03-01\|A1\|10.5\|1500", "2027-03-15\|B2\|20\|1000", "2027-04-01\|A1\|100\|2000", "2027-03-31\|A1\|3.0\|1000"] | "2027-03" | 15000 | ["B2", "A1"] |
| ["2027-03-01\|A1\|10.5\|1500", "2027-03-15\|B2\|20\|1000", "2027-04-01\|A1\|100\|2000", "2027-03-31\|A1\|3.0\|1000"] | "2027-03" | 20000 | [] |
| ["2026-03-10\|C3\|0.1\|9", "2027-03-10\|C3\|1.5\|7"] | "2027-03" | 9 | ["C3"] |

## 입출력 예 설명

**입출력 예 #1**

- 2027년 3월 영수증만 계산합니다. A1은 10.5 × 1500 = 15,750원과 3.0 × 1000 = 3,000원으로 18,750원, B2는 20,000원입니다.
- 둘 다 15,000원을 넘으므로 합계가 큰 B2, A1 순서입니다.

**입출력 예 #2**

- B2는 정확히 20,000원이라 예산을 **넘지 않았고**, A1도 넘지 않았습니다.

**입출력 예 #3**

- 2026년 3월 영수증은 계산하지 않습니다. 1.5 × 7 = 10.5원 → 10원으로, 9원을 넘습니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

// "45", "45.0", "45.5" → 0.1리터 단위 정수
long long toTenths(const string& s) {
    size_t dot = s.find('.');
    if (dot == string::npos) return stoll(s) * 10;
    return stoll(s.substr(0, dot)) * 10 + (s[dot + 1] - '0');
}

vector<string> solution(vector<string> receipts, string month, long long budget) {
    map<string, long long> total;  // 합계는 int를 넘을 수 있다
    for (const string& r : receipts) {
        vector<string> f;
        stringstream ss(r);
        string part;
        while (getline(ss, part, '|')) f.push_back(part);
        if (f[0].substr(0, 7) != month) continue;  // 연도까지 같아야 한다
        total[f[1]] += toTenths(f[2]) * stoll(f[3]) / 10;  // 1원 미만 버림
    }
    vector<pair<long long, string>> v;
    for (auto& [car, sum] : total)
        if (sum > budget) v.push_back({-sum, car});
    sort(v.begin(), v.end());
    vector<string> answer;
    for (auto& [neg, car] : v) answer.push_back(car);
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=6000, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:40] for c in hid[3:19]])
