import { useEffect, useState } from "react";
import { api, type Health } from "../api";

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** 첫 화면 아래: 채점기 버전, [업데이트 후 다시 시작], [채점기 종료] */
export function JudgeFooter() {
  const [info, setInfo] = useState<Health | null>(null);
  const [state, setState] = useState<"" | "restarting" | "stopped" | "failed">("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    api.health().then(setInfo, () => undefined);
    // 방금 업데이트로 다시 켜진 경우 결과 안내
    const raw = sessionStorage.getItem("cr.updated");
    if (raw) {
      sessionStorage.removeItem("cr.updated");
      const { from, to } = JSON.parse(raw) as { from: string; to: string };
      setNotice(from && from === to ? `이미 최신 버전입니다 (${to}).` : `업데이트했습니다: ${from || "?"} → ${to}`);
    }
  }, []);

  const restart = async () => {
    if (!confirm("최신 버전을 받아 채점기를 다시 켤까요? (진행 중인 시험의 코드와 시간은 그대로 유지됩니다)")) return;
    const before = info?.version.hash ?? "";
    setState("restarting");
    try {
      await api.restart();
    } catch {
      // 이미 꺼지는 중일 수 있음
    }
    await wait(1500);
    for (let i = 0; i < 60; i++) {
      try {
        const h = await api.health();
        sessionStorage.setItem("cr.updated", JSON.stringify({ from: before, to: h.version.hash }));
        location.reload();
        return;
      } catch {
        await wait(1000);
      }
    }
    setState("failed");
  };

  const shutdown = async () => {
    if (!confirm("채점기를 끌까요? 다시 쓰려면 바탕화면의 '코드 리허설'을 누르면 됩니다.")) return;
    try {
      await api.shutdown();
    } catch {
      // 무시
    }
    setState("stopped");
  };

  return (
    <>
      {info?.runbox === "outdated" && (
        <div className="card warn-card">
          <b>격리 실행기를 다시 설치해야 합니다.</b> PowerShell에서 아래 명령을 한 번 실행한 뒤 채점기를 다시 켜 주세요.
          <pre className="mono box">wsl -d Ubuntu -- bash -lc "~/code-rehearsal/scripts/install.sh"</pre>
        </div>
      )}
      <footer className="judge-footer">
        <span className="muted small">
          채점기 버전 {info?.version.hash || "?"}
          {info?.version.date && ` (${info.version.date})`}
          {notice && <span className="notice"> · {notice}</span>}
        </span>
        <span className="grow" />
        <button className="btn ghost small-btn" onClick={restart} disabled={!!state}>
          업데이트 후 다시 시작
        </button>
        <button className="btn ghost small-btn" onClick={shutdown} disabled={!!state}>
          채점기 종료
        </button>
      </footer>
      {state && (
        <div className="modal-back">
          <div className="modal center">
            {state === "restarting" && (
              <>
                <span className="spinner" />
                <p>최신 버전을 받아 채점기를 다시 켜는 중입니다… (보통 10초 안팎)</p>
              </>
            )}
            {state === "stopped" && (
              <>
                <p>
                  <b>채점기를 종료했습니다.</b>
                </p>
                <p className="muted">이 탭은 닫아도 됩니다. 다시 쓰려면 바탕화면의 '코드 리허설'을 누르세요.</p>
              </>
            )}
            {state === "failed" && (
              <>
                <p>
                  <b>채점기가 다시 켜지지 않았습니다.</b>
                </p>
                <p className="muted">
                  바탕화면의 '코드 리허설'을 눌러 직접 켜 주세요. (이 버튼이 생기기 전에 켠 채점기는 한 번은 직접 켜야
                  합니다)
                </p>
                <button className="btn" onClick={() => location.reload()}>
                  새로고침
                </button>
              </>
            )}
          </div>
        </div>
      )}
    </>
  );
}
