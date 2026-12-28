import { useEffect, useState } from "react";
import { api } from "../api";
import { caseLine, fmtScore, fmtTime } from "../format";
import type { CaseResult, Progress, RunResponse, SubmitResponse } from "../types";

export type Output =
  | { kind: "idle" }
  | { kind: "running"; what: "run" | "submit" }
  | { kind: "run"; data: RunResponse }
  | { kind: "submit"; data: SubmitResponse }
  | { kind: "error"; message: string };

function cls(c: CaseResult) {
  return c.verdict === "pass" ? "pass" : "fail";
}

function RunCase({ c, i }: { c: CaseResult; i: number }) {
  const inputs = Array.isArray(c.input) ? c.input : c.input ? [c.input] : [];
  return (
    <div className="case">
      <div className="case-title">
        테스트 {i + 1}
        {c.custom && <span className="tag">추가</span>} 〉 <span className={cls(c)}>{caseLine(c)}</span>
      </div>
      <div className="kv">
        <span className="k">입력값 〉</span>
        <span className="v mono">{inputs.join(", ")}</span>
      </div>
      {c.verdict === "pass" ? (
        <div className="kv">
          <span className="k">기댓값 〉</span>
          <span className="v mono">{c.expected}</span>
        </div>
      ) : (
        <div className="compare">
          <div>
            <span className="k">기댓값 〉</span>
            <span className="v mono">{c.expected}</span>
          </div>
          <div>
            <span className="k">실행 결과 〉</span>
            <span className="v mono fail">{c.actual ?? (c.verdict === "fail" ? "" : "-")}</span>
          </div>
        </div>
      )}
      {c.detail && <div className="detail">{c.detail}</div>}
      {c.stdout ? (
        <div className="kv">
          <span className="k">출력 〉</span>
          <pre className="v mono out">{c.stdout}</pre>
        </div>
      ) : null}
      {c.verdict !== "pass" && c.stderr ? (
        <div className="kv">
          <span className="k">stderr 〉</span>
          <pre className="v mono out">{c.stderr}</pre>
        </div>
      ) : null}
    </div>
  );
}

/** 끝난 케이스 수와 지난 시간 "12/30 · 8초". 오래 걸려도 멈춘 것이 아님을 보여 준다 */
export function ProgressCount({ label = false }: { label?: boolean }) {
  const [p, setP] = useState<Progress | null>(null);
  const [sec, setSec] = useState(0);
  useEffect(() => {
    const t0 = Date.now();
    const t = window.setInterval(() => {
      setSec(Math.floor((Date.now() - t0) / 1000));
      api.progress().then(setP, () => undefined);
    }, 500);
    return () => window.clearInterval(t);
  }, []);
  if (!p || p.total === 0) return null;
  return (
    <span className="progress">
      {label && p.label ? `${p.label} · ` : ""}
      {p.done}/{p.total} · {sec}초{sec >= 10 && ` (${label ? "문제마다 " : ""}보통 1분 안에 끝납니다)`}
    </span>
  );
}

export function ResultPanel({ out }: { out: Output }) {
  if (out.kind === "idle") return <div className="result-empty">실행 결과가 여기에 표시됩니다.</div>;
  if (out.kind === "running")
    return (
      <div className="result-empty">
        <span className="spinner" /> {out.what === "run" ? "코드를 실행하고 있습니다…" : "채점 중입니다…"} <ProgressCount />
      </div>
    );
  if (out.kind === "error") return <div className="result-error">{out.message}</div>;

  if (out.kind === "run") {
    const d = out.data;
    if (!d.compile.ok) return <CompileError message={d.compile.message} />;
    const passed = d.results.filter((c) => c.verdict === "pass").length;
    return (
      <div className="result">
        {d.results.map((c, i) => (
          <RunCase key={i} c={c} i={i} />
        ))}
        <div className={`summary ${passed === d.results.length ? "pass" : "fail"}`}>
          테스트 결과 〉 {d.results.length}개 중 {passed}개 성공
        </div>
        <Warnings text={d.compile.warnings} />
      </div>
    );
  }

  const d = out.data;
  if (d.mode === "real") {
    return (
      <div className="result">
        <div className="submitted">제출되었습니다. ({fmtTime(d.at)})</div>
        <p className="muted">
          실전 모드에서는 채점 결과가 시험 종료 후 리포트에서 공개됩니다. 여러 번 제출할 수 있으며 마지막 제출이 최종
          답안입니다.
        </p>
      </div>
    );
  }
  if (!d.compile.ok) return <CompileError message={d.compile.message} />;
  return (
    <div className="result">
      <div className="grade-title">채점 결과</div>
      {d.cases.map((c, i) => (
        <div key={i} className="grade-line">
          테스트 {i + 1} 〉 <span className={cls(c)}>{caseLine(c)}</span>
          {c.detail && <span className="muted small"> — {c.detail}</span>}
        </div>
      ))}
      <div className="grade-sum">
        <div>
          정확성: {fmtScore(d.score)} ({d.passed}/{d.total})
        </div>
        <div>
          합계: {fmtScore(d.score)} / {fmtScore(d.maxScore)}
        </div>
      </div>
      {d.cases.some((c) => c.reveal && c.verdict !== "pass") && (
        <>
          <div className="grade-title reveal-title">실패한 케이스</div>
          {d.cases.map((c, i) => (c.reveal && c.verdict !== "pass" ? <RunCase key={i} c={c} i={i} /> : null))}
        </>
      )}
      <Warnings text={d.compile.warnings} />
    </div>
  );
}

function Warnings({ text }: { text?: string }) {
  if (!text?.trim()) return null;
  return (
    <div className="warn-block">
      <div className="case-title">컴파일 경고</div>
      <pre className="mono compile-msg warn">{text}</pre>
    </div>
  );
}

function CompileError({ message }: { message: string }) {
  return (
    <div className="result">
      <div className="fail case-title">컴파일 에러</div>
      <pre className="mono compile-msg">{message}</pre>
    </div>
  );
}
