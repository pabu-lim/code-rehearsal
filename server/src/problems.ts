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
    score: Number(meta.score ?? 100),
    timeLimitSec: Number(meta.timeLimitSec ?? 10),
    memoryLimitMb: meta.memoryLimitMb === undefined ? undefined : Number(meta.memoryLimitMb),
    signature,
    statement: fs.readFileSync(path.join(dir, "problem.md"), "utf8"),
    examples: loadCases(get(tests, "examples"), signature, `${where} examples`),
    hidden: loadCases(get(tests, "hidden"), signature, `${where} hidden`),
  };
}

export function loadSet(id: string, root = config.problemsDir): ProblemSet {
  if (!ID_RE.test(id)) throw new Error(`잘못된 세트 id: ${id}`);
  const setDir = path.join(root, id);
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
    .sort();
}
