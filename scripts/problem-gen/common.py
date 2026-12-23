import json, os, random
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "problems")

def dump_case(c):
    return json.dumps(c, ensure_ascii=False, separators=(", ", ": ") if len(json.dumps(c)) < 2000 else (",", ":"))

def write_problem(set_id, pid, meta, statement, examples, hidden, solution_cpp):
    d = os.path.join(ROOT, set_id, pid)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "meta.json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2); f.write("\n")
    with open(os.path.join(d, "problem.md"), "w") as f:
        f.write(statement.strip() + "\n")
    with open(os.path.join(d, "solution.cpp"), "w") as f:
        f.write(solution_cpp.lstrip())
    with open(os.path.join(d, "tests.json"), "w") as f:
        f.write('{\n  "examples": [\n')
        f.write(",\n".join("    " + dump_case(c) for c in examples))
        f.write('\n  ],\n  "hidden": [\n')
        f.write(",\n".join("    " + dump_case(c) for c in hidden))
        f.write("\n  ]\n}\n")
    size = os.path.getsize(os.path.join(d, "tests.json"))
    print(f"  wrote {set_id}/{pid}: examples {len(examples)}, hidden {len(hidden)}, tests.json {size/1024:.0f}KB")

def build(set_id, pid, meta, statement, solution_cpp, fast, brute, example_inputs, hidden_inputs, stress_gen, stress_n=3000, brute_limit=None):
    """fast/brute: 함수(*args). brute_limit(args)->bool 이 True인 입력만 brute로 교차 검증."""
    def check(args):
        out = fast(*args)
        if brute and (brute_limit is None or brute_limit(args)):
            b = brute(*args)
            assert b == out, f"MISMATCH {pid}: args={str(args)[:300]} fast={out} brute={b}"
        return out
    rnd = random.Random(12345)
    for _ in range(stress_n):
        check(stress_gen(rnd))
    ex = [{"input": list(a), "output": check(a)} for a in example_inputs]
    hid = [{"input": list(a), "output": check(a)} for a in hidden_inputs]
    write_problem(set_id, pid, meta, statement, ex, hid, solution_cpp)
    return ex, hid

def write_set(set_id, name, minutes, problems):
    d = os.path.join(ROOT, set_id); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "set.json"), "w") as f:
        json.dump({"name": name, "timeLimitMin": minutes, "problems": problems}, f, ensure_ascii=False, indent=2); f.write("\n")


# ---------- 분류표를 붙인 숨은 케이스로 만들기 (8회~) ----------
REQUIRED = ["경계-같음", "경계-초과", "최소", "최대", "int 초과", "빈 결과"]

def build_labeled(set_id, pid, meta, statement, solution_cpp, fast, brute, example_inputs, labeled_hidden,
                  stress_gen, stress_n=3000, brute_limit=None, validate=None):
    """labeled_hidden: [(분류 문자열들을 '/'로 이은 것, args), ...]
    - 숨은 케이스 20개 이상, REQUIRED 분류가 모두 있어야 한다.
    - 모범 풀이(fast)와 완전 탐색(brute)을 작은 무작위 입력 stress_n개 + brute로 풀 수 있는 숨은/예시 케이스에서 대조한다.
    - validate(args): 제한사항을 지키는지 검사 (어기면 AssertionError)
    """
    import json as _json
    labels = [set(l.split("/")) for l, _ in labeled_hidden]
    missing = [r for r in REQUIRED if not any(r in s for s in labels)]
    assert not missing, f"{pid}: 숨은 케이스 분류 누락 {missing}"
    assert len(labeled_hidden) >= 20, f"{pid}: 숨은 케이스 {len(labeled_hidden)}개 (20개 이상 필요)"
    stats = {"stress": 0, "brute_cases": 0}
    def check(args):
        if validate: validate(*args)
        out = fast(*args)
        if brute and (brute_limit is None or brute_limit(args)):
            b = brute(*args)
            assert b == out, f"MISMATCH {pid}: args={str(args)[:300]} fast={out} brute={b}"
            return out, True
        return out, False
    rnd = random.Random(12345)
    for _ in range(stress_n):
        _, used = check(stress_gen(rnd))
        stats["stress"] += used
    ex, hid = [], []
    for a in example_inputs:
        o, used = check(a); stats["brute_cases"] += used
        ex.append({"input": list(a), "output": o})
    for _, a in labeled_hidden:
        o, used = check(a); stats["brute_cases"] += used
        hid.append({"input": list(a), "output": o})
    write_problem(set_id, pid, meta, statement, ex, hid, solution_cpp)
    cover = {r: sum(r in s for s in labels) for r in REQUIRED}
    summary = {"pid": f"{set_id}/{pid}", "title": meta["title"], "hidden": len(hid), "examples": len(ex),
               "stress_compared": stats["stress"], "cases_compared": stats["brute_cases"], "cover": cover}
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify-summary.json")
    allsum = _json.load(open(p)) if os.path.exists(p) else {}
    allsum[f"{set_id}/{pid}"] = summary
    _json.dump(allsum, open(p, "w"), ensure_ascii=False, indent=1)
    print(f"  검증: 무작위 작은 입력 {stats['stress']}개 + 예시·숨은 케이스 {stats['brute_cases']}개를 완전 탐색과 대조, 분류 {cover}")
    return ex, hid
