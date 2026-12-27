import { useEffect, useState } from "react";
import { accountMarkdown, copyText, downloadText } from "../accountReport";
import { api } from "../api";
import { JudgeFooter } from "../components/JudgeFooter";
import { SettingsDialog } from "../components/SettingsDialog";
import { fmtDateTime, fmtDuration, fmtScore } from "../format";
import { clearLocal, getSettings, useSettings } from "../settings";
import type { Exam, ExamSummary, Profile, SetSummary } from "../types";

export function HomePage({ onExam, onReport }: { onExam: () => void; onReport: (id: string) => void }) {
  const settings = useSettings();
  const [sets, setSets] = useState<SetSummary[] | null>(null);
  const [active, setActive] = useState<Exam | null>(null);
  const [history, setHistory] = useState<ExamSummary[]>([]);
  const [syncError, setSyncError] = useState("");
  const [profile, setProfile] = useState<Profile | null>(null);
  const [nickInput, setNickInput] = useState("");
  const [editingNick, setEditingNick] = useState(false);
  const [nickError, setNickError] = useState("");
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [setId, setSetId] = useState("");
  const [mode, setMode] = useState<"real" | "practice">("real");
  const [minutes, setMinutes] = useState<number | "">("");
  const [error, setError] = useState("");
  const [starting, setStarting] = useState(false);
  const [showSettings, setShowSettings] = useState(false);

  const refresh = () => {
    setError("");
    Promise.all([api.sets(), api.activeQuick(), api.profile()]).then(
      ([s, a, p]) => {
        setSets(s);
        setActive(a);
        setProfile(p);
        setNickInput(p.nickname);
        setSetId((cur) => cur || s.find((x) => !x.error)?.id || "");
      },
      (e) => setError((e as Error).message),
    );
    // 기록 목록은 클라우드 조회 때문에 느릴 수 있어 따로 불러온다
    setLoadingHistory(true);
    api.exams().then(
      (h) => {
        setHistory(h.items.filter((x) => x.endedAt !== null));
        setSyncError(h.syncError);
        setActive(h.active); // 다른 기기에서 진행 중인 시험까지 포함
        setLoadingHistory(false);
      },
      (e) => {
        setSyncError((e as Error).message);
        setLoadingHistory(false);
      },
    );
  };
  useEffect(refresh, []);

  const sel = sets?.find((s) => s.id === setId);

  // 계정(닉네임) 단위 코치용 종합 리포트
  const [coachBusy, setCoachBusy] = useState<"" | "copy" | "download">("");
  const [coachMsg, setCoachMsg] = useState("");
  const coachAll = async (how: "copy" | "download") => {
    setCoachBusy(how);
    setCoachMsg("");
    try {
      const d = await api.coach();
      const md = accountMarkdown(d);
      if (how === "copy") await copyText(md);
      else downloadText(`coach-${d.nickname || "all"}-${new Date().toISOString().slice(0, 10)}.md`, md);
      const warn = d.syncError ? " · 클라우드 연결 실패로 이 PC 기록만" : "";
      setCoachMsg(`${how === "copy" ? "복사했습니다" : "다운로드했습니다"} · 시험 ${d.exams.length}회, ${md.length.toLocaleString()}자${warn}`);
    } catch (e) {
      setCoachMsg(`실패: ${(e as Error).message}`);
    } finally {
      setCoachBusy("");
    }
  };
  const needNick = profile !== null && !profile.nickname;

  const saveNick = async () => {
    setNickError("");
    try {
      const p = await api.setNickname(nickInput.trim());
      setProfile(p);
      setEditingNick(false);
      refresh();
    } catch (e) {
      setNickError((e as Error).message);
    }
  };

  // 다른 기기에서 진행 중인 시험 이어받기
  const [taking, setTaking] = useState(false);
  const takeover = async (id: string) => {
    setTaking(true);
    setError("");
    try {
      const e = await api.takeover(id);
      clearLocal(id);
      if (e.endedAt !== null) return onReport(id); // 그사이 저쪽에서 끝남
      sessionStorage.setItem("cr.tab", "0");
      onExam();
    } catch (e) {
      setError((e as Error).message);
      setTaking(false);
    }
  };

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

      {profile && (
        <div className={`card nick-card ${needNick ? "attention" : ""}`}>
          {needNick || editingNick ? (
            <>
              <div>
                <b>닉네임</b>
                <div className="muted small">
                  시험 기록을 닉네임별로 저장합니다. 다른 PC에서도 같은 닉네임을 쓰면 같은 기록이 보입니다.
                </div>
              </div>
              <input
                value={nickInput}
                placeholder="예: pabu"
                maxLength={30}
                onChange={(e) => setNickInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && void saveNick()}
              />
              <button className="btn primary" onClick={saveNick} disabled={nickInput.trim().length < 2}>
                저장
              </button>
              {editingNick && (
                <button className="btn ghost" onClick={() => setEditingNick(false)}>
                  취소
                </button>
              )}
              {nickError && <div className="error-text small full">{nickError}</div>}
            </>
          ) : (
            <>
              <div>
                닉네임 <b>{profile.nickname}</b>
                <span className="muted small sync-state">
                  {!profile.sync.configured
                    ? " · 클라우드 저장 꺼짐 (이 PC에만 저장)"
                    : syncError
                      ? ""
                      : " · 클라우드 저장 켜짐"}
                </span>
              </div>
              <span className="grow" />
              {(!active || active.elsewhere) && (
                <button className="btn ghost" onClick={() => setEditingNick(true)}>
                  변경
                </button>
              )}
              {syncError && <div className="error-text small full">클라우드 동기화 실패: {syncError} — 이 PC의 기록만 표시합니다.</div>}
            </>
          )}
        </div>
      )}

      {active && (
        <div className="card active-card">
          <div>
            <b>진행 중인 시험</b>: {active.setName} ({active.mode === "real" ? "실전" : "연습"} 모드) · 남은 시간{" "}
            {fmtDuration(active.deadline - active.serverNow)}
            {active.paused && " (일시정지 중)"}
            {active.elsewhere && (
              <div className="muted small">
                다른 기기에서 진행 중입니다
                {active.savedAt && ` · 마지막 저장 ${fmtDateTime(active.savedAt)}`}. 이어받으면 코드·남은 시간·제출 기록이 그대로 옮겨 오고, 저쪽
                화면은 잠깁니다.
              </div>
            )}
          </div>
          {active.elsewhere ? (
            <button className="btn primary" onClick={() => void takeover(active.id)} disabled={taking}>
              {taking ? "이어받는 중…" : "이 기기에서 이어서 풀기"}
            </button>
          ) : (
            <button className="btn primary" onClick={onExam}>
              이어서 풀기
            </button>
          )}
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
            <button className="btn primary big" disabled={!sel || starting || needNick} onClick={start}>
              {starting ? "시작하는 중…" : "시작"}
            </button>
          </div>
        </section>
      )}

      <section className="card">
        <div className="history-head">
          <h2>지난 시험 기록</h2>
          <span className="grow" />
          {coachMsg && <span className="muted small">{coachMsg}</span>}
          <button className="btn small-btn" disabled={!history.length || !!coachBusy} onClick={() => void coachAll("download")}>
            전체 다운로드
          </button>
          <button className="btn primary small-btn" disabled={!history.length || !!coachBusy} onClick={() => void coachAll("copy")}>
            {coachBusy === "copy" ? "모으는 중…" : "코치용 전체 복사"}
          </button>
        </div>
        {loadingHistory && history.length === 0 ? (
          <p className="muted">
            <span className="spinner" /> 기록을 불러오는 중…
          </p>
        ) : history.length === 0 ? (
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
                  <td>
                    {h.setName}
                    {h.where === "local" && profile?.sync.configured && !syncError && <span className="tag">업로드 대기</span>}
                    {h.where === "cloud" && <span className="tag">다른 PC</span>}
                  </td>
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
      <JudgeFooter />
      {showSettings && <SettingsDialog onClose={() => setShowSettings(false)} />}
    </div>
  );
}
