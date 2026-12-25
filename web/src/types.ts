export type Verdict = "pass" | "fail" | "tle" | "mle" | "rte" | "input_error" | "error";

export interface Param {
  name: string;
  type: string;
}
export interface Signature {
  returnType: string;
  name: string;
  params: Param[];
}

export interface Example {
  input: string[];
  output: string;
  inputDisplay: string[];
  outputDisplay: string;
}

export interface SetProblem {
  id: string;
  title: string;
  score: number;
  timeLimitSec: number;
  signature: Signature;
  statement: string;
  starter: string;
  examples: Example[];
}

export interface ProblemSet {
  id: string;
  name: string;
  timeLimitMin: number;
  problems: SetProblem[];
}

export interface SetSummary {
  id: string;
  name: string;
  timeLimitMin: number;
  problemCount: number;
  totalScore: number;
  error?: string;
}

export interface CaseResult {
  verdict: Verdict;
  timeMs: number | null;
  memMb: number;
  expected?: string;
  actual?: string;
  stdout?: string;
  stderr?: string;
  detail?: string;
  input?: string | string[];
  custom?: boolean;
  reveal?: boolean; // 다시 풀기: 숨은 케이스 내용까지 공개
}

export interface CompileInfo {
  ok: boolean;
  message: string;
  warnings?: string;
  ms?: number;
}

export interface Submission {
  at: number;
  auto: boolean;
  code?: string;
  flags?: string;
  compile?: CompileInfo;
  passed?: number;
  total?: number;
  score?: number;
  cases?: CaseResult[];
}

export interface RunCase {
  custom: boolean;
  verdict: Verdict;
  timeMs: number | null;
  input?: string;
  expected?: string;
  actual?: string;
  detail?: string;
}
export interface RunRecord {
  at: number;
  code: string;
  compile: { ok: boolean; message: string };
  cases: RunCase[];
}

export interface ProblemRecord {
  id: string;
  title: string;
  maxScore: number;
  statement: string;
  starter: string;
  code: string;
  codeSavedAt: number;
  firstOpenedAt: number | null;
  runCount: number;
  lastRunWarnings?: string;
  submissions: Submission[];
  runs?: RunRecord[]; // 코드 실행 기록 (시험이 끝난 뒤에만 온다)
}

export interface Exam {
  id: string;
  setId: string;
  setName: string;
  mode: "real" | "practice";
  flags: string;
  startedAt: number;
  durationMs: number;
  endedAt: number | null;
  endReason: "manual" | "timeout" | null;
  deadline: number;
  serverNow: number;
  paused: boolean; // 일시정지 중인지
  pausedMs: number; // 일시정지한 시간의 합
  pauses?: { start: number; end: number | null }[];
  visits?: { at: number; pid: string }[]; // 문제를 옮겨 다닌 순서
  problems: ProblemRecord[];
  retryOf?: string; // '다시 풀기' 세션이면 원래 시험 id
}

export interface ExamSummary {
  id: string;
  setId: string;
  setName: string;
  mode: "real" | "practice";
  startedAt: number;
  endedAt: number | null;
  durationMs: number;
  score: number | null;
  maxScore: number;
  where?: "local" | "cloud" | "both";
}

export interface History {
  items: ExamSummary[];
  syncError: string;
}

export interface Profile {
  nickname: string;
  sync: { configured: boolean; lastOkAt: number; lastError: string };
}

export interface RunResponse {
  compile: CompileInfo;
  results: CaseResult[];
}

export type SubmitResponse =
  | { mode: "real"; at: number }
  | {
      mode: "practice";
      at: number;
      compile: CompileInfo;
      passed: number;
      total: number;
      score: number;
      maxScore: number;
      cases: CaseResult[];
    };

export interface CustomCase {
  input: string[];
  output: string;
}
