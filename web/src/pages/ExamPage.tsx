import Editor, { type OnMount } from "@monaco-editor/react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, ApiError } from "../api";
import { CaseDialog } from "../components/CaseDialog";
import { Markdown } from "../components/Markdown";
import { ProgressCount, ResultPanel, type Output } from "../components/ResultPanel";
import { SettingsDialog } from "../components/SettingsDialog";
import { Split } from "../components/Split";
import { fmtClock } from "../format";
import { monaco } from "../monaco";
import { copyText } from "../accountReport";
import { clearLocal, loadCases, localCode, storeCases, storeLocalCode, useSettings } from "../settings";
import type { CustomCase, Exam, ProblemSet } from "../types";

export function ExamPage({
  onFinished,
  onHome,
  retryId,
  initialPid,
}: {
  onFinished: (id: string) => void;
  onHome: () => void;
  retryId?: string; // '다시 풀기' 세션 (시간 제한 없음)
  initialPid?: string;
}) {
  const settings = useSettings();
  const [exam, setExam] = useState<Exam | null>(null);
  const [set, setSet] = useState<ProblemSet | null>(null);
  const [loadError, setLoadError] = useState("");
  const [idx, setIdx] = useState(() => Number(sessionStorage.getItem("cr.tab") ?? 0) || 0);
  const [codes, setCodes] = useState<Record<string, string>>({});
  const [outputs, setOutputs] = useState<Record<string, Output>>({});
  const [cases, setCases] = useState<Record<string, CustomCase[]>>({});
  const [dialog, setDialog] = useState<"" | "cases" | "settings" | "finish" | "reset">("");
  const [busy, setBusy] = useState(false);
  const [finishing, setFinishing] = useState<"" | "manual" | "timeout">("");
  const [now, setNow] = useState(Date.now());
  const skew = useRef(0);
  const saveTimers = useRef<Record<string, number>>({});
  const editorRef = useRef<Parameters<OnMount>[0] | null>(null);
  const codesRef = useRef(codes);
  codesRef.current = codes;
  const [taken, setTaken] = useState(false); // 다른 기기가 이어받음 → 이 화면은 잠금
  const [unsaved, setUnsaved] = useState(false); // 클라우드 저장이 밀려 있음
  /** 채점기가 423으로 답하면 다른 기기가 이어받은 것 */
  const noteTaken = useCallback((err: unknown) => {
    const t = err instanceof ApiError && err.status === 423;
    if (t) setTaken(true);
    return t;
  }, []);

  // ---- 불러오기 (새로고침 복구) ----
  useEffect(() => {
    (async () => {
      try {
        const e = retryId ? await api.exam(retryId) : await api.active();
        if (!e) return onHome();
        if (retryId) setIdx(Math.max(0, e.problems.findIndex((p) => p.id === initialPid)));
        skew.current = e.serverNow - Date.now();
        const s = await api.set(e.setId);
        const c: Record<string, string> = {};
        const cs: Record<string, CustomCase[]> = {};
        // 예전에 이 화면에서 열었던 에디터 내용이 남아 있으면 그것이 보이므로 비운다
        for (const m of monaco.editor.getModels()) m.dispose();
        if (e.elsewhere) setTaken(true);
        for (const p of e.problems) {
          const local = e.elsewhere ? null : localCode(e.id, p.id);
          if (local && local.at > p.codeSavedAt && local.code !== p.code) {
            // 브라우저 백업이 더 최신: 채점기에도 바로 반영
            c[p.id] = local.code;
            void api.saveCode(e.id, p.id, local.code, local.at).catch(() => undefined);
          } else {
            c[p.id] = p.code;
          }
          cs[p.id] = p.custom ?? loadCases(e.id, p.id);
          if (!p.custom && cs[p.id].length && !e.elsewhere) void api.saveCases(e.id, p.id, cs[p.id]).catch(() => undefined);
        }
        setCodes(c);
        setCases(cs);
        setSet(s);
        setExam(e);
      } catch (err) {
        setLoadError((err as Error).message);
      }
    })();
  }, [onHome, retryId, initialPid]);

  const problems = exam?.problems ?? [];
  const cur = problems[Math.min(idx, Math.max(0, problems.length - 1))];
  const curId = cur?.id;
  const curSet = useMemo(() => set?.problems.find((p) => p.id === cur?.id), [set, cur]);

  // 문제를 처음 연 시각 기록
  useEffect(() => {
    if (exam && cur && !exam.elsewhere) void api.open(exam.id, cur.id).catch(noteTaken);
    if (exam && !exam.retryOf) sessionStorage.setItem("cr.tab", String(idx));
  }, [exam, cur, idx, noteTaken]);

  // ---- 코드 저장 (브라우저 즉시 + 채점기 0.8초 뒤) ----
  const flushSave = useCallback(
    (pid: string) => {
      if (!exam) return;
      window.clearTimeout(saveTimers.current[pid]);
      delete saveTimers.current[pid];
      const code = codesRef.current[pid];
      if (code !== undefined) void api.saveCode(exam.id, pid, code, Date.now()).catch(noteTaken);
    },
    [exam, noteTaken],
  );
  // 페이지를 떠나거나 숨겨질 때 저장 대기 중인 코드를 즉시 전송
  useEffect(() => {
    if (!exam) return;
    const flushAll = () => {
      if (taken) return;
      // 저장 대기 중인 문제 + 지금 문제(채점기에는 저장됐어도 클라우드 저장을 앞당기도록)
      for (const pid of new Set([...Object.keys(saveTimers.current), ...(curId ? [curId] : [])])) {
        window.clearTimeout(saveTimers.current[pid]);
        delete saveTimers.current[pid];
        const code = codesRef.current[pid];
        if (code !== undefined) api.saveCodeKeepalive(exam.id, pid, code, Date.now());
      }
    };
    const onHide = () => document.visibilityState === "hidden" && flushAll();
    window.addEventListener("pagehide", flushAll);
    document.addEventListener("visibilitychange", onHide);
    return () => {
      window.removeEventListener("pagehide", flushAll);
      document.removeEventListener("visibilitychange", onHide);
    };
  }, [exam, curId, taken]);

  const onCode = (pid: string, code: string) => {
    setCodes((c) => ({ ...c, [pid]: code }));
    if (!exam) return;
    storeLocalCode(exam.id, pid, code, Date.now());
    window.clearTimeout(saveTimers.current[pid]);
    saveTimers.current[pid] = window.setTimeout(() => flushSave(pid), 800);
  };

  // ---- 시험 종료 ----
  const [pausing, setPausing] = useState(false);
  const togglePause = async (pause: boolean) => {
    if (!exam) return;
    setPausing(true);
    try {
      if (pause) {
        for (const pid of Object.keys(saveTimers.current)) flushSave(pid);
        (document.activeElement as HTMLElement | null)?.blur();
      }
      const e = pause ? await api.pause(exam.id) : await api.resume(exam.id);
      skew.current = e.serverNow - Date.now();
      setExam(e);
    } catch (err) {
      if (!noteTaken(err)) alert((err as Error).message);
    } finally {
      setPausing(false);
    }
  };

  const finish = useCallback(
    async (reason: "manual" | "timeout") => {
      if (!exam || finishing) return;
      setFinishing(reason);
      setDialog("");
      try {
        await api.finish(exam.id, codesRef.current, reason);
        onFinished(exam.id);
      } catch (err) {
        if (err instanceof ApiError && err.status === 409) return onFinished(exam.id);
        setFinishing("");
        if (!noteTaken(err)) alert(`시험 종료 중 오류: ${(err as Error).message}`);
      }
    },
    [exam, finishing, onFinished, noteTaken],
  );

  // ---- 다른 기기가 이어받았는지, 클라우드 저장이 밀렸는지 확인 ----
  const examId = exam && !exam.retryOf ? exam.id : "";
  useEffect(() => {
    if (!examId || finishing) return;
    let stop = false;
    const ask = async () => {
      try {
        const s = await api.live(examId);
        if (stop) return;
        if (s.state === "ended") onFinished(examId);
        else setTaken(s.state === "taken");
        setUnsaved(s.unsavedMs > 30_000);
      } catch {
        // 채점기가 잠깐 꺼져 있음: 다음에 다시
      }
    };
    void ask();
    const t = window.setInterval(() => void ask(), 10_000);
    return () => {
      stop = true;
      window.clearInterval(t);
    };
  }, [examId, finishing, onFinished]);

  const [taking, setTaking] = useState("");
  const takeBack = async () => {
    if (!exam) return;
    setTaking("이어받는 중…");
    try {
      const e = await api.takeover(exam.id);
      clearLocal(exam.id);
      if (e.endedAt !== null) onFinished(exam.id);
      else location.reload(); // 에디터까지 새 내용으로
    } catch (err) {
      setTaking((err as Error).message);
    }
  };

  // ---- 타이머 ----
  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 250);
    return () => window.clearInterval(t);
  }, []);
  // 일시정지 중에는 남은 시간이 멈춰 있다
  const remaining = !exam ? 0 : exam.paused ? exam.deadline - exam.serverNow : exam.deadline - (now + skew.current);
  useEffect(() => {
    if (exam && !exam.retryOf && remaining <= 0 && !finishing && !taken) void finish("timeout");
  }, [exam, remaining, finishing, finish, taken]);

  if (loadError)
    return (
      <div className="center-msg">
        <p className="error-text">{loadError}</p>
        <button className="btn" onClick={() => location.reload()}>
          다시 시도
        </button>
      </div>
    );
  if (!exam || !cur || !curSet) return <div className="center-msg">시험을 불러오는 중…</div>;

  const pid = cur.id;
  const out = outputs[pid] ?? { kind: "idle" };
  const setOut = (o: Output) => setOutputs((m) => ({ ...m, [pid]: o }));

  const run = async () => {
    setBusy(true);
    setOut({ kind: "running", what: "run" });
    flushSave(pid);
    try {
      setOut({ kind: "run", data: await api.run(exam.id, pid, codes[pid], cases[pid] ?? []) });
    } catch (err) {
      noteTaken(err);
      setOut({ kind: "error", message: (err as Error).message });
    } finally {
      setBusy(false);
    }
  };
  const submit = async () => {
    setBusy(true);
    setOut({ kind: "running", what: "submit" });
    flushSave(pid);
    try {
      const r = await api.submit(exam.id, pid, codes[pid]);
      setOut({ kind: "submit", data: r });
      setExam((e) =>
        e && { ...e, problems: e.problems.map((p) => (p.id === pid ? { ...p, submissions: [...p.submissions, { at: r.at, auto: false }] } : p)) },
      );
    } catch (err) {
      noteTaken(err);
      setOut({ kind: "error", message: (err as Error).message });
    } finally {
      setBusy(false);
    }
  };

  const low = remaining < 10 * 60_000;

  return (
    <div className="exam">
      <header className="topbar">
        <div className="exam-name">
          {exam.retryOf ? (
            <span className="badge retry">다시 풀기 · 시간 제한 없음</span>
          ) : (
            <span className={`badge ${exam.mode}`}>{exam.mode === "real" ? "실전 모드" : "연습 모드"}</span>
          )}
        </div>
        <nav className="tabs">
          {problems.map((p, i) => (
            <button key={p.id} className={`tab ${i === idx ? "active" : ""}`} onClick={() => setIdx(i)} title={p.title}>
              문제 {i + 1}
              {p.submissions.length > 0 && <span className="dot" title="제출함" />}
            </button>
          ))}
        </nav>
        <span className="grow" />
        {unsaved && !taken && (
          <span className="unsaved" title="인터넷이 다시 연결되면 자동으로 저장됩니다. 코드는 이 PC에 저장되어 있습니다.">
            클라우드 저장 안 됨 (이 PC에는 저장됨)
          </span>
        )}
        {!exam.retryOf && !taken && (
          <>
            <div className={`timer ${low ? "low" : ""}`}>
              남은 시간 <b>{fmtClock(remaining)}</b>
            </div>
            <button className="btn ghost" onClick={() => void togglePause(true)} disabled={!!finishing || pausing || exam.paused}>
              {exam.paused ? "일시정지 중" : "일시정지"}
            </button>
          </>
        )}
        <button className="btn ghost" onClick={() => setDialog("settings")}>
          설정
        </button>
        {exam.retryOf ? (
          <button
            className="btn end"
            onClick={() => {
              for (const p of Object.keys(saveTimers.current)) flushSave(p);
              onFinished(exam.retryOf!);
            }}
          >
            리포트로 돌아가기
          </button>
        ) : (
          !taken && (
            <button className="btn end" onClick={() => setDialog("finish")}>
              시험 종료
            </button>
          )
        )}
      </header>

      <div className="exam-body">
        <Split
          id="main"
          direction="row"
          initial={0.42}
          first={
            <section className="statement">
              <h1>
                {curSet.title} <span className="muted small">({curSet.score}점)</span>
              </h1>
              <Markdown text={curSet.statement} />
            </section>
          }
          second={
            <Split
              id="right"
              direction="column"
              initial={0.62}
              first={
                <div className="editor-wrap">
                  <div className="pane-head">
                    <span>solution.cpp</span>
                    <span className="muted small">C++ · {exam.flags}</span>
                  </div>
                  <div className="editor">
                    <Editor
                      path={`${exam.id}/${pid}.cpp`}
                      language="cpp"
                      theme="rehearsal"
                      // value로 매번 덮어쓰면 빠르게 타이핑할 때 커서가 문서 끝으로 튄다.
                      // 처음 열 때만 defaultValue로 넣고, 이후 내용은 에디터가 관리한다(문제별 모델 유지).
                      defaultValue={codes[pid]}
                      onMount={(ed) => (editorRef.current = ed)}
                      onChange={(v) => onCode(pid, v ?? "")}
                      options={{
                        fontSize: settings.fontSize,
                        minimap: { enabled: false },
                        automaticLayout: true,
                        scrollBeyondLastLine: false,
                        tabSize: 4,
                        fontFamily: "'JetBrains Mono', Consolas, 'D2Coding', monospace",
                        quickSuggestions: settings.autocomplete,
                        suggestOnTriggerCharacters: settings.autocomplete,
                        wordBasedSuggestions: settings.autocomplete ? "currentDocument" : "off",
                        parameterHints: { enabled: settings.autocomplete },
                        acceptSuggestionOnEnter: settings.autocomplete ? "on" : "off",
                        snippetSuggestions: settings.autocomplete ? "inline" : "none",
                        inlineSuggest: { enabled: false },
                        tabCompletion: "off",
                        hover: { enabled: settings.autocomplete ? "on" : "off" },
                        readOnly: exam.paused || taken,
                      }}
                    />
                  </div>
                </div>
              }
              second={
                <div className="result-wrap">
                  <div className="pane-head">
                    <span>실행 결과</span>
                  </div>
                  <div className="result-scroll">
                    <ResultPanel out={out} />
                  </div>
                </div>
              }
            />
          }
        />
      </div>

      <footer className="bottombar">
        <button className="btn" onClick={() => setDialog("cases")}>
          테스트 케이스 추가하기
          {(cases[pid]?.length ?? 0) > 0 && <span className="count">{cases[pid].length}</span>}
        </button>
        <span className="grow" />
        <button className="btn" disabled={busy} onClick={() => setDialog("reset")}>
          초기화
        </button>
        <button className="btn dark" disabled={busy} onClick={run}>
          코드 실행
        </button>
        <button className="btn primary" disabled={busy} onClick={submit}>
          제출 후 채점하기
        </button>
      </footer>

      {dialog === "cases" && (
        <CaseDialog
          problem={curSet}
          cases={cases[pid] ?? []}
          onClose={() => setDialog("")}
          onSave={(c) => {
            setCases((m) => ({ ...m, [pid]: c }));
            storeCases(exam.id, pid, c);
            void api.saveCases(exam.id, pid, c).catch(noteTaken);
          }}
        />
      )}
      {dialog === "settings" && <SettingsDialog examFlags={exam.flags} onClose={() => setDialog("")} />}
      {dialog === "reset" && (
        <Confirm
          title="코드 초기화"
          message={exam.retryOf ? "고친 코드를 지우고 시험 때 최종 코드로 되돌릴까요?" : "작성한 코드를 지우고 초기 코드로 되돌릴까요?"}
          ok="초기화"
          onOk={() => {
            // 에디터에 직접 반영 (Ctrl+Z로 되돌릴 수 있음). onChange가 저장까지 처리한다.
            const ed = editorRef.current;
            const model = ed?.getModel();
            if (ed && model) {
              ed.pushUndoStop();
              ed.executeEdits("reset", [{ range: model.getFullModelRange(), text: cur.starter }]);
              ed.pushUndoStop();
              ed.setPosition({ lineNumber: 1, column: 1 });
              ed.focus();
            } else {
              onCode(pid, cur.starter);
            }
            setDialog("");
          }}
          onCancel={() => setDialog("")}
        />
      )}
      {dialog === "finish" && (
        <Confirm
          title="시험 종료"
          message="시험을 종료할까요? 마지막 제출 이후 바뀐 코드는 자동으로 제출되어 채점됩니다. 종료 후에는 되돌릴 수 없습니다."
          ok="시험 종료"
          onOk={() => void finish("manual")}
          onCancel={() => setDialog("")}
        />
      )}
      {taken && !finishing && (
        <div className="pause-screen">
          <div className="pause-box">
            <div className="pause-title">다른 기기에서 이어서 푸는 중</div>
            <p className="muted">
              이 시험은 다른 기기에서 이어받아 풀고 있어 이 화면은 잠겼습니다.
              <br />
              이 기기에서 이어받으면 저쪽에서 마지막으로 저장된 코드부터 시작하고, 저쪽 화면이 잠깁니다.
            </p>
            {taking && <p className="muted">{taking}</p>}
            <div className="taken-actions">
              <button className="btn primary big" onClick={() => void takeBack()} disabled={taking === "이어받는 중…"}>
                이 기기에서 이어서 풀기
              </button>
              <button className="btn big" onClick={onHome}>
                첫 화면으로
              </button>
            </div>
            {!exam.elsewhere && (
              <button
                className="link small"
                onClick={() => {
                  const text = problems.map((p, i) => `// ===== 문제 ${i + 1}. ${p.title} =====\n${codesRef.current[p.id] ?? ""}`).join("\n\n");
                  void copyText(text).then(() => setTaking("이 화면에 있던 코드를 복사했습니다."));
                }}
              >
                잠기기 전 이 화면에 있던 코드 복사
              </button>
            )}
          </div>
        </div>
      )}
      {exam.paused && !finishing && !taken && (
        <div className="pause-screen">
          <div className="pause-box">
            <div className="pause-title">일시정지</div>
            <div className="pause-time">
              남은 시간 <b>{fmtClock(remaining)}</b>
            </div>
            <p className="muted">
              일시정지 중에는 문제와 코드가 가려지고, 코드 실행과 제출을 할 수 없습니다.
              <br />
              일시정지한 시간은 리포트에 기록되며, 사용 시간에서는 빠집니다.
            </p>
            <button className="btn primary big" onClick={() => void togglePause(false)} disabled={pausing}>
              계속하기
            </button>
          </div>
        </div>
      )}
      {finishing && (
        <div className="modal-back">
          <div className="modal center">
            <span className="spinner" />
            <p>{finishing === "timeout" ? "시험 시간이 끝났습니다. 마지막 코드를 자동 제출하고 채점하는 중…" : "마지막 코드를 제출하고 채점하는 중…"}</p>
            <ProgressCount label />
          </div>
        </div>
      )}
    </div>
  );
}

function Confirm(props: { title: string; message: string; ok: string; onOk: () => void; onCancel: () => void }) {
  return (
    <div className="modal-back" onMouseDown={props.onCancel}>
      <div className="modal" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h2>{props.title}</h2>
        </div>
        <p>{props.message}</p>
        <div className="modal-foot">
          <span className="grow" />
          <button className="btn" onClick={props.onCancel}>
            취소
          </button>
          <button className="btn primary" onClick={props.onOk}>
            {props.ok}
          </button>
        </div>
      </div>
    </div>
  );
}
