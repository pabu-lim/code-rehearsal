import { useSyncExternalStore } from "react";

export interface Settings {
  flags: string;
  autocomplete: boolean;
  fontSize: number;
}

const KEY = "cr.settings";
export const DEFAULT_FLAGS = "-std=c++17 -O2";
const defaults: Settings = { flags: DEFAULT_FLAGS, autocomplete: false, fontSize: 14 };

let current: Settings = load();
const listeners = new Set<() => void>();

function load(): Settings {
  try {
    return { ...defaults, ...JSON.parse(localStorage.getItem(KEY) ?? "{}") };
  } catch {
    return defaults;
  }
}

export function getSettings() {
  return current;
}

export function setSettings(patch: Partial<Settings>) {
  current = { ...current, ...patch };
  localStorage.setItem(KEY, JSON.stringify(current));
  listeners.forEach((l) => l());
}

export function useSettings(): Settings {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    () => current,
  );
}

// ---- 시험별 브라우저 백업 (코드, 추가한 테스트 케이스) ----
export function localCode(examId: string, pid: string): { code: string; at: number } | null {
  try {
    return JSON.parse(localStorage.getItem(`cr.code.${examId}.${pid}`) ?? "null");
  } catch {
    return null;
  }
}
export function storeLocalCode(examId: string, pid: string, code: string, at: number) {
  localStorage.setItem(`cr.code.${examId}.${pid}`, JSON.stringify({ code, at }));
}
/** 다른 기기에서 이어받을 때: 이 브라우저에 남은 예전 코드·케이스가 새 내용을 덮지 않게 지운다 */
export function clearLocal(examId: string) {
  for (const k of Object.keys(localStorage))
    if (k.startsWith(`cr.code.${examId}.`) || k.startsWith(`cr.cases.${examId}.`)) localStorage.removeItem(k);
}
export function loadCases(examId: string, pid: string) {
  try {
    return JSON.parse(localStorage.getItem(`cr.cases.${examId}.${pid}`) ?? "[]");
  } catch {
    return [];
  }
}
export function storeCases(examId: string, pid: string, cases: unknown) {
  localStorage.setItem(`cr.cases.${examId}.${pid}`, JSON.stringify(cases));
}
