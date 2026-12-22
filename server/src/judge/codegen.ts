// 사용자 코드 뒤에 main을 붙여 하나의 solution.cpp로 만든다.
// (g++의 미리 컴파일한 헤더는 메인 파일에서 직접 include한 경우에만 쓰이므로 한 파일로 합친다.
//  사용자 코드가 맨 앞에 그대로 있으므로 에러 줄 번호는 에디터와 같다.)
import { cppName, type Signature } from "./types.ts";

export function buildSource(userCode: string, sig: Signature): string {
  return userCode + '\n#line 1 "judge_main.cpp"\n' + generateMain(sig);
}

export function generateMain(sig: Signature): string {
  const n = sig.params.length;
  const lines: string[] = [];
  lines.push('#include "judge.hpp"');
  lines.push("int main() {");
  lines.push("  crj::Input crj_in = crj::read_input();");
  sig.params.forEach((p, i) => {
    const t = cppName(p.type);
    lines.push(`  ${t} crj_p${i} = crj::Read<${t}>::get(crj_in);`);
    lines.push(`  crj::after_arg(crj_in, ${i}, ${n});`);
  });
  if (n === 0) lines.push("  crj_in.expect(']', \"인자 배열의 닫는 괄호 ]가 필요합니다\");");
  lines.push("  crj::release(crj_in);  // 입력 원문은 solution 호출 전에 해제");
  const args = sig.params.map((_, i) => `crj_p${i}`).join(", ");
  lines.push("  auto crj_t0 = std::chrono::steady_clock::now();");
  lines.push(`  ${cppName(sig.returnType)} crj_r = ${sig.name}(${args});`);
  lines.push("  auto crj_t1 = std::chrono::steady_clock::now();");
  lines.push(
    "  crj::report(crj_r, (long long)std::chrono::duration_cast<std::chrono::nanoseconds>(crj_t1 - crj_t0).count());",
  );
  lines.push("  return 0;");
  lines.push("}");
  return lines.join("\n") + "\n";
}

/** 문제 페이지에 보여 줄 초기 코드 */
export function starterCode(sig: Signature): string {
  const params = sig.params.map((p) => `${p.type} ${p.name}`).join(", ");
  const zero: Record<string, string> = {
    int: "0",
    "long long": "0",
    double: "0",
    bool: "false",
    string: '""',
  };
  const ret = zero[sig.returnType];
  return [
    "#include <string>",
    "#include <vector>",
    "",
    "using namespace std;",
    "",
    `${sig.returnType} ${sig.name}(${params}) {`,
    ret === undefined ? `    ${sig.returnType} answer;` : `    ${sig.returnType} answer = ${ret};`,
    "    return answer;",
    "}",
    "",
  ].join("\n");
}
