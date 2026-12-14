# 문제 생성기 (Python)

`problems/mobility-*` 세트를 만든 스크립트입니다. 문제마다

- `fast`: 효율적인 풀이 (정답 계산용)
- `brute`: 완전 탐색 풀이 (작은 입력에서 `fast`와 교차 검증)
- 무작위 작은 입력 수천 개로 `fast`와 `brute`를 비교한 뒤 `tests.json`, `problem.md`, `meta.json`, `solution.cpp`를 씁니다.

```bash
cd scripts/problem-gen
python3 p_taxi_fare.py        # 한 문제 다시 만들기
cd ../.. && node scripts/check-problems.ts mobility-1   # C++ 모범 답안으로 세 번째 검증
```

`extra_search.py`는 흔한 오답(그리디, 칸 방문 체크)을 걸러 내는 케이스를 찾아 `extra.json`에 저장합니다.
