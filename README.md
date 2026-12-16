# 코드 리허설 — C++ 모의 코딩테스트

프로그래머스 기업 코딩테스트 화면과 비슷한 환경에서 C++ 문제를 시간 재며 풀어 보는 개인용 모의고사 사이트입니다.

- **채점은 내 PC에서 실제 g++(Linux)로** 합니다. 윈도우에서는 WSL(윈도우 안의 Ubuntu)에서 돌아갑니다.
- 화면은 브라우저에서 `http://localhost:7878`로 엽니다. 인터넷 서버에 올리지 않으므로 무료이고, 계정이나 카드도 필요 없습니다.
- 그 대신 **사용하는 PC마다 아래 설치를 한 번씩 해야 합니다.** (한 PC에 약 10~15분)

```
브라우저 (http://localhost:7878)
   │  화면 · 에디터 · 타이머
   ▼
로컬 채점기 (WSL Ubuntu 안, Node.js)
   ├─ problems/        문제 (숨은 케이스는 브라우저로 보내지 않음)
   ├─ g++ -std=c++17 -O2 로 컴파일
   ├─ runbox: 권한 없는 사용자 · 네트워크 차단 · 시간/메모리/출력 제한으로 격리 실행
   └─ ~/.code-rehearsal/exams/   시험 기록 (영구 저장)
```

---

## 1. 새 PC에 설치하기 (윈도우 10/11)

> 필요한 것: 관리자 권한(WSL 설치에 필요), 인터넷. 회사·PC방처럼 관리자 권한이 없는 PC에서는 설치할 수 없습니다.

### 1-1. WSL(Ubuntu) 설치 — PC당 한 번

1. **시작 메뉴 → "PowerShell" 검색 → 마우스 오른쪽 "관리자 권한으로 실행"**
2. 아래 명령을 붙여넣고 Enter

   ```powershell
   wsl --install -d Ubuntu
   ```

3. 설치가 끝나면 **PC를 재부팅**합니다.
4. 재부팅 후 자동으로 뜨는 Ubuntu 창(안 뜨면 시작 메뉴에서 "Ubuntu" 실행)에서 **사용자 이름과 비밀번호**를 정합니다.
   - 비밀번호는 입력해도 화면에 표시되지 않는 게 정상입니다. 이 비밀번호는 아래 설치 중 한 번 더 물어봅니다.

> 이미 WSL이 있다면 PowerShell에서 `wsl -l -v`로 Ubuntu가 있는지 확인하고, 있으면 1-2로 넘어가세요.

### 1-2. 코드 리허설 설치 — PC당 한 번

**PowerShell 창**(관리자 아니어도 됨)에 아래 한 줄을 그대로 붙여넣고 Enter:

```powershell
wsl -d Ubuntu -- bash -lc "git clone https://github.com/pabu-lim/code-rehearsal ~/code-rehearsal && ~/code-rehearsal/scripts/install.sh"
```

> ⚠ `제공된 이름의 배포가 없습니다 (WSL_E_DISTRO_NOT_FOUND)`가 나오면: PowerShell에서 `wsl -l -v`로 목록을 확인하세요.
> 목록이 비어 있으면 1-1(WSL Ubuntu 설치)을 먼저 하고, `Ubuntu-24.04`처럼 다른 이름이 보이면 명령의 `-d Ubuntu`를 그 이름으로 바꿔 실행하세요.

> ⚠ `wsl -d Ubuntu -- bash -lc "…"` 부분을 빼고 `git clone …`만 PowerShell에 입력하면 안 됩니다. 윈도우 쪽에 `~`라는 이상한 폴더가 생기고 설치는 되지 않습니다.
> 시작 메뉴의 **Ubuntu** 창에서 설치하려면 따옴표 안쪽(`git clone … && ~/code-rehearsal/scripts/install.sh`)만 입력하세요.

설치 스크립트가 하는 일:

1. g++, make, libseccomp, git, curl 설치 (Ubuntu 비밀번호를 물어봄)
2. Node.js 22 설치 (없거나 오래된 경우)
3. 격리 실행기(`runbox`) 빌드 → `/usr/local/lib/code-rehearsal/runbox`에 설치, 전용 사용자 `cr-sandbox` 생성
4. 채점 엔진 자체 점검 (정답/오답/시간 초과/런타임 에러/컴파일 에러 등 14가지, 약 20초) — 모두 `✔ 예상대로`가 나와야 정상
5. **바탕화면에 `코드 리허설` 아이콘** 생성

윈도우에 로그인할 때 채점기를 자동으로 켜 두고 싶으면 (설치 후, PowerShell에서):

```powershell
wsl -d Ubuntu -- bash -lc "~/code-rehearsal/scripts/install.sh --autostart"
```

### 1-3. 사용하기

- **바탕화면의 `코드 리허설`을 더블클릭** → 몇 초 뒤 브라우저에 사이트가 열립니다.
  - 처음 실행할 때 윈도우가 "이 파일을 여시겠습니까?"(VBScript)라고 물으면 "열기"를 누르세요.
- 직접 열려면: Ubuntu 창에서 `~/code-rehearsal/scripts/start.sh` 실행 후 브라우저에서 <http://localhost:7878>
- 채점기를 켤 때마다 GitHub에서 **최신 문제와 코드를 자동으로 받아옵니다**(`git pull`).
- 브라우저를 닫아도 채점기는 뒤에서 계속 켜져 있습니다 (PC를 끄면 같이 꺼짐).
- 끄기: 첫 화면 맨 아래 **[채점기 종료]**, 또는 PowerShell에서 `wsl -d Ubuntu -- bash -lc "~/code-rehearsal/scripts/stop.sh"`

---

## 2. 시험 보기

1. 첫 화면에서 **시험 세트 → 모드 → (제한 시간) → [시작]**
   - **실전 모드**: 제출하면 "제출되었습니다"만 표시. 여러 번 제출 가능, 마지막 제출이 최종. 결과는 종료 후 리포트에서 공개.
   - **연습 모드**: 제출하면 숨은 케이스별 통과 여부와 점수를 바로 표시 (숨은 케이스의 입력·정답은 시험 중에는 보이지 않음).
2. 시험 화면
   - 위: 모드(실전·연습) · 문제 탭(제출한 문제는 초록 점) · 남은 시간 · [설정] · [시험 종료]
   - 왼쪽: 지문 / 오른쪽 위: 코드 에디터 / 오른쪽 아래: 실행 결과 — 경계선을 드래그해 크기 조절
   - [코드 실행]: 입출력 예 + 내가 추가한 케이스만 실행 → `테스트 1 〉 통과 (0.02ms, 3.62MB)`, 실패하면 기댓값과 실행 결과를 나란히 표시
   - [제출 후 채점하기]: 숨은 케이스 전체로 채점 (점수 = 통과 비율 × 배점)
   - [테스트 케이스 추가하기]: 값은 JSON으로 입력 (`5`, `"abc"`, `[1, 2]`, `["S.#", "..E"]`)
   - [초기화]: 초기 코드로 되돌리기
3. 시간이 끝나면 **각 문제의 마지막 코드를 자동 제출**하고 종료합니다. [시험 종료]를 직접 눌러도 마지막 제출 이후 바뀐 코드는 자동 제출됩니다.
4. 새로고침하거나 브라우저를 닫았다 열어도 코드·남은 시간·제출 기록이 그대로입니다. 브라우저를 닫아 둔 채 시간이 지나면, 다음에 사이트를 열 때 저장된 마지막 코드로 자동 제출·종료됩니다.

### 설정 (시험 화면/첫 화면의 [설정])

- **자동완성·제안**: 기본 꺼짐 (실제 시험처럼). 켜면 Monaco 자동완성 사용.
- **글자 크기**
- **컴파일 옵션**: 기본 `-std=c++17 -O2`. 다음에 시작하는 시험부터 적용. 허용: `-std=c++11~23`, `-O0~3`, `-W…`, `-D…`, `-g`.
  경고(`-Wall`)는 항상 수집되지만 시험 중에는 숨기고 리포트에서 보여 줍니다.

### 채점 환경

| 항목 | 값 |
|---|---|
| 컴파일러 | g++ (Ubuntu 기본, 24.04 기준 13.x), 기본 `-std=c++17 -O2` |
| 케이스당 시간 제한 | 문제별 `timeLimitSec` (기본 10초). 넘으면 프로세스를 강제 종료 |
| 메모리 | 1024MB (문제별 `memoryLimitMb`로 변경 가능) |
| 스택 | 8MB (Linux 기본값과 같음 — 아주 깊은 재귀는 런타임 에러) |
| 출력 | 16MB 초과 시 런타임 에러 |
| double 비교 | 절대 또는 상대 오차 1e-6 이하면 정답 |
| 판정 | 통과 / 실패 / 시간 초과 / 런타임 에러(신호·종료 코드 표시) / 컴파일 에러(g++ 메시지 그대로) |

---

## 3. 리포트와 코치용 복사

- 시험이 끝나면 리포트가 열립니다. 첫 화면의 **지난 시험 기록**에서 언제든 다시 열 수 있습니다.
- 문제별: 점수, 걸린 시간(처음 연 시각 → 마지막 제출), 코드 실행·제출 횟수, 제출 기록, 숨은 케이스 결과, **실패한 케이스(입력 / 기댓값 / 내 출력)**, 컴파일 경고, 최종 코드, 지문
- **[코치용 복사]**: 리포트 + 문제 지문 + 최종 코드를 마크다운 한 덩어리로 클립보드에 복사 → Claude에게 그대로 붙여넣기
- **[마크다운 다운로드]**: 같은 내용을 `.md` 파일로 저장

### 기록 저장 위치 — 닉네임 + 클라우드

- 처음 사이트를 열면 **닉네임**을 정합니다. 시험 기록은 닉네임별로 구분됩니다 (로그인 없음).
- 클라우드 저장(아래 4-1)이 설정돼 있으면 시험이 끝날 때 기록이 **Firebase Firestore**에 올라가고,
  **다른 PC에서 같은 닉네임을 쓰면 같은 기록 목록**이 보입니다. 다른 PC에서 본 시험은 목록에 `다른 PC` 표시가 붙고, 리포트를 열면 그 PC에도 사본이 저장됩니다.
- 한 PC에서 기록을 삭제하면 클라우드와 다른 PC에서도 지워집니다.
- 인터넷이 안 되면 첫 화면에 "클라우드 동기화 실패"가 뜨고 이 PC 기록만 보입니다. 시험은 그대로 볼 수 있고, 연결되면 밀린 기록이 자동으로 올라갑니다.
- 진행 중인 시험은 시작한 PC에서만 이어서 풀 수 있습니다 (끝난 기록만 공유).
- 이 PC의 사본은 `~/.code-rehearsal/exams/`(WSL 안)에 있습니다. 윈도우 탐색기 주소창에 `\\wsl$\Ubuntu\home\<Ubuntu사용자이름>\.code-rehearsal` 를 입력하면 열립니다.

> 닉네임만 알면 누구나 그 닉네임의 기록을 읽고 지울 수 있습니다 (보안 자료가 없다는 전제). 신경 쓰이면 남이 짐작하기 어려운 닉네임을 쓰세요.

## 4-1. 클라우드 기록 저장 설정 (Firebase, 처음 한 번)

Firebase 무료 요금제(Spark)의 Cloud Firestore를 씁니다. 카드 등록 없이 저장 1GiB, 하루 쓰기 2만 건·읽기 5만 건까지 무료이고, 넘으면 요금이 나가는 대신 그날은 멈춥니다. 시험 기록 하나는 압축해서 보통 10~50KB입니다.

1. <https://console.firebase.google.com> 에 Google 계정으로 로그인 → **프로젝트 만들기**
   - 이름: 예) `code-rehearsal` → Gemini·Google 애널리틱스는 꺼도 됩니다 → 만들기
2. 왼쪽 메뉴 **빌드(Build) → Firestore Database → 데이터베이스 만들기**
   - 버전(edition)을 물으면 **Standard**, 위치는 **asia-northeast3 (서울)**, **프로덕션 모드**로 시작 → 만들기
3. Firestore 화면의 **규칙(Rules)** 탭 → 내용을 모두 지우고 저장소의 [`firestore.rules`](firestore.rules) 내용을 붙여넣기 → **게시**
4. 왼쪽 위 톱니바퀴 → **프로젝트 설정** → **프로젝트 ID** 복사
5. 저장소 루트에 `sync.config.json` 파일을 만들고 push (GitHub 웹에서 Add file → Create new file로 만들어도 됩니다):

   ```json
   { "projectId": "여기에-프로젝트-ID" }
   ```

6. 각 PC에서 채점기를 다시 켜면(`git pull`로 설정을 받아옴) 첫 화면에 "클라우드 저장 켜짐"이 표시됩니다.

`sync.config.json`이 없으면 클라우드 저장은 꺼지고 기록은 각 PC에만 저장됩니다.

---

## 3-1. 들어 있는 문제 세트

| 세트 | 문제 | 개념 |
|---|---|---|
| 카카오모빌리티 대비 모의고사 1회 (140분) | 택시 요금 정산 | 문자열 파싱, 올림 계산, 정렬 |
| | 전기차 충전 경로 | BFS + 상태(남은 배터리) |
| | 최소 배터리 용량 | 매개변수 이분 탐색 + 그리디 |
| 카카오모빌리티 대비 모의고사 2회 (140분) | 과속 구간 탐지 | 구현, 구간 병합 |
| | 고속 패스 | 다익스트라 + 상태(사용한 패스 수) |
| | 콜 배차 최대 수익 | 구간 스케줄링 DP + 이분 탐색, long long |
| 샘플 모의고사 (90분) | 상위 k명 평균, 배달 로봇 | 동작 확인용 |

- 모빌리티 세트는 공개된 카카오모빌리티 코딩테스트 후기(3문제·약 140분, 구현/BFS 위주, 난이도 평이~백준 골드 5)를 참고해 만든 **원본 문제**입니다. 실제 기출이 아닙니다.
- 숨은 케이스에는 경계값, 큰 입력(최대 10만), 흔한 오답(배터리 상태를 빼먹은 BFS, 그리디 패스, int 오버플로, O(n²) DP 등)을 걸러 내는 케이스가 들어 있습니다.
- 콜 배차 문제만 케이스당 시간 제한이 3초입니다 (효율성 확인용). 나머지는 10초입니다.
- 문제를 만든 생성기와 교차 검증 방법은 `scripts/problem-gen/`에 있습니다.

## 4. 문제 추가하기

### 폴더 구조

```
problems/<세트id>/set.json                 세트 이름, 제한 시간(분), 문제 순서
problems/<세트id>/<문제id>/problem.md      지문 (마크다운: 문제 설명 / 제한사항 / 입출력 예 표 / 입출력 예 설명)
problems/<세트id>/<문제id>/meta.json       제목, 배점, 케이스당 시간 제한, 함수 시그니처
problems/<세트id>/<문제id>/tests.json      examples(지문의 입출력 예), hidden(숨은 케이스)
problems/<세트id>/<문제id>/solution.cpp    (선택) 모범 답안 — 정답 검증용, 시험 화면에는 나오지 않음
```

`set.json`

```json
{ "name": "2027 상반기 대비 1회", "timeLimitMin": 90, "problems": ["delivery-robot", "top-k-average"] }
```

`meta.json`

```json
{"title": "배달 로봇", "score": 100, "timeLimitSec": 10,
 "signature": {"returnType": "int", "name": "solution",
   "params": [{"name": "maps", "type": "vector<string>"}]}}
```

`tests.json` — `input`은 매개변수 순서대로 담은 배열

```json
{"examples": [{"input": [["S.#.", ".##.", "...E"]], "output": 5}],
 "hidden":   [{"input": [["S#", "#E"]], "output": -1}]}
```

- 지원 타입: `int`, `long long`, `double`, `bool`, `string`, `vector<int>`, `vector<long long>`, `vector<string>`, `vector<vector<int>>`, `vector<vector<string>>`
- 초기 코드(`#include <string>` … `solution` 함수 틀)는 시그니처로 자동 생성됩니다.
- 내 코드에는 `main`이 없습니다. 채점기가 main을 붙여 JSON 입력 → C++ 값 → `solution` 호출 → 반환값 JSON → 기댓값과 비교합니다.

### 가장 쉬운 방법 (설치 없이): GitHub 웹에서 추가

1. <https://github.com/pabu-lim/code-rehearsal/tree/main/problems> 에서 **Add file → Create new file**
2. 파일 이름에 `내세트/새문제/problem.md`처럼 경로를 함께 입력하면 폴더가 만들어집니다. 네 파일을 차례로 만들고 **Commit changes**
3. 각 PC에서 채점기를 다시 켜면(`코드 리허설` 아이콘) 자동으로 받아옵니다.
   이미 켜져 있다면 Ubuntu 창에서 `cd ~/code-rehearsal && git pull` — 문제 파일은 재시작 없이 바로 반영됩니다.

> Claude에게 "이 형식으로 문제 만들어서 push해 줘"라고 부탁해도 됩니다.

### PC에서 추가하고 검사하기

```bash
cd ~/code-rehearsal
node scripts/new-problem.ts 내세트 새문제 "새 문제 제목"   # 틀 생성 (세트가 없으면 set.json도 생성)
# problem.md / meta.json / tests.json / solution.cpp 편집
node scripts/check-problems.ts 내세트                     # 형식 검사 + 모범 답안으로 tests.json 정답 검증
git add problems && git commit -m "문제 추가" && git push  # 다른 PC에도 반영
```

`check-problems`는 `tests.json`의 타입이 시그니처와 맞는지, 모범 답안이 모든 케이스를 통과하는지 확인합니다. 형식이 틀린 세트는 첫 화면에 오류와 함께 표시되고 시작할 수 없습니다.

---

## 5. 비밀번호에 대해

이 버전에는 **사이트 비밀번호가 없습니다.** 필요 없기 때문입니다:

- 채점기는 `127.0.0.1`(내 PC 자신)에서만 접속을 받습니다. 같은 와이파이의 다른 기기나 인터넷에서는 접속할 수 없습니다.
- 다른 웹사이트가 몰래 내 채점기를 호출하는 것도 막혀 있습니다. 주소(Host)가 `localhost:7878`이 아니거나, 다른 사이트에서 보낸 요청은 거절합니다(DNS 리바인딩·CSRF 방지).
- 나중에 인터넷 서버(Cloud Run 등)에 올리게 되면 그때 비밀번호를 붙여야 합니다.

## 6. 보안 (제출 코드 격리)

제출 코드는 `runbox`가 아래 조건으로 실행합니다:

- 권한 없는 전용 사용자 `cr-sandbox`로 실행 (내 홈 폴더 접근 불가)
- 네트워크 차단 (별도 네트워크 네임스페이스 + seccomp로 소켓 생성 금지)
- 파일 쓰기·삭제, 새 프로세스 생성(fork), 다른 프로세스에 신호 보내기 금지
- CPU 시간 · 실제 경과 시간 · 메모리 · 스택 · 출력 크기 제한. 시간 초과 시 프로세스 그룹 전체와 `cr-sandbox`의 모든 프로세스를 강제 종료
- 끝나면 임시 파일 삭제 (컴파일 결과는 같은 코드 재실행을 빠르게 하려고 최근 16개까지만 `/tmp/code-rehearsal-*`에 보관, 채점기 재시작 시 삭제)
- 채점은 한 번에 하나씩, 대기열이 5개를 넘으면 "대기열이 가득 찼습니다"로 거절 (버튼 연타 방지)

---

## 7. 업데이트

- **첫 화면 맨 아래 [업데이트 후 다시 시작]**을 누르면 최신 버전을 받아 채점기를 다시 켜고 페이지를 새로고침합니다. 옆에 현재 버전(커밋)이 표시됩니다.
  진행 중인 시험의 코드와 남은 시간은 그대로 유지됩니다.
- 채점기를 새로 켤 때(바탕화면 아이콘, PC 재부팅 후)도 자동으로 `git pull` 합니다.
- 첫 화면에 **"격리 실행기를 다시 설치해야 합니다"** 안내가 나오면 PowerShell에서 한 번만 다시 설치하세요:

  ```powershell
  wsl -d Ubuntu -- bash -lc "~/code-rehearsal/scripts/install.sh"
  ```

> 이 버튼이 생기기 전에 켜 둔 채점기는 버튼을 누르면 꺼지기만 합니다. 그때는 바탕화면 아이콘으로 한 번 직접 켜 주세요. 그다음부터는 버튼으로 업데이트됩니다.

## 8. 문제 해결

| 증상 | 해결 |
|---|---|
| `WSL_E_DISTRO_NOT_FOUND` (제공된 이름의 배포가 없습니다) | `wsl -l -v`로 확인. 목록이 없으면 1-1부터, 이름이 다르면(`Ubuntu-24.04` 등) 명령의 `-d Ubuntu`를 그 이름으로 |
| 아이콘을 눌러도 사이트가 안 열림 | Ubuntu 창에서 `~/code-rehearsal/scripts/start.sh` 를 직접 실행해 메시지 확인. 로그: `~/.code-rehearsal/server.log` |
| "채점기에 연결할 수 없습니다" | 채점기가 꺼져 있음 → 아이콘 다시 실행 |
| Ubuntu에서는 켜졌는데 윈도우 브라우저에서 `localhost:7878`이 안 열림 | `%UserProfile%\.wslconfig` 에 `[wsl2]` 아래 `localhostForwarding=true` 추가 후 PowerShell에서 `wsl --shutdown`, 다시 실행 |
| 포트 7878을 다른 프로그램이 사용 중 | `CR_PORT=7979 ~/code-rehearsal/scripts/start.sh` 후 `http://localhost:7979` |
| `git pull 실패` 안내 | 인터넷 연결 확인. PC에서 문제 파일을 고쳤다면 `git status`로 확인 후 commit/push 하거나 `git stash` |
| "클라우드 동기화 실패: … PERMISSION_DENIED" | 4-1의 3번(규칙 게시)을 확인. 프로젝트 ID 오타 확인 |
| 설치 중 자체 점검 실패 | `/tmp/code-rehearsal-check.log` 내용을 Claude에게 보여 주세요 |

## 9. 개발 (화면이나 채점기를 고칠 때)

```bash
cd ~/code-rehearsal
npm install                     # 타입 검사 도구 (실행에는 필요 없음)
npm run typecheck               # 서버 타입 검사
node scripts/engine-check.ts    # 채점 엔진 시나리오 점검 (무한 루프 10초 포함)
cd web && npm install && npm run build   # 화면 빌드 → web/dist (빌드 결과도 git에 포함)
npm run dev                     # 화면 개발 서버 (http://localhost:5173, API는 7878로 연결)
```

- 서버: `server/src` (Node 22 TypeScript 직접 실행, 외부 패키지 없음)
- 채점 하네스·격리 실행기: `native/judge.hpp`, `native/runbox.c`
- 화면: `web/src` (React + Monaco)
