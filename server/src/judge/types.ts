// 문제 시그니처에서 지원하는 타입과 값 검사·비교
import { display, type JVal } from "./json.ts";

export const SUPPORTED_TYPES = [
  "int",
  "long long",
  "double",
  "bool",
  "string",
  "vector<int>",
  "vector<long long>",
  "vector<string>",
  "vector<vector<int>>",
  "vector<vector<string>>",
] as const;
export type CppType = (typeof SUPPORTED_TYPES)[number];

export interface Param {
  name: string;
  type: CppType;
}
export interface Signature {
  returnType: CppType;
  name: string;
  params: Param[];
}

export function normalizeType(t: string): CppType {
  const n = t
    .replace(/std::/g, "")
    .replace(/\s+/g, " ")
    .replace(/\s*<\s*/g, "<")
    .replace(/\s*>\s*/g, ">")
    .trim();
  if ((SUPPORTED_TYPES as readonly string[]).includes(n)) return n as CppType;
  throw new Error(`지원하지 않는 타입: ${t}`);
}

export function normalizeSignature(sig: unknown): Signature {
  const s = sig as { returnType?: string; name?: string; params?: { name?: string; type?: string }[] };
  if (!s || typeof s.returnType !== "string" || !Array.isArray(s.params)) throw new Error("signature 형식 오류");
  const name = s.name ?? "solution";
  if (!/^[A-Za-z_]\w*$/.test(name)) throw new Error(`함수 이름 오류: ${name}`);
  return {
    returnType: normalizeType(s.returnType),
    name,
    params: s.params.map((p, idx) => {
      const pn = p.name ?? `p${idx}`;
      if (!/^[A-Za-z_]\w*$/.test(pn)) throw new Error(`매개변수 이름 오류: ${pn}`);
      return { name: pn, type: normalizeType(String(p.type)) };
    }),
  };
}

/** C++ 코드에 쓸 완전한 타입 이름 */
export function cppName(t: CppType): string {
  return t.replace(/vector/g, "std::vector").replace(/string/g, "std::string");
}

function inner(t: string): string | null {
  const m = /^vector<(.*)>$/.exec(t);
  return m ? m[1] : null;
}

const INT_RE = /^-?\d+$/;
const LIMITS: Record<string, [bigint, bigint]> = {
  int: [-(2n ** 31n), 2n ** 31n - 1n],
  "long long": [-(2n ** 63n), 2n ** 63n - 1n],
};

/** 값이 타입에 맞는지 검사. 맞으면 null, 아니면 오류 메시지 */
export function checkValue(v: JVal, t: string): string | null {
  const el = inner(t);
  if (el) {
    if (v.k !== "arr") return `${t}에는 배열이 필요합니다: ${display(v)}`;
    for (const e of v.v) {
      const r = checkValue(e, el);
      if (r) return r;
    }
    return null;
  }
  switch (t) {
    case "int":
    case "long long": {
      if (v.k !== "num" || !INT_RE.test(v.v)) return `${t}에는 정수가 필요합니다: ${display(v)}`;
      if (v.v.length <= 9) return null; // |값| < 10억: int, long long 모두 범위 안 (빠른 경로)
      const n = BigInt(v.v);
      const [lo, hi] = LIMITS[t];
      if (n < lo || n > hi) return `${t} 범위를 벗어났습니다: ${v.v}`;
      return null;
    }
    case "double":
      return v.k === "num" ? null : `double에는 숫자가 필요합니다: ${display(v)}`;
    case "bool":
      return v.k === "bool" ? null : `bool에는 true/false가 필요합니다: ${display(v)}`;
    case "string":
      return v.k === "str" ? null : `string에는 "문자열"이 필요합니다: ${display(v)}`;
  }
  return `알 수 없는 타입 ${t}`;
}

export const DOUBLE_EPS = 1e-6;

/** 반환값 비교. double은 절대/상대 오차 1e-6까지 정답 */
export function valuesEqual(actual: JVal, expected: JVal, t: string): boolean {
  const el = inner(t);
  if (el) {
    if (actual.k !== "arr" || expected.k !== "arr" || actual.v.length !== expected.v.length) return false;
    return actual.v.every((a, i) => valuesEqual(a, expected.v[i], el));
  }
  switch (t) {
    case "int":
    case "long long":
      if (actual.k !== "num" || expected.k !== "num") return false;
      if (INT_RE.test(actual.v) && INT_RE.test(expected.v)) return BigInt(actual.v) === BigInt(expected.v);
      return Number(actual.v) === Number(expected.v);
    case "double": {
      if (actual.k !== "num" || expected.k !== "num") return false;
      const a = Number(actual.v);
      const e = Number(expected.v);
      const diff = Math.abs(a - e);
      return diff <= DOUBLE_EPS || diff <= DOUBLE_EPS * Math.abs(e);
    }
    case "bool":
      return actual.k === "bool" && expected.k === "bool" && actual.v === expected.v;
    case "string":
      return actual.k === "str" && expected.k === "str" && actual.v === expected.v;
  }
  return false;
}
