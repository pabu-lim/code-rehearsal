// 진행 중인 시험의 클라우드 저장 상태 (이 PC에만 보관: ~/.code-rehearsal/live.json, device.json)
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { config } from "./config.ts";

export interface LiveMeta {
  updateTime?: string; // 이 PC가 마지막으로 확인한 클라우드 문서의 수정 시각 (조건부 저장에 사용)
  savedAt?: number; // 클라우드에 마지막으로 저장된 시각 (이 PC 시계)
  dirty?: boolean; // 아직 클라우드에 올리지 못한 변경이 있음
  taken?: boolean; // 다른 기기가 이어받아 풀고 있음 (이 PC 사본은 잠금)
}

const file = () => path.join(config.dataDir, "live.json");
let cache: Record<string, LiveMeta> | null = null;

function all(): Record<string, LiveMeta> {
  if (!cache) {
    try {
      cache = JSON.parse(fs.readFileSync(file(), "utf8")) as Record<string, LiveMeta>;
    } catch {
      cache = {};
    }
  }
  return cache;
}
function write() {
  fs.mkdirSync(config.dataDir, { recursive: true });
  fs.writeFileSync(`${file()}.tmp`, JSON.stringify(all()));
  fs.renameSync(`${file()}.tmp`, file());
}

export const getMeta = (id: string): LiveMeta => all()[id] ?? {};
export function setMeta(id: string, patch: LiveMeta) {
  all()[id] = { ...getMeta(id), ...patch };
  write();
}
export function clearMeta(id: string) {
  if (!(id in all())) return;
  delete all()[id];
  write();
}
export const isTaken = (id: string) => getMeta(id).taken === true;

/** 이 PC를 구분하는 임의의 값 (PC 이름 같은 개인정보는 쓰지 않는다) */
let device = "";
export function deviceId(): string {
  if (device) return device;
  const p = path.join(config.dataDir, "device.json");
  try {
    device = String(JSON.parse(fs.readFileSync(p, "utf8")).id ?? "");
  } catch {
    // 처음 실행
  }
  if (!device) {
    device = crypto.randomUUID();
    fs.mkdirSync(config.dataDir, { recursive: true });
    fs.writeFileSync(p, JSON.stringify({ id: device }));
  }
  return device;
}
