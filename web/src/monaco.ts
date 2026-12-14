// Monaco를 CDN 없이 번들에서 불러온다 (C++ 문법 강조만 포함)
import * as monaco from "monaco-editor/editor/editor.api";
import "monaco-editor/languages/definitions/cpp/register";
import EditorWorker from "monaco-editor/editor/editor.worker?worker";
import { loader } from "@monaco-editor/react";

(self as unknown as { MonacoEnvironment: unknown }).MonacoEnvironment = {
  getWorker: () => new EditorWorker(),
};

monaco.editor.defineTheme("rehearsal", {
  base: "vs-dark",
  inherit: true,
  rules: [],
  colors: {
    "editor.background": "#1e2a36",
    "editorLineNumber.foreground": "#5f7387",
    "editor.lineHighlightBackground": "#24344399",
  },
});

loader.config({ monaco });

export { monaco };
