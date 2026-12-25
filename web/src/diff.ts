// 두 코드의 줄 단위 차이 (코치용 '풀이 과정'에서 무엇을 고쳤는지 보여 준다)
type Op = { t: " " | "-" | "+"; line: string; a: number; b: number }; // a, b: 이 줄 앞까지의 이전/새 줄 수

/** 너무 크면(약 2천 줄 × 2천 줄 이상) null */
function lineOps(oldText: string, newText: string): Op[] | null {
  const A = oldText.trimEnd().split("\n").map((l) => l.trimEnd());
  const B = newText.trimEnd().split("\n").map((l) => l.trimEnd());
  // 앞뒤로 같은 줄은 먼저 떼어 표를 줄인다
  let pre = 0;
  while (pre < A.length && pre < B.length && A[pre] === B[pre]) pre++;
  let suf = 0;
  while (suf < A.length - pre && suf < B.length - pre && A[A.length - 1 - suf] === B[B.length - 1 - suf]) suf++;
  const n = A.length - pre - suf;
  const m = B.length - pre - suf;
  if ((n + 1) * (m + 1) > 4_000_000) return null;
  // lcs[i][j]: A[pre+i..], B[pre+j..]의 최장 공통 부분 수열 길이
  const w = m + 1;
  const lcs = new Uint16Array((n + 1) * w);
  for (let i = n - 1; i >= 0; i--)
    for (let j = m - 1; j >= 0; j--)
      lcs[i * w + j] = A[pre + i] === B[pre + j] ? lcs[(i + 1) * w + j + 1] + 1 : Math.max(lcs[(i + 1) * w + j], lcs[i * w + j + 1]);
  const ops: Op[] = [];
  for (let i = 0; i < pre; i++) ops.push({ t: " ", line: A[i], a: i, b: i });
  let i = 0;
  let j = 0;
  while (i < n || j < m) {
    const a = pre + i;
    const b = pre + j;
    if (i < n && j < m && A[a] === B[b]) {
      ops.push({ t: " ", line: A[a], a, b });
      i++;
      j++;
    } else if (i < n && (j >= m || lcs[(i + 1) * w + j] >= lcs[i * w + j + 1])) {
      ops.push({ t: "-", line: A[a], a, b }); // 지운 줄을 추가한 줄보다 먼저
      i++;
    } else {
      ops.push({ t: "+", line: B[b], a, b });
      j++;
    }
  }
  for (let k = 0; k < suf; k++) ops.push({ t: " ", line: A[A.length - suf + k], a: A.length - suf + k, b: B.length - suf + k });
  return ops;
}

export interface Diff {
  same: boolean;
  added: number;
  removed: number;
  text: string; // @@ 줄 번호와 앞뒤 2줄이 들어간 통합 diff. 너무 크면 ""
}

export function diffCode(oldText: string, newText: string, ctx = 2): Diff {
  const ops = lineOps(oldText, newText);
  if (!ops) return { same: false, added: 0, removed: 0, text: "" };
  const added = ops.filter((o) => o.t === "+").length;
  const removed = ops.filter((o) => o.t === "-").length;
  if (!added && !removed) return { same: true, added: 0, removed: 0, text: "" };
  const keep = new Array<boolean>(ops.length).fill(false);
  ops.forEach((o, k) => {
    if (o.t !== " ") for (let x = Math.max(0, k - ctx); x <= Math.min(ops.length - 1, k + ctx); x++) keep[x] = true;
  });
  const out: string[] = [];
  let k = 0;
  while (k < ops.length) {
    if (!keep[k]) {
      k++;
      continue;
    }
    let end = k;
    while (end < ops.length && keep[end]) end++;
    const hunk = ops.slice(k, end);
    const na = hunk.filter((o) => o.t !== "+").length;
    const nb = hunk.filter((o) => o.t !== "-").length;
    out.push(`@@ -${hunk[0].a + (na ? 1 : 0)},${na} +${hunk[0].b + (nb ? 1 : 0)},${nb} @@`);
    for (const o of hunk) out.push(o.t + o.line);
    k = end;
  }
  return { same: false, added, removed, text: out.join("\n") };
}
