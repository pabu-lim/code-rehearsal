import { useState } from "react";
import { checkValue } from "../format";
import type { CustomCase, SetProblem } from "../types";

/** [테스트 케이스 추가하기] 창 */
export function CaseDialog(props: {
  problem: SetProblem;
  cases: CustomCase[];
  onSave: (c: CustomCase[]) => void;
  onClose: () => void;
}) {
  const { signature, examples } = props.problem;
  const n = signature.params.length;
  const [rows, setRows] = useState<CustomCase[]>(() => props.cases.map((c) => ({ input: [...c.input], output: c.output })));
  const [touched, setTouched] = useState(false);

  const errorOf = (r: CustomCase): string | null => {
    for (let i = 0; i < n; i++) {
      const e = checkValue(r.input[i] ?? "", signature.params[i].type);
      if (e) return `${signature.params[i].name}: ${e}`;
    }
    const e = checkValue(r.output, signature.returnType);
    return e ? `return: ${e}` : null;
  };
  const errors = rows.map(errorOf);
  const valid = errors.every((e) => e === null);

  const update = (ri: number, ci: number, v: string) => {
    setRows((rs) =>
      rs.map((r, i) => {
        if (i !== ri) return r;
        if (ci < n) {
          const input = [...r.input];
          input[ci] = v;
          return { ...r, input };
        }
        return { ...r, output: v };
      }),
    );
  };

  return (
    <div className="modal-back" onMouseDown={props.onClose}>
      <div className="modal wide" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h2>테스트 케이스 추가하기</h2>
          <button className="icon" onClick={props.onClose} aria-label="닫기">
            ✕
          </button>
        </div>
        <p className="muted">
          값은 JSON 형식으로 입력합니다. 예: 정수 <code>5</code>, 문자열 <code>"abc"</code>, 배열{" "}
          <code>[1, 2, 3]</code>, 문자열 배열 <code>["S.#", "..E"]</code>
        </p>
        <div className="case-table-wrap">
          <table className="case-table">
            <thead>
              <tr>
                <th>#</th>
                {signature.params.map((p) => (
                  <th key={p.name}>
                    {p.name} <span className="type">({p.type})</span>
                  </th>
                ))}
                <th>
                  return <span className="type">({signature.returnType})</span>
                </th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {examples.map((ex, i) => (
                <tr key={`ex${i}`} className="readonly">
                  <td>{i + 1}</td>
                  {ex.inputDisplay.map((v, j) => (
                    <td key={j}>
                      <code>{v}</code>
                    </td>
                  ))}
                  <td>
                    <code>{ex.outputDisplay}</code>
                  </td>
                  <td className="muted small">입출력 예</td>
                </tr>
              ))}
              {rows.map((r, i) => (
                <tr key={i} className={touched && errors[i] ? "invalid" : ""}>
                  <td>{examples.length + i + 1}</td>
                  {[...Array(n + 1)].map((_, j) => (
                    <td key={j}>
                      <input
                        className="mono"
                        value={j < n ? (r.input[j] ?? "") : r.output}
                        placeholder={j < n ? signature.params[j].type : signature.returnType}
                        onChange={(e) => update(i, j, e.target.value)}
                        spellCheck={false}
                      />
                    </td>
                  ))}
                  <td>
                    <button className="link danger" onClick={() => setRows((rs) => rs.filter((_, k) => k !== i))}>
                      삭제
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {touched && !valid && <p className="error-text">{errors.find((e) => e)}</p>}
        <div className="modal-foot">
          <button
            className="btn"
            onClick={() => setRows((rs) => [...rs, { input: Array(n).fill(""), output: "" }])}
            disabled={rows.length >= 30}
          >
            + 추가하기
          </button>
          <span className="grow" />
          <button className="btn" onClick={props.onClose}>
            취소
          </button>
          <button
            className="btn primary"
            onClick={() => {
              setTouched(true);
              if (valid) {
                props.onSave(rows);
                props.onClose();
              }
            }}
          >
            확인
          </button>
        </div>
      </div>
    </div>
  );
}
