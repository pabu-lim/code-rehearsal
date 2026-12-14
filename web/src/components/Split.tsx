import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";

/** 드래그로 크기를 조절하는 2분할 레이아웃. 비율은 브라우저에 저장된다. */
export function Split(props: {
  id: string;
  direction: "row" | "column";
  initial: number; // 첫 번째 칸 비율 (0~1)
  min?: number;
  first: ReactNode;
  second: ReactNode;
}) {
  const key = `cr.split.${props.id}`;
  const [ratio, setRatio] = useState(() => {
    const v = Number(localStorage.getItem(key));
    return v > 0 && v < 1 ? v : props.initial;
  });
  const box = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);
  const min = props.min ?? 0.15;
  const row = props.direction === "row";

  const onMove = useCallback(
    (e: PointerEvent) => {
      if (!dragging.current || !box.current) return;
      const r = box.current.getBoundingClientRect();
      const v = row ? (e.clientX - r.left) / r.width : (e.clientY - r.top) / r.height;
      setRatio(Math.min(1 - min, Math.max(min, v)));
    },
    [row, min],
  );
  const onUp = useCallback(() => {
    if (!dragging.current) return;
    dragging.current = false;
    document.body.classList.remove("dragging", "dragging-row", "dragging-col");
  }, []);

  useEffect(() => {
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    return () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
  }, [onMove, onUp]);

  useEffect(() => {
    localStorage.setItem(key, String(ratio));
  }, [key, ratio]);

  return (
    <div ref={box} className={`split split-${props.direction}`}>
      <div className="split-pane" style={{ flexBasis: `${ratio * 100}%` }}>
        {props.first}
      </div>
      <div
        className="split-handle"
        role="separator"
        aria-orientation={row ? "vertical" : "horizontal"}
        onPointerDown={(e) => {
          e.preventDefault();
          dragging.current = true;
          document.body.classList.add("dragging", row ? "dragging-row" : "dragging-col");
        }}
      />
      <div className="split-pane" style={{ flexBasis: `${(1 - ratio) * 100}%` }}>
        {props.second}
      </div>
    </div>
  );
}
