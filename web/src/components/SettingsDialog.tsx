import { useState } from "react";
import { DEFAULT_FLAGS, setSettings, useSettings } from "../settings";

export function SettingsDialog({ onClose, examFlags }: { onClose: () => void; examFlags?: string }) {
  const s = useSettings();
  const [flags, setFlags] = useState(s.flags);
  return (
    <div className="modal-back" onMouseDown={onClose}>
      <div className="modal" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h2>설정</h2>
          <button className="icon" onClick={onClose} aria-label="닫기">
            ✕
          </button>
        </div>
        <label className="field check">
          <input type="checkbox" checked={s.autocomplete} onChange={(e) => setSettings({ autocomplete: e.target.checked })} />
          에디터 자동완성·제안 켜기 <span className="muted">(기본: 꺼짐 — 실제 시험처럼)</span>
        </label>
        <label className="field">
          글자 크기
          <input
            type="number"
            min={10}
            max={28}
            value={s.fontSize}
            onChange={(e) => setSettings({ fontSize: Math.min(28, Math.max(10, Number(e.target.value) || 14)) })}
          />
        </label>
        <label className="field">
          컴파일 옵션 <span className="muted">(다음에 시작하는 시험부터 적용)</span>
          <input className="mono" value={flags} onChange={(e) => setFlags(e.target.value)} spellCheck={false} />
        </label>
        <p className="muted small">
          허용: -std=c++11~23, -O0~3, -W경고옵션, -D매크로, -g. 경고(-Wall)는 항상 수집되어 리포트에 표시됩니다.
          {examFlags && (
            <>
              <br />
              현재 시험의 컴파일 옵션: <code>{examFlags}</code>
            </>
          )}
        </p>
        <div className="modal-foot">
          <button className="btn" onClick={() => setFlags(DEFAULT_FLAGS)}>
            기본값
          </button>
          <span className="grow" />
          <button
            className="btn primary"
            onClick={() => {
              setSettings({ flags: flags.trim() || DEFAULT_FLAGS });
              onClose();
            }}
          >
            저장
          </button>
        </div>
      </div>
    </div>
  );
}
