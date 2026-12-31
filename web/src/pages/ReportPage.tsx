import { useEffect, useState } from "react";
import { api } from "../api";
import { Markdown } from "../components/Markdown";
import { caseLine, fmtDateTime, fmtDuration, fmtScore, fmtTime } from "../format";
import { stalledMs } from "../process";
import { downloadMarkdown, examTotals, fmtElapsed, pauseSummary, toMarkdown } from "../report";
import type { Exam } from "../types";

export function ReportPage({ id, onHome }: { id: string; onHome: () => void }) {
  const [exam, setExam] = useState<Exam | null>(null);
  const [retryExam, setRetryExam] = useState<Exam | null>(null); // '다시 풀기' 기록 (코치용 복사에 함께 넣음)
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const [retrying, setRetrying] = useState(false);
  // 시간 제한 없이 최종 코드에서 다시 풀기 (이미 있으면 이어서)
  const retry = async (pid?: string) => {
    setRetrying(true);
    try {
      const e = await api.retry(id);
      location.hash = `#/retry/${e.id}${pid ? `/${pid}` : ""}`;
    } catch (err) {
      alert((err as Error).message);
      setRetrying(false);
    }
  };

  useEffect(() => {
    // 다시 풀기 기록까지 받은 뒤에 보여 줘야 복사할 때 빠지지 않는다
    Promise.all([api.exam(id), api.retryOf(id).catch(() => null)]).then(
      ([e, r]) => {
        setRetryExam(r);
        setExam(e);
      },
      (e) => setError((e as Error).message),
    );
  }, [id]);

  if (error)
    return (
      <div className="center-msg">
        <p className="error-text">{error}</p>
        <button className="btn" onClick={onHome}>
          처음으로
        </button>
      </div>
    );
  if (!exam) return <div className="center-msg">리포트를 불러오는 중…</div>;
  if (exam.endedAt === null)
    return (
      <div className="center-msg">
        <p>아직 진행 중인 시험입니다. 리포트는 시험 종료 후 볼 수 있습니다.</p>
        <button className="btn" onClick={onHome}>
          처음으로
        </button>
      </div>
    );

  const t = examTotals(exam);
  const copy = async () => {
    const md = toMarkdown(exam, retryExam);
    try {
      await navigator.clipboard.writeText(md);
    } catch {
      // 클립보드 API를 쓸 수 없는 환경 대비
      const ta = document.createElement("textarea");
      ta.value = md;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="page report">
      <header className="page-head">
        <button className="btn ghost" onClick={onHome}>
          ← 처음으로
        </button>
        <h1>시험 리포트</h1>
        <span className="grow" />
        <button className="btn" onClick={() => void retry()} disabled={retrying}>
          다시 풀기
        </button>
        <button className="btn primary" onClick={copy}>
          {copied ? "복사했습니다 ✓" : "코치용 복사"}
        </button>
        <button className="btn" onClick={() => downloadMarkdown(exam, retryExam)}>
          마크다운 다운로드
        </button>
      </header>

      <section className="card summary-card">
        <div className="big-score">
          {fmtScore(t.score)} <span>/ {fmtScore(t.max)}</span>
        </div>
        <div className="meta">
          <div>
            <b>{exam.setName}</b> <span className={`badge ${exam.mode}`}>{exam.mode === "real" ? "실전 모드" : "연습 모드"}</span>
          </div>
          <div>
            {fmtDateTime(exam.startedAt)} ~ {fmtTime(exam.endedAt)} · 사용 {fmtDuration(t.usedMs)} / {fmtDuration(exam.durationMs)}
            {exam.endReason === "timeout" && " · 시간 종료"}
            {pauseSummary(exam) && ` · ${pauseSummary(exam)} (사용 시간에서 제외)`}
          </div>
          <div className="muted">컴파일 옵션: {exam.flags}</div>
        </div>
      </section>

      <table className="score-table card">
        <thead>
          <tr>
            <th>문제</th>
            <th>점수</th>
            <th>걸린 시간</th>
            <th>코드 실행</th>
            <th>제출</th>
          </tr>
        </thead>
        <tbody>
          {t.reports.map((r, i) => (
            <tr key={r.rec.id}>
              <td>
                <a href={`#p-${r.rec.id}`}>
                  {i + 1}. {r.rec.title}
                </a>
              </td>
              <td className={r.score >= r.rec.maxScore ? "pass" : r.score > 0 ? "" : "fail"}>
                {fmtScore(r.score)} / {fmtScore(r.rec.maxScore)}
              </td>
              <td title={r.elapsedMs !== null ? "이 문제를 띄워 두고 푼 시간의 합 (다른 문제·일시정지 제외)" : "처음 연 뒤 마지막 제출까지 (다른 문제를 푼 시간도 포함)"}>
                {fmtElapsed(r)}
              </td>
              <td>{r.rec.runCount}회</td>
              <td>{r.rec.submissions.length}회</td>
            </tr>
          ))}
        </tbody>
      </table>

      {t.reports.map((r, i) => (
        <section key={r.rec.id} id={`p-${r.rec.id}`} className="card problem-report">
          <h2>
            문제 {i + 1}. {r.rec.title}{" "}
            <span className="muted">
              — {fmtScore(r.score)} / {fmtScore(r.rec.maxScore)}
            </span>
            <button className="btn small-btn retry-btn" onClick={() => void retry(r.rec.id)} disabled={retrying}>
              이 문제 다시 풀기
            </button>
          </h2>
          <div className="facts">
            <span>처음 연 시각 {r.rec.firstOpenedAt ? fmtTime(r.rec.firstOpenedAt) : "-"}</span>
            <span>걸린 시간 {fmtElapsed(r)}</span>
            <span>코드 실행 {r.rec.runCount}회</span>
            <span>제출 {r.rec.submissions.length}회</span>
          </div>

          {r.rec.submissions.length > 0 && (
            <>
              <h3>제출 기록</h3>
              <ul className="subs">
                {r.rec.submissions.map((s, k) => (
                  <li key={k}>
                    {fmtTime(s.at)} —{" "}
                    {s.compile && !s.compile.ok ? (
                      <span className="fail">컴파일 에러</span>
                    ) : (
                      <>
                        {fmtScore(s.score ?? 0)}점 ({s.passed}/{s.total} 통과)
                      </>
                    )}
                    {s.auto && <span className="tag">종료 시 자동 제출</span>}
                    {s.code !== undefined && (
                      <details>
                        <summary>제출한 코드</summary>
                        <pre className="mono box">{s.code}</pre>
                      </details>
                    )}
                  </li>
                ))}
              </ul>
            </>
          )}

          {!!r.rec.steps?.length && (
            <details>
              <summary>중간 기록 {r.rec.steps.length}개 (실행·제출하지 않은 동안 자동 저장, 코치용 복사에 포함)</summary>
              <ul className="subs">
                {r.rec.steps.map((s, k) => {
                  const stalled = stalledMs(exam, r.rec.id, s);
                  return (
                    <li key={k}>
                      {fmtTime(s.at)}
                      {stalled > 0 && ` — ${fmtDuration(stalled)} 동안 멈춤`}
                      <details>
                        <summary>이때 코드</summary>
                        <pre className="mono box">{s.code}</pre>
                      </details>
                    </li>
                  );
                })}
              </ul>
            </details>
          )}

          {r.final?.compile && !r.final.compile.ok ? (
            <>
              <h3 className="fail">최종 제출: 컴파일 에러</h3>
              <pre className="mono box">{r.final.compile.message}</pre>
            </>
          ) : r.final ? (
            <>
              <h3>숨은 케이스 결과</h3>
              <div className="case-grid">
                {(r.final.cases ?? []).map((c, k) => (
                  <div key={k} className={c.verdict === "pass" ? "pass" : "fail"}>
                    테스트 {k + 1} 〉 {caseLine(c)}
                  </div>
                ))}
              </div>
              {r.failed.length > 0 && <h3>실패한 케이스</h3>}
              {r.failed.map(({ n, c }) => (
                <div key={n} className="failed-case">
                  <div className="fail">
                    테스트 {n} — {caseLine(c)}
                  </div>
                  <table>
                    <tbody>
                      <tr>
                        <th>입력</th>
                        <td className="mono"><div className="clip">{String(c.input ?? "")}</div></td>
                      </tr>
                      <tr>
                        <th>기댓값</th>
                        <td className="mono"><div className="clip">{c.expected}</div></td>
                      </tr>
                      <tr>
                        <th>내 출력</th>
                        <td className="mono"><div className="clip">{c.actual ?? "-"}</div></td>
                      </tr>
                      {c.detail && (
                        <tr>
                          <th>상세</th>
                          <td>{c.detail}</td>
                        </tr>
                      )}
                      {c.stderr?.trim() && (
                        <tr>
                          <th>stderr</th>
                          <td className="mono"><div className="clip">{c.stderr}</div></td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              ))}
            </>
          ) : (
            <p className="muted">제출하지 않았습니다.</p>
          )}

          <h3>컴파일 경고 (-Wall)</h3>
          {r.warnings.trim() ? <pre className="mono box warn">{r.warnings}</pre> : <p className="muted">없음</p>}

          <details>
            <summary>최종 코드</summary>
            <pre className="mono box">{r.final?.code ?? r.rec.code}</pre>
          </details>
          <details>
            <summary>문제 지문</summary>
            <div className="statement light">
              <Markdown text={r.rec.statement} />
            </div>
          </details>
        </section>
      ))}
    </div>
  );
}
