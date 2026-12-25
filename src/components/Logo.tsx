import { Link } from "react-router-dom";
import { useApp } from "../lib/app-context";
import { cx } from "./ui";

export function CouncilMark({ small = false }: { small?: boolean }) {
  return (
    <svg
      className={cx("council-mark", small && "council-mark--small")}
      viewBox="0 0 52 52"
      fill="none"
      aria-hidden="true"
    >
      <circle cx="26" cy="26" r="18.5" stroke="currentColor" strokeWidth="1.2" />
      <circle
        cx="26"
        cy="26"
        r="12"
        stroke="currentColor"
        strokeWidth="0.8"
        strokeDasharray="1.5 4"
      />
      <circle cx="26" cy="7.5" r="3.1" fill="currentColor" />
      <circle cx="42" cy="34.5" r="2.4" fill="currentColor" />
      <circle cx="12.5" cy="37.5" r="2.7" fill="currentColor" />
      <circle cx="9.6" cy="18.8" r="2.1" fill="currentColor" />
      <path
        d="M23.4 22.4L20.2 18.3M29.2 22.8L36.6 15M30.4 30.1L38.7 33.2M23 31.2L15.6 35.4"
        stroke="currentColor"
        strokeWidth="1"
      />
      <circle cx="26" cy="26" r="4.3" fill="currentColor" />
    </svg>
  );
}

export function Logo({ compact = false }: { compact?: boolean }) {
  const { choose } = useApp();
  return (
    <Link to="/" className="brand" aria-label="THE COUNCIL home">
      <CouncilMark small={compact} />
      {!compact ? (
        <span className="brand__copy">
          <span className="brand__name">THE COUNCIL</span>
          <span className="brand__tagline">
            {choose("以分歧，抵达更清楚的判断", "Intelligence through disagreement")}
          </span>
        </span>
      ) : null}
    </Link>
  );
}

