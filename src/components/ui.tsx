import {
  AlertTriangle,
  ArrowRight,
  LoaderCircle,
  RefreshCw,
  X,
} from "lucide-react";
import {
  useEffect,
  useId,
  useRef,
  type ButtonHTMLAttributes,
  type ReactNode,
} from "react";
import { createPortal } from "react-dom";
import { useApp } from "../lib/app-context";

export function cx(...values: Array<string | false | null | undefined>): string {
  return values.filter(Boolean).join(" ");
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
  trailingArrow?: boolean;
}

export function Button({
  variant = "secondary",
  size = "md",
  loading = false,
  trailingArrow = false,
  className,
  children,
  disabled,
  ...props
}: ButtonProps) {
  return (
    <button
      className={cx("btn", `btn--${variant}`, `btn--${size}`, className)}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? <LoaderCircle className="spin" size={16} aria-hidden="true" /> : null}
      <span>{children}</span>
      {trailingArrow && !loading ? <ArrowRight size={16} aria-hidden="true" /> : null}
    </button>
  );
}

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: ReactNode;
  tone?: "neutral" | "burgundy" | "moss" | "ochre" | "outline" | "danger";
  className?: string;
}) {
  return <span className={cx("badge", `badge--${tone}`, className)}>{children}</span>;
}

export function DemoBadge({ label = "DEMO · 模拟" }: { label?: string }) {
  return (
    <span className="demo-badge">
      <span className="demo-badge__dot" />
      {label}
    </span>
  );
}

export function Spinner({ label }: { label?: string }) {
  const { choose } = useApp();
  return (
    <span className="spinner" role="status" aria-live="polite">
      <LoaderCircle className="spin" size={22} aria-hidden="true" />
      {label ? <span>{label}</span> : <span className="sr-only">{choose("载入中", "Loading")}</span>}
    </span>
  );
}

export function PageLoader({ label = "正在整理会议室…" }: { label?: string }) {
  return (
    <div className="page-state page-state--loader">
      <div className="orbit-loader" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>
      <Spinner label={label} />
    </div>
  );
}

export function ErrorState({
  title,
  message,
  retry,
  action,
}: {
  title: string;
  message: string;
  retry?: () => void;
  action?: ReactNode;
}) {
  const { choose } = useApp();
  return (
    <div className="page-state page-state--error" role="alert">
      <AlertTriangle size={28} aria-hidden="true" />
      <p className="eyebrow">CONNECTION NOTE</p>
      <h2>{title}</h2>
      <p>{message}</p>
      <div className="button-row">
        {retry ? (
          <Button variant="primary" onClick={retry}>
            <RefreshCw size={15} aria-hidden="true" /> {choose("重试", "Retry")}
          </Button>
        ) : null}
        {action}
      </div>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="empty-state">
      {icon ? <div className="empty-state__icon">{icon}</div> : null}
      <h3>{title}</h3>
      <p>{description}</p>
      {action}
    </div>
  );
}

export function Modal({
  open,
  onClose,
  title,
  eyebrow,
  children,
  footer,
  width = "md",
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  eyebrow?: string;
  children: ReactNode;
  footer?: ReactNode;
  width?: "sm" | "md" | "lg";
}) {
  const { choose } = useApp();
  const titleId = useId();
  const dialogRef = useRef<HTMLDivElement>(null);
  const onCloseRef = useRef(onClose);

  onCloseRef.current = onClose;

  useEffect(() => {
    if (!open) return;
    const previous = document.activeElement as HTMLElement | null;
    const root = document.getElementById("root");
    root?.setAttribute("inert", "");
    const getFocusables = () =>
      Array.from(
        dialogRef.current?.querySelectorAll<HTMLElement>(
          'button:not([disabled]), [href], input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ) ?? [],
      );
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onCloseRef.current();
      if (event.key !== "Tab" || !dialogRef.current) return;
      const focusables = getFocusables();
      if (!focusables.length) {
        event.preventDefault();
        dialogRef.current.focus();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      const activeInside = dialogRef.current.contains(document.activeElement);
      if (event.shiftKey && (document.activeElement === first || !activeInside)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !activeInside)) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handleKey);
    const timer = window.setTimeout(() => {
      const auto = dialogRef.current?.querySelector<HTMLElement>("[data-autofocus]");
      const focusables = getFocusables();
      (auto ?? focusables[0] ?? dialogRef.current)?.focus();
    }, 30);
    return () => {
      document.removeEventListener("keydown", handleKey);
      window.clearTimeout(timer);
      root?.removeAttribute("inert");
      previous?.focus();
    };
  }, [open]);

  if (!open) return null;
  return createPortal(
    <div
      className="modal-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        className={cx("modal", `modal--${width}`)}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        ref={dialogRef}
        tabIndex={-1}
      >
        <div className="modal__header">
          <div>
            {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
            <h2 id={titleId}>{title}</h2>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={onClose}
            aria-label={choose("关闭弹窗", "Close dialog")}
          >
            <X size={19} aria-hidden="true" />
          </button>
        </div>
        <div className="modal__body">{children}</div>
        {footer ? <div className="modal__footer">{footer}</div> : null}
      </div>
    </div>,
    document.body,
  );
}

export function SectionIntro({
  index,
  eyebrow,
  title,
  description,
}: {
  index?: string;
  eyebrow: string;
  title: string;
  description?: string;
}) {
  return (
    <header className="section-intro">
      <div className="section-intro__eyebrow">
        {index ? <span>{index}</span> : null}
        <p className="eyebrow">{eyebrow}</p>
      </div>
      <h2>{title}</h2>
      {description ? <p className="section-intro__description">{description}</p> : null}
    </header>
  );
}

