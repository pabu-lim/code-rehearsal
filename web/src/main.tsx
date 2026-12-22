import { StrictMode, useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { ExamPage } from "./pages/ExamPage";
import { HomePage } from "./pages/HomePage";
import { ReportPage } from "./pages/ReportPage";
import "./styles.css";

// 주소: #/  #/exam  #/report/<id>
function useHash() {
  const [hash, setHash] = useState(location.hash);
  useEffect(() => {
    const f = () => setHash(location.hash);
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  return hash;
}

function App() {
  const hash = useHash();
  const go = useCallback((h: string) => {
    location.hash = h;
  }, []);
  const home = useCallback(() => go("#/"), [go]);
  const report = useCallback((id: string) => go(`#/report/${id}`), [go]);

  if (hash.startsWith("#/exam")) return <ExamPage onFinished={report} onHome={home} />;
  // 다시 풀기: #/retry/<세션 id>/<문제 id>
  const rt = /^#\/retry\/([\w-]+)(?:\/([\w-]+))?/.exec(hash);
  if (rt) return <ExamPage key={rt[1]} retryId={rt[1]} initialPid={rt[2]} onFinished={report} onHome={home} />;
  const m = /^#\/report\/([\w-]+)/.exec(hash);
  if (m) return <ReportPage key={m[1]} id={m[1]} onHome={home} />;
  return <HomePage onExam={() => go("#/exam")} onReport={report} />;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
