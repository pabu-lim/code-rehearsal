// 시험 시간을 재는 시계.
//
// WSL의 시계는 노트북이 절전에서 깨어나면 한동안 뒤처졌다가 나중에 한꺼번에 맞춰질 수 있다.
// 일시정지해 두고 절전했다가 돌아오면, 뒤처진 시간이 [계속하기] 뒤에 한꺼번에 흘러
// 일시정지한 시간이 푼 시간에 합쳐지고 남은 시간도 깎인다.
// 그래서 요청마다 함께 오는 브라우저(윈도우)의 시각에 맞추고, 요청 사이에는 끊기지 않고 흐르는 시계로 잰다.
let base: { at: number; mono: number } | null = null;

const TOLERANCE_MS = 250; // 이보다 작은 차이는 요청이 오는 데 걸린 시간일 수 있으므로 그대로 둔다

export function clockNow(): number {
  return base ? Math.round(base.at + (performance.now() - base.mono)) : Date.now();
}

/** 브라우저가 보낸 현재 시각(ms)에 맞춘다 */
export function syncClock(browserNow: unknown) {
  const at = Number(browserNow);
  if (!Number.isFinite(at) || at < 1.6e12) return; // 값이 없거나 시각이 아님
  if (Math.abs(at - clockNow()) > TOLERANCE_MS || !base) base = { at, mono: performance.now() };
}
