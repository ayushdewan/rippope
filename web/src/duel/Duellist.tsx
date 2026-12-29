import type { Mood } from "./lines";
import type { Side } from "./sides";

/** A duellist as they stand in the ring of the amphitheatre, acting out `mood`. All the acting is in `duelBar.css`. */
export function Duellist({ mood, side }: { readonly mood: Mood; readonly side: Side | "nobody" }) {
  return (
    <svg className="duellist" data-mood={mood} data-side={side} viewBox="0 0 48 44" aria-hidden="true">
      <ellipse className="d-shadow" cx="21" cy="42.4" rx="12" ry="1.6" />
      <g className="d-steam">
        <circle cx="12" cy="10" r="2.6" />
        <circle cx="30" cy="9" r="3" />
        <circle cx="21" cy="5" r="2.2" />
      </g>
      <g className="d-body">
        <path className="d-coat" d="M9 43 C8.6 33 12 27.6 21 27.6 C30 27.6 33.4 33 33 43 Z" />
        <path className="d-shirt" d="M17.6 28 L21 38 L24.4 28 Z" />
        <path className="d-tie" d="M21 30 l-3.6 -2 v4 Z M21 30 l3.6 -2 v4 Z" />
        <g className="d-head">
          <ellipse className="d-face" cx="21" cy="20.5" rx="6.4" ry="7.4" />
          <path className="d-moustache" d="M21 23.4 c-1.6 -1.4 -4 -0.8 -5 0.8 c2 0.7 4 0.5 5 -0.3 c1 0.8 3 1 5 0.3 c-1 -1.6 -3.4 -2.2 -5 -0.8 Z" />
        </g>
      </g>
      <g className="d-hat">
        <path d="M15 4.4 h12 l-1 9.6 h-10 Z" />
        <path className="d-band" d="M15.7 11 h10.6 l-0.3 3 h-10 Z" />
        <path d="M11.4 14 h19.2 v2.4 h-19.2 Z" />
      </g>
      <g className="d-quill">
        <path className="d-feather" d="M35 36 C34 27 38 20 44 17 C45 25 42 32 36.4 36 Z" />
        <line x1="34" y1="40" x2="42" y2="21" />
      </g>
      <g className="d-letter">
        <rect x="32" y="29" width="13" height="9" rx="0.8" />
        <path d="M32 29 l6.5 5 l6.5 -5" />
        <circle cx="38.5" cy="34.4" r="1.5" />
      </g>
      <g className="d-spyglass">
        <path d="M25 19 l9 -3.6 l1.6 4 l-9 3.6 Z" />
        <path className="d-brass" d="M34 14.6 l7.4 -3 l2.2 5.6 l-7.4 3 Z" />
      </g>
    </svg>
  );
}

/** A horse in the colour of its side on the way to the finish, as on the board of the amphitheatre. */
export function HorseRace({ passed, total, side }: { readonly passed: number; readonly total: number; readonly side: Side }) {
  const share = total > 0 ? Math.min(1, passed / total) : 0;
  return (
    <span className="race" data-side={side} aria-hidden="true">
      <span className="race-run" style={{ left: `${share * 100}%` }}>
        <svg className="horse" viewBox="0 0 34 24">
          <g className="h-legs h-back">
            <line x1="10" y1="14" x2="5" y2="21" />
            <line x1="12" y1="14" x2="11" y2="22" />
          </g>
          <g className="h-legs h-front">
            <line x1="21" y1="14" x2="27" y2="20" />
            <line x1="20" y1="14" x2="21" y2="22" />
          </g>
          <path className="h-tail" d="M8 10 C4 8 2 10 0.8 13" />
          <path d="M8 9.4 C12 7.6 17 9 20.4 8 L25.6 2.4 L27 0.8 L27.6 3 L32.6 6.6 L31 8.8 L27 8 L23.6 13.8 C20 16.4 12 16 8.6 14.4 C6.8 13 6.8 10.4 8 9.4 Z" />
        </svg>
      </span>
    </span>
  );
}
