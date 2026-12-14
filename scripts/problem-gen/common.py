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
