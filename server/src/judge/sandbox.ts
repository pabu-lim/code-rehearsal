// runbox 실행 래퍼. 입출력 파일은 여기서 열어 fd로 넘긴다(runbox는 파일을 열지 않는다).
import { spawn } from "node:child_process";
import fs from "node:fs";
import { config } from "../config.ts";

export interface SandboxReport {
  status: "exited" | "signaled" | "timeout" | "error";
  code: number;
  signal: number;
  wallMs: number;
  cpuMs: number;
  maxRssKb: number;
  sandboxUser: boolean;
  message?: string;
}

export interface SandboxOptions {
  mode: "run" | "compile";
  cwd: string;
  argv: string[];
  timeMs: number;
  memMb: number;
  stackMb?: number;
  fsizeMb?: number;
  stdinPath?: string;
  stdoutPath: string;
  stderrPath: string;
  resultPath?: string;
}

export function runSandbox(o: SandboxOptions): Promise<SandboxReport> {
  const fds: number[] = [];
  const open = (p: string | undefined, flag: string) => {
    const fd = fs.openSync(p ?? "/dev/null", flag, 0o600);
    fds.push(fd);
    return fd;
  };
  const stdin = open(o.stdinPath, "r");
  const stdout = open(o.stdoutPath, "w");
  const stderr = open(o.stderrPath, "w");
  const result = open(o.resultPath, "w");

  const args = [
    "--mode", o.mode,
    "--time-ms", String(Math.round(o.timeMs)),
    "--mem-mb", String(o.memMb),
    "--stack-mb", String(o.stackMb ?? config.runStackMb),
    "--fsize-mb", String(o.fsizeMb ?? config.outputLimitMb),
    "--cwd", o.cwd,
    "--", ...o.argv,
  ];

  return new Promise((resolve) => {
    const child = spawn(config.runbox, args, {
      stdio: [stdin, stdout, stderr, result, "pipe"],
      env: { PATH: "/usr/local/bin:/usr/bin:/bin", LANG: "C.UTF-8", TMPDIR: o.cwd },
    });
    let report = "";
    const pipe = child.stdio[4] as NodeJS.ReadableStream;
    pipe.setEncoding("utf8");
    pipe.on("data", (d: string) => (report += d));
    let finished = false;
    const done = (fallback: string) => {
      if (finished) return;
      finished = true;
      for (const fd of fds) fs.closeSync(fd);
      try {
        resolve(JSON.parse(report.trim().split("\n").pop() ?? ""));
      } catch {
        resolve({
          status: "error", code: -1, signal: 0, wallMs: 0, cpuMs: 0, maxRssKb: 0, sandboxUser: false,
          message: report || fallback,
        });
      }
    };
    child.on("error", (e) => done(`runbox 실행 실패: ${e.message}`));
    child.on("close", (code) => done(`runbox 종료 코드 ${code}`));
  });
}
