import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
export const ROOT = path.resolve(here, "../..");

export const INSTALLED_RUNBOX = "/usr/local/lib/code-rehearsal/runbox";
const uid = typeof process.getuid === "function" ? process.getuid() : 0;

export const config = {
  port: Number(process.env.CR_PORT ?? 7878),
  host: process.env.CR_HOST ?? "127.0.0.1",
  problemsDir: process.env.CR_PROBLEMS_DIR ?? path.join(ROOT, "problems"),
  webDir: process.env.CR_WEB_DIR ?? path.join(ROOT, "web/dist"),
  // install.sh가 setuid root로 설치한 실행기를 우선 사용
  runbox:
    process.env.CR_RUNBOX ??
    (fs.existsSync(INSTALLED_RUNBOX) ? INSTALLED_RUNBOX : path.join(ROOT, "native/build/runbox")),
  harnessHeader: path.join(ROOT, "native/judge.hpp"),
  // 샌드박스 사용자가 접근해야 하므로 홈 디렉터리(권한 0750) 밖에 둔다
  workDir: process.env.CR_WORK_DIR ?? path.join(os.tmpdir(), `code-rehearsal-${uid}`),
  dataDir: process.env.CR_DATA_DIR ?? path.join(os.homedir(), ".code-rehearsal"),
  cxx: process.env.CR_CXX ?? "g++",
  defaultFlags: "-std=c++17 -O2",
  compileTimeMs: 30_000,
  compileMemMb: 2048,
  // 케이스당 메모리 제한 기본값 (문제별로 meta.json의 memoryLimitMb로 바꿀 수 있음)
  runMemMb: Number(process.env.CR_RUN_MEM_MB ?? 128),
  runStackMb: Number(process.env.CR_RUN_STACK_MB ?? 8),
  outputLimitMb: 16,
  maxQueue: 5,
};
