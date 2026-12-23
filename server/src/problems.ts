// problems/<세트>/... 읽기
import fs from "node:fs";
import path from "node:path";
import { config } from "./config.ts";
import { get, parseJson, type JVal } from "./judge/json.ts";
import { checkValue, normalizeSignature, type Signature } from "./judge/types.ts";
import type { CaseInput } from "./judge/engine.ts";

export interface Problem {
  id: string;
  title: string;
  tags: string[]; // 유형 태그 (시험 화면에는 보내지 않음, 코치용 자료에만 사용)
  score: number;
  timeLimitSec: number;
  memoryLimitMb?: number;
  signature: Signature;
  statement: string;
  examples: CaseInput[];
  hidden: CaseInput[];
}

export interface ProblemSet {
  id: string;
  name: string;
  timeLimitMin: number;
  problems: Problem[];
}

const ID_RE = /^[A-Za-z0-9_-]+$/;

function readJson(p: string): unknown {
  return JSON.parse(fs.readFileSync(p, "utf8"));
}

function loadCases(list: JVal | undefined, sig: Signature, where: string): CaseInput[] {
  if (!list) return [];
  if (list.k !== "arr") throw new Error(`${where}: 배열이어야 합니다`);
  return list.v.map((c, i) => {
    const input = get(c, "input");
    const output = get(c, "output");
    if (!input || input.k !== "arr" || !output) throw new Error(`${where}[${i}]: input(배열)과 output이 필요합니다`);
    if (input.v.length !== sig.params.length)
      throw new Error(`${where}[${i}]: 인자 ${sig.params.length}개가 필요한데 ${input.v.length}개입니다`);
    input.v.forEach((v, j) => {
      const e = checkValue(v, sig.params[j].type);
      if (e) throw new Error(`${where}[${i}] 인자 ${sig.params[j].name}: ${e}`);
    });
    const oe = checkValue(output, sig.returnType);
    if (oe) throw new Error(`${where}[${i}] output: ${oe}`);
    return { input, expected: output };
  });
}

export function loadProblem(setDir: string, id: string): Problem {
  const dir = path.join(setDir, id);
  const meta = readJson(path.join(dir, "meta.json")) as Record<string, unknown>;
  const signature = normalizeSignature(meta.signature);
  const tests = parseJson(fs.readFileSync(path.join(dir, "tests.json"), "utf8"));
  const where = `${path.basename(setDir)}/${id}/tests.json`;
  return {
    id,
    title: String(meta.title ?? id),
    tags: Array.isArray(meta.tags) ? meta.tags.map(String) : [],
    score: Number(meta.score ?? 100),
    timeLimitSec: Number(meta.timeLimitSec ?? 10),
    memoryLimitMb: meta.memoryLimitMb === undefined ? undefined : Number(meta.memoryLimitMb),
    signature,
    statement: fs.readFileSync(path.join(dir, "problem.md"), "utf8"),
    examples: loadCases(get(tests, "examples"), signature, `${where} examples`),
    hidden: loadCases(get(tests, "hidden"), signature, `${where} hidden`),
  };
}

// 세트 캐시: 세트 폴더 안 파일들의 수정 시각이 그대로면 다시 읽지 않는다 (git pull 하면 자동 갱신)
const cache = new Map<string, { stamp: string; set: ProblemSet }>();

function stampOf(setDir: string): string {
  const parts: string[] = [];
  const walk = (d: string) => {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) walk(p);
      else {
        const st = fs.statSync(p);
        parts.push(`${p}:${st.mtimeMs}:${st.size}`);
      }
    }
  };
  walk(setDir);
  return parts.sort().join("|");
}

export function loadSet(id: string, root = config.problemsDir): ProblemSet {
  if (!ID_RE.test(id)) throw new Error(`잘못된 세트 id: ${id}`);
  const setDir = path.join(root, id);
  const stamp = stampOf(setDir);
  const hit = cache.get(setDir);
  if (hit && hit.stamp === stamp) return hit.set;
  const set = readSet(id, setDir);
  cache.set(setDir, { stamp, set });
  return set;
}

function readSet(id: string, setDir: string): ProblemSet {
  const set = readJson(path.join(setDir, "set.json")) as { name?: string; timeLimitMin?: number; problems?: string[] };
  const ids = set.problems ?? [];
  for (const p of ids) if (!ID_RE.test(p)) throw new Error(`잘못된 문제 id: ${p}`);
  return {
    id,
    name: set.name ?? id,
    timeLimitMin: Number(set.timeLimitMin ?? 90),
    problems: ids.map((p) => loadProblem(setDir, p)),
  };
}

export function listSetIds(root = config.problemsDir): string[] {
  if (!fs.existsSync(root)) return [];
  return fs
    .readdirSync(root, { withFileTypes: true })
    .filter((d) => d.isDirectory() && ID_RE.test(d.name) && fs.existsSync(path.join(root, d.name, "set.json")))
    .map((d) => d.name)
    .sort((a, b) => a.localeCompare(b, "en", { numeric: true })); // mobility-2 < mobility-10
}
