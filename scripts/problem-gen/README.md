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

### 8회부터: 분류표를 붙인 숨은 케이스

8~11회 생성기는 `common.build_labeled()`를 씁니다. 숨은 케이스마다 분류(예: `"int 초과/경계-같음"`)를 붙이며, 다음을 지키지 않으면 생성이 멈춥니다.

- 숨은 케이스 20개 이상
- `경계-같음`, `경계-초과`, `최소`, `최대`, `int 초과`, `빈 결과` 분류가 모두 있을 것
- 모든 케이스가 제한사항을 지킬 것 (`validate`)
- 작은 무작위 입력 수천 개와, 완전 탐색으로 풀 수 있는 예시·숨은 케이스에서 `fast` == `brute`

문제별 대조 횟수와 분류별 케이스 수는 `verify-summary.json`에 기록됩니다. 세트 파일은 `python3 sets_8_11.py`로 씁니다.
