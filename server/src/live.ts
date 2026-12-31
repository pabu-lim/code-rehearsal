// 진행 중인 시험의 클라우드 자동 저장과 기기 간 이어서 풀기.
//
// - 한 시험은 한 번에 한 기기만 바꾼다(담당 기기). 담당 기기는 바뀔 때마다 클라우드에 저장한다.
// - 저장은 "내가 마지막으로 본 문서 그대로일 때만"(updateTime 조건) 성공한다.
//   다른 기기가 [이어서 풀기]로 이어받으면 그 뒤 원래 기기의 저장은 거절되고, 원래 기기의 사본은 잠긴다(taken).
//   그래서 오래된 코드가 새 코드를 덮어쓰지 못한다.
// - 이 PC에만 있던 변경이 밀려날 때는 ~/.code-rehearsal/backup/ 에 남겨 둔다.
import fs from "node:fs";
import path from "node:path";
import { clockNow } from "./clock.ts";
import { config } from "./config.ts";
import {
  activeExam,
  deleteExam,
  finishExam,
  hooks,
  HttpError,
  isExpired,
  isRetry,
  listExams,
  loadExam,
  save,
  TAKEN_STATUS,
  type Exam,
} from "./exams.ts";
import { clearMeta, deviceId, getMeta, isTaken, setMeta } from "./liveState.ts";
import { loadSet } from "./problems.ts";
import { clockSkew, ConflictError, getNickname, getRemote, listLive, pushExam, syncConfig, syncErrorMessage, type RemoteDoc } from "./sync.ts";

export const syncOn = () => syncConfig() !== null && getNickname() !== "";

function tryLoad(id: string): Exam | null {
  try {
    return loadExam(id);
  } catch (err) {
    if (err instanceof HttpError && err.status === 404) return null;
    throw err;
  }
}
const inProgress = (e: Exam) => e.endedAt === null && !isRetry(e);
const ownedByNick = (e: Exam) => !e.owner || e.owner === getNickname();

// 클라우드 작업은 한 번에 하나씩 (조회·저장·이어받기가 엇갈리지 않도록)
let chain: Promise<unknown> = Promise.resolve();
function serial<T>(job: () => Promise<T>): Promise<T> {
  const p = chain.then(job);
  chain = p.catch(() => undefined);
  return p;
}

// ---------- 클라우드 → 이 PC ----------
const SKEW_MIN = 3000; // 이보다 작은 시계 차이는 네트워크 지연과 구분되지 않으므로 무시

/** 다른 기기의 시계로 적힌 시각을 이 PC 시계로 옮긴다 (남은 시간이 그대로이도록) */
function toLocalClock(e: Exam): Exam {
  const d = e.clock === undefined ? 0 : e.clock - clockSkew();
  if (Math.abs(d) < SKEW_MIN) return e;
  const add = <T extends number | null>(t: T): T => (t === null ? t : ((t + d) as T));
  return {
    ...e,
    startedAt: add(e.startedAt),
    endedAt: add(e.endedAt),
    pauses: e.pauses?.map((p) => ({ start: add(p.start), end: add(p.end) })),
    visits: e.visits?.map((v) => ({ ...v, at: add(v.at) })),
    handoffs: e.handoffs?.map(add),
    problems: e.problems.map((p) => ({
      ...p,
      codeSavedAt: add(p.codeSavedAt),
      changedAt: p.changedAt === undefined ? undefined : add(p.changedAt),
      firstOpenedAt: add(p.firstOpenedAt),
      submissions: p.submissions.map((s) => ({ ...s, at: add(s.at) })),
      runs: p.runs?.map((r) => ({ ...r, at: add(r.at) })),
      steps: p.steps?.map((s) => ({ ...s, at: add(s.at), until: add(s.until) })),
    })),
  };
}

function backup(e: Exam) {
  const dir = path.join(config.dataDir, "backup");
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, `${e.id}-${clockNow()}.json`), JSON.stringify(e));
}

/** 클라우드 문서가 내가 아는 것과 다를 때: 담당 기기를 보고 이 PC 사본을 맞춘다 */
function adopt(doc: RemoteDoc) {
  const { id } = doc.exam;
  const local = tryLoad(id);
  if (doc.exam.device === deviceId()) {
    // 내가 올렸는데 응답을 못 받았거나, 이 PC 사본이 없어진 경우
    if (!local || (local.endedAt === null && doc.exam.endedAt !== null)) save(doc.exam);
    setMeta(id, { updateTime: doc.updateTime, taken: false });
    return;
  }
  if (local && !isTaken(id) && (getMeta(id).dirty || local.endedAt !== null)) backup(local);
  const e = toLocalClock(doc.exam);
  if (e.endedAt !== null) {
    save({ ...e, syncedTo: getNickname() });
    clearMeta(id);
  } else {
    save({ ...e, syncedTo: undefined });
    setMeta(id, { updateTime: doc.updateTime, taken: true, dirty: false, savedAt: Date.parse(doc.updateTime) - clockSkew() });
  }
}

async function pullNow() {
  if (!syncOn()) return;
  const nick = getNickname();
  const seen = new Set<string>();
  for (const d of await listLive(nick)) {
    seen.add(d.id);
    if (getMeta(d.id).updateTime === d.updateTime) continue;
    const doc = await getRemote(nick, d.id);
    if (getNickname() !== nick) return; // 조회하는 사이에 닉네임을 바꿈
    if (doc) adopt(doc);
  }
  // 진행 중인 줄 알았는데 클라우드의 진행 중 목록에 없음 = 다른 기기에서 끝냈거나 삭제함
  for (const e of listExams()) {
    if (!inProgress(e) || !ownedByNick(e) || seen.has(e.id) || !getMeta(e.id).updateTime) continue;
    const doc = await getRemote(nick, e.id);
    if (getNickname() !== nick) return;
    if (doc) adopt(doc);
    else if (isTaken(e.id)) {
      deleteExam(e.id);
      clearMeta(e.id);
    } else {
      setMeta(e.id, { updateTime: undefined });
      touch(e.id, true);
    }
  }
}

let pulling: Promise<void> | null = null;
let lastPullAt = 0;
function pull(): Promise<void> {
  pulling ??= serial(pullNow)
    .then(() => void (lastPullAt = clockNow()))
    .finally(() => (pulling = null));
  return pulling;
}

const WAIT_MS = 4000; // 화면이 기다리는 최대 시간. 넘으면 이 PC 기록으로 진행한다
/** 클라우드와 맞춰 본다. 연결되지 않으면 false (이 PC 기록만으로 계속할 수 있게 오류를 던지지 않음) */
export async function check(minGapMs = 0): Promise<boolean> {
  if (!syncOn()) return false;
  if (clockNow() - lastPullAt < minGapMs) return true;
  let timer: NodeJS.Timeout | undefined;
  try {
    return await Promise.race([
      pull().then(() => true),
      new Promise<boolean>((r) => (timer = setTimeout(() => r(false), WAIT_MS))),
    ]);
  } catch (err) {
    syncErrorMessage(err);
    return false;
  } finally {
    clearTimeout(timer);
  }
}

// ---------- 이 PC → 클라우드 ----------
const URGENT_MS = 300; // 시작·실행·제출·일시정지 직후
const CODE_MS = 1000; // 코드 입력이 멈춘 뒤
const GAP_MS = 5000; // 코드 입력 중에는 이 간격으로 (무료 쓰기 한도 보호)
const timers = new Map<string, { timer: NodeJS.Timeout; due: number }>();
const lastPush = new Map<string, number>();
const fails = new Map<string, number>();
const seq = new Map<string, number>();
const dirtySince = new Map<string, number>();

function schedule(id: string, delay: number) {
  const due = clockNow() + delay;
  const cur = timers.get(id);
  if (cur && cur.due <= due) return;
  clearTimeout(cur?.timer);
  timers.set(id, {
    due,
    timer: setTimeout(() => {
      timers.delete(id);
      void pushLive(id);
    }, delay),
  });
}

/** 진행 중인 시험이 바뀜 → 곧 클라우드에 저장 */
export function touch(id: string, urgent: boolean) {
  if (!syncOn()) return;
  const e = tryLoad(id);
  if (!e || !inProgress(e) || !ownedByNick(e) || isTaken(id)) return;
  seq.set(id, (seq.get(id) ?? 0) + 1);
  if (!dirtySince.has(id)) dirtySince.set(id, clockNow());
  if (!getMeta(id).dirty) setMeta(id, { dirty: true });
  schedule(id, urgent ? URGENT_MS : Math.max(CODE_MS, (lastPush.get(id) ?? 0) + GAP_MS - clockNow()));
}
hooks.changed = touch;

/** 화면을 벗어남: 밀려 있는 저장을 기다리지 않고 바로 올린다 */
export function hurry(id: string) {
  if (syncOn() && getMeta(id).dirty) schedule(id, 0);
}

async function pushLive(id: string): Promise<void> {
  try {
    await serial(async () => {
      for (let attempt = 0; attempt < 3; attempt++) {
        const e = tryLoad(id);
        if (!syncOn() || !e || !inProgress(e) || !ownedByNick(e) || isTaken(id)) return;
        const at = seq.get(id) ?? 0;
        const { updateTime } = getMeta(id);
        try {
          const t = await pushExam(getNickname(), e, updateTime ? { updateTime } : { exists: false });
          lastPush.set(id, clockNow());
          const clean = (seq.get(id) ?? 0) === at;
          setMeta(id, { updateTime: t, savedAt: clockNow(), dirty: !clean });
          if (clean) dirtySince.delete(id);
          return;
        } catch (err) {
          if (!(err instanceof ConflictError)) throw err;
          // 다른 기기가 이어받았거나, 지난 저장의 응답을 못 받음 → 문서를 보고 판단
          const doc = await getRemote(getNickname(), id);
          if (doc) adopt(doc);
          else setMeta(id, { updateTime: undefined });
        }
      }
      throw new Error("클라우드 저장이 다른 저장과 계속 겹칩니다"); // 잠시 뒤 다시
    });
    fails.delete(id);
  } catch (err) {
    syncErrorMessage(err);
    const n = fails.get(id) ?? 0;
    fails.set(id, n + 1);
    schedule(id, Math.min(60_000, 5000 * 2 ** n));
  }
}

/** 끝난 시험 저장. 그사이 다른 기기가 이어받았으면 그쪽 기록을 따른다 */
export function pushEnded(id: string): Promise<void> {
  return serial(async () => {
    const nick = getNickname();
    let e = tryLoad(id);
    if (!syncOn() || !e || e.endedAt === null || isRetry(e) || !ownedByNick(e) || e.syncedTo === nick) return;
    const { updateTime } = getMeta(id);
    try {
      await pushExam(nick, e, updateTime ? { updateTime } : undefined);
    } catch (err) {
      if (!(err instanceof ConflictError)) throw err;
      const doc = await getRemote(nick, id);
      if (doc && doc.exam.device !== deviceId()) return adopt(doc);
      await pushExam(nick, e, doc ? { updateTime: doc.updateTime } : { exists: false });
    }
    e = loadExam(id);
    save({ ...e, owner: e.owner ?? nick, syncedTo: nick });
    clearMeta(id);
    dirtySince.delete(id);
  });
}

/** 채점기를 끄기 전에 아직 올리지 못한 변경을 저장 (최대 ms) */
export async function flush(ms: number) {
  const jobs = [...timers.keys()].map((id) => {
    clearTimeout(timers.get(id)?.timer);
    timers.delete(id);
    return pushLive(id);
  });
  if (!jobs.length) return;
  await Promise.race([Promise.all(jobs), new Promise((r) => setTimeout(r, ms))]);
}

// ---------- 이어서 풀기 ----------
/** 다른 기기에서 진행 중인 시험을 이 기기로 이어받는다. (그사이 끝났으면 끝난 기록을 돌려준다) */
export function takeover(id: string): Promise<Exam> {
  return serial(async () => {
    const mine = tryLoad(id);
    if (mine && !isTaken(id)) return mine;
    if (!syncOn()) throw new HttpError(409, "클라우드 저장이 꺼져 있어 이어받을 수 없습니다");
    const nick = getNickname();
    try {
      for (let attempt = 0; attempt < 5; attempt++) {
        const doc = await getRemote(nick, id);
        if (!doc) throw new HttpError(404, "클라우드에 이 시험이 없습니다");
        if (doc.exam.endedAt !== null) {
          adopt(doc);
          return loadExam(id);
        }
        checkSet(doc.exam);
        const now = clockNow();
        const e = toLocalClock(doc.exam);
        const next: Exam = {
          ...e,
          owner: nick,
          syncedTo: undefined,
          handoffs: [...(e.handoffs ?? []), now],
          // 저장 시각이 이 PC 시계보다 앞서 있으면 이 PC의 저장이 무시되므로 맞춘다
          problems: e.problems.map((p) => ({ ...p, codeSavedAt: Math.min(p.codeSavedAt, now) })),
        };
        try {
          const updateTime = await pushExam(nick, next, { updateTime: doc.updateTime });
          save(next);
          setMeta(id, { updateTime, taken: false, dirty: false, savedAt: clockNow() });
          dirtySince.delete(id);
          lastPush.set(id, clockNow());
          return next;
        } catch (err) {
          if (!(err instanceof ConflictError)) throw err; // 원래 기기가 방금 저장함 → 새 내용으로 다시
        }
      }
      throw new HttpError(409, "다른 기기에서 계속 저장하고 있습니다. 잠시 뒤 다시 시도하세요.");
    } catch (err) {
      if (err instanceof HttpError) throw err;
      throw new HttpError(502, syncErrorMessage(err));
    }
  });
}

/** 이 PC의 채점기에 이 시험의 문제가 모두 있는지 */
function checkSet(e: Exam) {
  try {
    const ids = new Set(loadSet(e.setId).problems.map((p) => p.id));
    if (e.problems.every((p) => ids.has(p.id))) return;
  } catch {
    // 세트가 없음
  }
  throw new HttpError(409, `이 PC의 채점기에 '${e.setName}' 문제가 없습니다. 첫 화면 아래 [업데이트 후 다시 시작]을 누른 뒤 다시 시도하세요.`);
}

const ELSEWHERE_GRACE_MS = 120_000; // 담당 기기가 스스로 종료·채점할 시간

/** 클라우드와 맞춘 뒤 진행 중인 시험을 돌려준다. 시간이 지난 시험은 저장된 코드로 자동 종료한다. */
export async function resolveActive(): Promise<{ exam: Exam | null; cloudOk: boolean }> {
  const cloudOk = await check();
  let e = activeExam();
  if (e && isTaken(e.id) && cloudOk && isExpired(e, ELSEWHERE_GRACE_MS)) {
    // 담당 기기가 꺼진 채 시간이 끝남 → 이 기기가 대신 종료
    try {
      e = await takeover(e.id);
    } catch (err) {
      console.error("다른 기기의 시험 자동 종료 실패:", (err as Error).message);
    }
  }
  if (e && !isTaken(e.id) && isExpired(e)) {
    try {
      e = await finishExam(e.id, {}, "timeout");
      void pushEnded(e.id).catch(syncErrorMessage);
    } catch (err) {
      if (!(err instanceof HttpError) || err.status !== TAKEN_STATUS) throw err;
      e = activeExam(); // 채점하는 사이에 다른 기기가 이어받음
    }
  }
  return { exam: e && e.endedAt === null ? e : null, cloudOk };
}

/** 시험 화면이 주기적으로 묻는 상태 */
export async function liveStatus(id: string) {
  await check(8000);
  const e = tryLoad(id);
  const since = dirtySince.get(id);
  return {
    state: !e || e.endedAt !== null ? ("ended" as const) : isTaken(id) ? ("taken" as const) : ("mine" as const),
    unsavedMs: syncOn() && since !== undefined ? clockNow() - since : 0,
  };
}

/** 닉네임을 바꾸면 예전 닉네임의 '다른 기기에서 진행 중' 사본은 필요 없다 */
export function dropTakenCopies() {
  for (const e of listExams())
    if (inProgress(e) && isTaken(e.id)) {
      deleteExam(e.id);
      clearMeta(e.id);
    }
}

/** 채점기를 켤 때: 지난번에 못 올린 진행 중 시험을 올리고, 다른 기기에서 바뀐 것을 받아 온다 */
export async function startLive() {
  await check();
  for (const e of listExams()) if (inProgress(e) && !isTaken(e.id)) touch(e.id, true);
}
