/** A brass watch whose wedge is the time that is left, of `totalMs`. Its hand ticks. */
export function PocketWatch({ leftMs, totalMs }: { readonly leftMs: number; readonly totalMs: number }) {
  const share = totalMs > 0 ? Math.min(1, Math.max(0, leftMs / totalMs)) : 0;
  // Always onward, so that the hand never spins back past twelve.
  const seconds = Math.ceil(Math.max(0, totalMs - leftMs) / 1000);
  return (
    <svg className="watch" viewBox="0 0 32 38" aria-hidden="true">
      <circle className="watch-ring" cx="16" cy="4.4" r="3" />
      <rect className="watch-crown" x="13.4" y="6" width="5.2" height="4.4" rx="1" />
      <circle className="watch-case" cx="16" cy="23" r="13" />
      <circle className="watch-face" cx="16" cy="23" r="10" />
      <circle
        className="watch-wedge"
        cx="16"
        cy="23"
        r="4.6"
        pathLength={100}
        strokeDasharray={`${share * 100} 100`}
        transform="rotate(-90 16 23)"
      />
      {[0, 90, 180, 270].map((a) => (
        <line key={a} className="watch-mark" x1="16" y1="14.2" x2="16" y2="16" transform={`rotate(${a} 16 23)`} />
      ))}
      <g className="watch-hand" style={{ transform: `rotate(${seconds * 6}deg)` }}>
        <line x1="16" y1="25.6" x2="16" y2="15.4" />
      </g>
      <circle className="watch-hub" cx="16" cy="23" r="1.4" />
    </svg>
  );
}
