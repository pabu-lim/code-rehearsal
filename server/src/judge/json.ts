// 숫자 표기를 그대로 보존하는 JSON 파서.
// JSON.parse는 2^53을 넘는 long long 값을 잃어버리므로 채점 비교에 쓰지 않는다.

export type JVal =
  | { k: "null" }
  | { k: "bool"; v: boolean }
  | { k: "num"; v: string }
  | { k: "str"; v: string }
  | { k: "arr"; v: JVal[] }
  | { k: "obj"; v: [string, JVal][] };

export class JsonError extends Error {}

const NUM = /-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?/y;

export function parseJson(text: string): JVal {
  let i = 0;
  const ws = () => {
    while (i < text.length && " \t\r\n".includes(text[i])) i++;
  };
  const err = (m: string): never => {
    throw new JsonError(`${m} (위치 ${i})`);
  };
  const str = (): string => {
    // 문자열 리터럴 구간을 찾아 JSON.parse로 해석(이스케이프 처리 위임)
    const st = i;
    i++;
    while (i < text.length && text[i] !== '"') {
      if (text[i] === "\\") i++;
      i++;
    }
    if (i >= text.length) err("문자열이 닫히지 않았습니다");
    i++;
    const raw = text.slice(st + 1, i - 1);
    if (!raw.includes("\\")) return raw;
    try {
      return JSON.parse(text.slice(st, i));
    } catch {
      return err("잘못된 문자열");
    }
  };
  const value = (): JVal => {
    ws();
    if (i >= text.length) err("JSON이 끝났습니다");
    const c = text[i];
    if (c === "[") {
      i++;
      const v: JVal[] = [];
      ws();
      if (text[i] === "]") {
        i++;
        return { k: "arr", v };
      }
      for (;;) {
        v.push(value());
        ws();
        if (text[i] === ",") {
          i++;
          continue;
        }
        if (text[i] === "]") {
          i++;
          return { k: "arr", v };
        }
        err("배열 형식 오류");
      }
    }
    if (c === "{") {
      i++;
      const v: [string, JVal][] = [];
      ws();
      if (text[i] === "}") {
        i++;
        return { k: "obj", v };
      }
      for (;;) {
        ws();
        if (text[i] !== '"') err("객체 키가 필요합니다");
        const key = str();
        ws();
        if (text[i] !== ":") err("':'가 필요합니다");
        i++;
        v.push([key, value()]);
        ws();
        if (text[i] === ",") {
          i++;
          continue;
        }
        if (text[i] === "}") {
          i++;
          return { k: "obj", v };
        }
        err("객체 형식 오류");
      }
    }
    if (c === '"') return { k: "str", v: str() };
    if (text.startsWith("true", i)) {
      i += 4;
      return { k: "bool", v: true };
    }
    if (text.startsWith("false", i)) {
      i += 5;
      return { k: "bool", v: false };
    }
    if (text.startsWith("null", i)) {
      i += 4;
      return { k: "null" };
    }
    NUM.lastIndex = i;
    const m = NUM.exec(text);
    if (!m) return err(`알 수 없는 값`);
    i += m[0].length;
    return { k: "num", v: m[0] };
  };
  const v = value();
  ws();
  if (i !== text.length) err("JSON 뒤에 남은 문자가 있습니다");
  return v;
}

/** 채점기에 넘기는 압축 표기 */
export function stringify(j: JVal): string {
  switch (j.k) {
    case "null":
      return "null";
    case "bool":
      return j.v ? "true" : "false";
    case "num":
      return j.v;
    case "str":
      return JSON.stringify(j.v);
    case "arr":
      return "[" + j.v.map(stringify).join(",") + "]";
    case "obj":
      return "{" + j.v.map(([k, v]) => JSON.stringify(k) + ":" + stringify(v)).join(",") + "}";
  }
}

/** 화면 표시용 (프로그래머스처럼 ", " 구분) */
export function display(j: JVal): string {
  switch (j.k) {
    case "arr":
      return "[" + j.v.map(display).join(", ") + "]";
    case "obj":
      return "{" + j.v.map(([k, v]) => JSON.stringify(k) + ": " + display(v)).join(", ") + "}";
    default:
      return stringify(j);
  }
}

/** 객체 안의 특정 키 값 */
export function get(j: JVal, key: string): JVal | undefined {
  if (j.k !== "obj") return undefined;
  const e = j.v.find(([k]) => k === key);
  return e?.[1];
}
