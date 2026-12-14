import { useEffect, useState } from "react";
import { api } from "../api";
import { SettingsDialog } from "../components/SettingsDialog";
import { fmtDateTime, fmtDuration, fmtScore } from "../format";
import { getSettings, useSettings } from "../settings";
import type { Exam, ExamSummary, SetSummary } from "../types";

export function HomePage({ onExam, onReport }: { onExam: () => void; onReport: (id: string) => void }) {
  const settings = useSettings();
  const [sets, setSets] = useState<SetSummary[] | null>(null);
  const [active, setActive] = useState<Exam | null>(null);
  const [history, setHistory] = useState<ExamSummary[]>([]);
  const [setId, setSetId] = useState("");
  const [mode, setMode] = useState<"real" | "practice">("real");
  const [minutes, setMinutes] = useState<number | "">("");
  const [error, setError] = useState("");
  const [starting, setStarting] = useState(false);
  const [showSettings, setShowSettings] = useState(false);

  const refresh = () => {
    setError("");
    Promise.all([api.sets(), api.active(), api.exams()]).then(
      ([s, a, h]) => {
        setSets(s);
        setActive(a);
        setHistory(h.filter((x) => x.endedAt !== null));
        setSetId((cur) => cur || s.find((x) => !x.error)?.id || "");
      },
      (e) => setError((e as Error).message),
    );
  };
  useEffect(refresh, []);

  const sel = sets?.find((s) => s.id === setId);

  const start = async () => {
    if (!sel) return;
    setStarting(true);
    try {
      await api.start(sel.id, mode, getSettings().flags, minutes === "" ? undefined : minutes);
      sessionStorage.setItem("cr.tab", "0");
      onExam();
    } catch (e) {
      setError((e as Error).message);
      setStarting(false);
    }
  };

  return (
    <div className="page home">
      <header className="page-head">
        <h1>코드 리허설</h1>
        <span className="muted">C++ 모의 코딩테스트</span>
        <span className="grow" />
        <button className="btn ghost" onClick={() => setShowSettings(true)}>
          설정
        </button>
      </header>

      {error && (
        <div className="card error-card">
          <p className="error-text">{error}</p>
          <button className="btn" onClick={refresh}>
            다시 시도
          </button>
        </div>
      )}

      {active && (
        <div className="card active-card">
          <div>
            <b>진행 중인 시험</b>: {active.setName} ({active.mode === "real" ? "실전" : "연습"} 모드) · 남은 시간{" "}
            {fmtDuration(active.deadline - active.serverNow)}
          </div>
          <button className="btn primary" onClick={onExam}>
            이어서 풀기
          </button>
        </div>
      )}

      {!active && sets && (
        <section className="card">
          <h2>1. 시험 세트</h2>
          {sets.length === 0 && <p className="muted">problems 폴더에 문제 세트가 없습니다.</p>}
          <div className="choices">
            {sets.map((s) => (
              <label key={s.id} className={`choice ${setId === s.id ? "on" : ""} ${s.error ? "disabled" : ""}`}>
                <input type="radio" name="set" disabled={!!s.error} checked={setId === s.id} onChange={() => setSetId(s.id)} />
                <div>
                  <b>{s.name}</b>
                  {s.error ? (
                    <div className="error-text small">문제 파일 오류: {s.error}</div>
                  ) : (
                    <div className="muted small">
                      {s.problemCount}문제 · {s.totalScore}점 · {s.timeLimitMin}분
                    </div>
                  )}
                </div>
              </label>
            ))}
          </div>

          <h2>2. 모드</h2>
          <div className="choices">
            <label className={`choice ${mode === "real" ? "on" : ""}`}>
              <input type="radio" name="mode" checked={mode === "real"} onChange={() => setMode("real")} />
              <div>
                <b>실전 모드</b>
                <div className="muted small">제출하면 "제출되었습니다"만 표시. 마지막 제출이 최종. 결과는 시험 종료 후 리포트에서 공개.</div>
              </div>
            </label>
            <label className={`choice ${mode === "practice" ? "on" : ""}`}>
              <input type="radio" name="mode" checked={mode === "practice"} onChange={() => setMode("practice")} />
              <div>
                <b>연습 모드</b>
                <div className="muted small">제출하면 숨은 케이스별 통과 여부와 점수를 바로 공개.</div>
              </div>
            </label>
          </div>

          <h2>3. 시작</h2>
          <div className="start-row">
            <label className="field inline">
              제한 시간
              <input
                type="number"
                min={1}
                max={600}
                placeholder={String(sel?.timeLimitMin ?? 90)}
                value={minutes}
                onChange={(e) => setMinutes(e.target.value === "" ? "" : Math.max(1, Number(e.target.value)))}
              />
              분
            </label>
            <span className="muted small">컴파일 옵션: {settings.flags} (설정에서 변경)</span>
            <span className="grow" />
            <button className="btn primary big" disabled={!sel || starting} onClick={start}>
              {starting ? "시작하는 중…" : "시작"}
            </button>
          </div>
        </section>
      )}

      <section className="card">
        <h2>지난 시험 기록</h2>
        {history.length === 0 ? (
          <p className="muted">아직 기록이 없습니다.</p>
        ) : (
          <table className="history">
            <thead>
              <tr>
                <th>일시</th>
                <th>세트</th>
                <th>모드</th>
                <th>점수</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.id}>
                  <td>{fmtDateTime(h.startedAt)}</td>
                  <td>{h.setName}</td>
                  <td>{h.mode === "real" ? "실전" : "연습"}</td>
                  <td>
                    {fmtScore(h.score ?? 0)} / {fmtScore(h.maxScore)}
                  </td>
                  <td className="actions">
                    <button className="link" onClick={() => onReport(h.id)}>
                      리포트 보기
                    </button>
                    <button
                      className="link danger"
                      onClick={async () => {
                        if (confirm("이 기록을 삭제할까요?")) {
                          await api.remove(h.id);
                          refresh();
                        }
                      }}
                    >
                      삭제
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
      {showSettings && <SettingsDialog onClose={() => setShowSettings(false)} />}
    </div>
  );
}
