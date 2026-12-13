"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Search,
  X,
} from "lucide-react";
import { tr, tStatus } from "@/lib/i18n";

export function cn(...classes: Array<string | false | null | undefined>): string {
  return classes.filter(Boolean).join(" ");
}

export function useDismissPopover(open: boolean, onClose: () => void): React.RefObject<HTMLDivElement | null> {
  const ref = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (!open) return;
    const onPointerDown = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        onClose();
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        onClose();
      }
    };
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown, true);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown, true);
    };
  }, [open, onClose]);
  return ref;
}

export function PageHeader({
  icon: Icon,
  title,
  subtitle,
  action,
}: {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex min-w-0 items-center gap-3.5">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-accent text-primary shadow-sm">
          <Icon className="h-5 w-5" />
        </div>
        <div className="min-w-0">
          <h1 className="khmer-safe truncate text-xl font-bold tracking-tight text-foreground sm:text-2xl">
            {tr(title)}
          </h1>
          {subtitle && (
            <p className="khmer-safe mt-0.5 truncate text-sm text-muted">{tr(subtitle)}</p>
          )}
        </div>
      </div>
      {action && <div className="flex shrink-0 flex-wrap items-center gap-2">{action}</div>}
    </div>
  );
}

export function StatCard({
  label,
  value,
  subvalue,
  footer,
  icon: Icon,
  accent = "primary",
  onClick,
}: {
  label: string;
  value: string | number;
  subvalue?: string;
  footer?: string;
  icon?: React.ComponentType<{ className?: string }>;
  accent?: "primary" | "success" | "warning" | "danger" | "info";
  onClick?: () => void;
}) {
  const accentClasses: Record<string, string> = {
    primary: "bg-accent text-primary",
    success: "bg-success-soft text-success",
    warning: "bg-warning-soft text-warning",
    danger: "bg-danger-soft text-danger",
    info: "bg-info-soft text-info",
  };
  return (
    <div
      onClick={onClick}
      className={cn(
        "rounded-xl border border-border bg-card p-4 shadow-xs transition-all",
        onClick && "cursor-pointer hover:border-primary/40 hover:shadow-sm"
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <span className="khmer-safe text-xs font-medium text-muted">{tr(label)}</span>
        {Icon && (
          <span className={cn("flex h-8 w-8 items-center justify-center rounded-lg", accentClasses[accent])}>
            <Icon className="h-4 w-4" />
          </span>
        )}
      </div>
      <div className="tabular-nums mt-2 text-2xl font-bold tracking-tight text-foreground">{value}</div>
      {subvalue && <div className="khmer-safe tabular-nums mt-0.5 text-xs text-muted">{subvalue}</div>}
      {footer && <div className="khmer-safe mt-2 border-t border-border pt-2 text-[11px] text-muted">{tr(footer)}</div>}
    </div>
  );
}

export function Section({
  title,
  description,
  actions,
  flush = false,
  children,
  className,
}: {
  title: string;
  description?: string;
  actions?: React.ReactNode;
  flush?: boolean;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={cn("rounded-xl border border-border bg-card shadow-xs", className)}>
      <div className="flex flex-col gap-2 border-b border-border px-5 py-3.5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="khmer-safe text-[15px] font-semibold text-foreground">{tr(title)}</h2>
          {description && <p className="khmer-safe mt-0.5 text-xs text-muted">{tr(description)}</p>}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
      <div className={flush ? "overflow-x-auto" : "p-5"}>{children}</div>
    </section>
  );
}

export function Badge({
  children,
  variant = "neutral",
  dot = false,
  className,
}: {
  children: React.ReactNode;
  variant?: "neutral" | "success" | "warning" | "danger" | "info" | "primary";
  dot?: boolean;
  className?: string;
}) {
  const styles: Record<string, string> = {
    neutral: "border-border bg-card-muted text-foreground",
    success: "border-success/25 bg-success-soft text-success",
    warning: "border-warning/30 bg-warning-soft text-warning",
    danger: "border-danger/25 bg-danger-soft text-danger",
    info: "border-info/25 bg-info-soft text-info",
    primary: "border-primary/25 bg-accent text-primary",
  };
  const labelText = typeof children === "string" ? tStatus(children) : children;
  return (
    <span
      className={cn(
        "khmer-safe inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold",
        styles[variant],
        className
      )}
    >
      {dot && <span className="h-1.5 w-1.5 rounded-full bg-current" />}
      {labelText}
    </span>
  );
}

export function statusVariant(status: string): "success" | "warning" | "danger" | "info" | "neutral" | "primary" {
  const s = status.toUpperCase();
  if (["ACTIVE", "CLEAN", "INSPECTED", "CONFIRMED", "GUARANTEED", "APPROVED", "COMPLETED", "VERIFIED", "POSTED", "PAID", "ISSUED", "BALANCED"].includes(s)) return "success";
  if (["TENTATIVE", "PENDING", "PENDING_APPROVAL", "CLEANING", "IN_PROGRESS", "ON_HOLD", "OOS", "PARTIAL", "SUBMITTED", "HOLD"].includes(s)) return "warning";
  if (["OOO", "DIRTY", "CANCELLED", "NO_SHOW", "REJECTED", "VOIDED", "VOID", "REVERSED", "FAILED", "INACTIVE", "LOCKED"].includes(s)) return "danger";
  if (["CHECKED_IN", "OCCUPIED", "OPEN", "ASSIGNED"].includes(s)) return "info";
  return "neutral";
}

export function Button({
  children,
  variant = "primary",
  size = "md",
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "danger" | "ghost";
  size?: "sm" | "md";
}) {
  const vStyles: Record<string, string> = {
    primary: "bg-primary text-primary-foreground hover:opacity-90 shadow-xs",
    secondary: "border border-border bg-card text-foreground hover:bg-card-muted",
    danger: "border border-danger/30 bg-danger-soft text-danger hover:opacity-90",
    ghost: "text-muted hover:bg-card-muted hover:text-foreground",
  };
  const sStyles = size === "sm" ? "px-2.5 py-1.5 text-xs" : "px-3.5 py-2 text-sm";
  return (
    <button
      {...props}
      className={cn(
        "khmer-safe inline-flex items-center justify-center gap-1.5 rounded-lg font-medium transition disabled:cursor-not-allowed disabled:opacity-50",
        vStyles[variant],
        sStyles,
        className
      )}
    >
      {children}
    </button>
  );
}

export function FieldLabel({ children, required }: { children: string; required?: boolean }) {
  return (
    <label className="khmer-safe mb-1 block text-xs font-medium text-foreground">
      {tr(children)}
      {required && <span className="ml-0.5 text-danger">*</span>}
    </label>
  );
}

export function Input({
  placeholder,
  className,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      {...props}
      placeholder={placeholder ? tr(placeholder) : undefined}
      className={cn(
        "khmer-safe w-full rounded-lg border border-border bg-card px-3 py-2 text-sm text-foreground placeholder:text-muted focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20",
        className
      )}
    />
  );
}

export interface SelectOption {
  value: string;
  label: string;
  group?: string;
  disabled?: boolean;
}

/**
 * Custom Portal-rendered searchable <Select> (Zero OS <select> popups per ui-design-standards.md).
 */
export function Select({
  value,
  onChange,
  options,
  placeholder = "Select...",
  searchable,
  compact = false,
  required,
  disabled,
  className,
}: {
  value: string;
  onChange: (val: string) => void;
  options: SelectOption[];
  placeholder?: string;
  searchable?: boolean;
  compact?: boolean;
  required?: boolean;
  disabled?: boolean;
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [coords, setCoords] = useState<{ top: number; left: number; width: number; flip: boolean }>({
    top: 0,
    left: 0,
    width: 220,
    flip: false,
  });
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const menuRef = useRef<HTMLDivElement | null>(null);

  const enableSearch = searchable ?? options.length >= 8;
  const selected = options.find((o) => o.value === value);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter((o) => tr(o.label).toLowerCase().includes(q) || o.label.toLowerCase().includes(q));
  }, [options, query]);

  useEffect(() => {
    if (!open || !triggerRef.current) return;
    const rect = triggerRef.current.getBoundingClientRect();
    const spaceBelow = window.innerHeight - rect.bottom;
    const flip = spaceBelow < 240 && rect.top > 240;
    setCoords({
      top: flip ? rect.top - 6 : rect.bottom + 6,
      left: rect.left,
      width: Math.max(rect.width, compact ? 110 : 180),
      flip,
    });
  }, [open, compact]);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (e: MouseEvent) => {
      if (
        triggerRef.current?.contains(e.target as Node) ||
        menuRef.current?.contains(e.target as Node)
      ) {
        return;
      }
      setOpen(false);
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown, true);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown, true);
    };
  }, [open]);

  return (
    <div className={cn("relative inline-block w-full", className)}>
      {required && (
        <input
          tabIndex={-1}
          required
          value={value}
          onChange={() => {}}
          className="pointer-events-none absolute inset-0 h-0 w-0 opacity-0"
        />
      )}
      <button
        ref={triggerRef}
        type="button"
        disabled={disabled}
        onClick={() => {
          setQuery("");
          setOpen((v) => !v);
        }}
        className={cn(
          "khmer-safe flex w-full items-center justify-between gap-2 rounded-lg border border-border bg-card text-left text-foreground transition hover:border-primary/50 focus:border-primary focus:outline-none disabled:opacity-50",
          compact ? "px-2.5 py-1 text-xs" : "px-3 py-2 text-sm"
        )}
      >
        <span className={cn("truncate", !selected && "text-muted")}>
          {selected ? tr(selected.label) : tr(placeholder)}
        </span>
        <ChevronDown className={cn("h-3.5 w-3.5 shrink-0 text-muted transition-transform", open && "rotate-180")} />
      </button>

      {open &&
        typeof document !== "undefined" &&
        createPortal(
          <div
            ref={menuRef}
            style={{
              position: "fixed",
              top: coords.flip ? undefined : coords.top,
              bottom: coords.flip ? window.innerHeight - coords.top : undefined,
              left: Math.min(coords.left, window.innerWidth - coords.width - 12),
              width: coords.width,
            }}
            className="z-[130] overflow-hidden rounded-xl border border-border bg-card shadow-xl"
          >
            {enableSearch && (
              <div className="flex items-center gap-2 border-b border-border px-2.5 py-2">
                <Search className="h-3.5 w-3.5 text-muted" />
                <input
                  autoFocus
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder={tr("Search options...")}
                  className="khmer-safe w-full bg-transparent text-xs text-foreground placeholder:text-muted focus:outline-none"
                />
              </div>
            )}
            <div className="max-h-60 overflow-y-auto p-1">
              {filtered.length === 0 ? (
                <div className="px-3 py-2 text-xs text-muted">{tr("No options found")}</div>
              ) : (
                filtered.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    disabled={opt.disabled}
                    onClick={() => {
                      onChange(opt.value);
                      setOpen(false);
                    }}
                    className={cn(
                      "khmer-safe flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs transition",
                      opt.value === value
                        ? "bg-accent font-semibold text-primary"
                        : "text-foreground hover:bg-card-muted",
                      opt.disabled && "cursor-not-allowed opacity-40"
                    )}
                  >
                    <span className="truncate">{tr(opt.label)}</span>
                    {opt.value === value && <Check className="h-3.5 w-3.5 shrink-0" />}
                  </button>
                ))
              )}
            </div>
          </div>,
          document.body
        )}
    </div>
  );
}

export function Modal({
  open,
  onClose,
  title,
  subtitle,
  children,
  size = "md",
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  size?: "sm" | "md" | "lg" | "xl";
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  const maxW: Record<string, string> = {
    sm: "max-w-md",
    md: "max-w-lg",
    lg: "max-w-2xl",
    xl: "max-w-4xl",
  };
  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs">
      <div className={cn("max-h-[90vh] w-full overflow-y-auto rounded-2xl border border-border bg-card shadow-2xl", maxW[size])}>
        <div className="sticky top-0 z-10 flex items-start justify-between gap-3 border-b border-border bg-card px-5 py-4">
          <div>
            <h3 className="khmer-safe text-base font-semibold text-foreground">{tr(title)}</h3>
            {subtitle && <p className="khmer-safe mt-0.5 text-xs text-muted">{tr(subtitle)}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-muted hover:bg-card-muted hover:text-foreground"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
}

export function Tooltip({ text, children }: { text: string; children: React.ReactNode }) {
  return (
    <span className="group relative inline-flex">
      {children}
      <span className="pointer-events-none absolute bottom-full left-1/2 z-50 mb-1.5 hidden -translate-x-1/2 whitespace-nowrap rounded-md border border-border bg-card px-2 py-1 text-[11px] font-medium text-foreground shadow-md group-hover:block">
        {tr(text)}
      </span>
    </span>
  );
}

export function Th({
  children,
  sortKey,
  activeSort,
  onSort,
  align = "left",
}: {
  children: string;
  sortKey?: string;
  activeSort?: { key: string; dir: "asc" | "desc" } | null;
  onSort?: (key: string) => void;
  align?: "left" | "right";
}) {
  const isSorted = sortKey && activeSort?.key === sortKey;
  return (
    <th
      onClick={() => sortKey && onSort?.(sortKey)}
      className={cn(
        "khmer-safe whitespace-nowrap border-b border-border bg-card-muted px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-muted",
        align === "right" ? "text-right" : "text-left",
        sortKey && "cursor-pointer select-none hover:text-foreground"
      )}
    >
      <span className="inline-flex items-center gap-1">
        {tr(children)}
        {sortKey && (
          isSorted ? (
            activeSort?.dir === "asc" ? <ArrowUp className="h-3 w-3" /> : <ArrowDown className="h-3 w-3" />
          ) : (
            <ArrowUpDown className="h-3 w-3 opacity-40" />
          )
        )}
      </span>
    </th>
  );
}

export function TableEmpty({ message = "No records found", colSpan = 8 }: { message?: string; colSpan?: number }) {
  return (
    <tr>
      <td colSpan={colSpan} className="khmer-safe px-4 py-10 text-center text-sm text-muted">
        {tr(message)}
      </td>
    </tr>
  );
}

export function PaginationBar({
  page,
  pageSize,
  total,
  onPageChange,
  onPageSizeChange,
}: {
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (p: number) => void;
  onPageSizeChange: (s: number) => void;
}) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border px-4 py-3 text-xs text-muted">
      <div className="flex items-center gap-2">
        <span className="khmer-safe">{tr("Rows")}:</span>
        <div className="w-20">
          <Select
            compact
            value={String(pageSize)}
            onChange={(v) => onPageSizeChange(Number(v))}
            options={[
              { value: "10", label: "10" },
              { value: "25", label: "25" },
              { value: "50", label: "50" },
            ]}
          />
        </div>
        <span className="tabular-nums">
          {total} {tr("total")}
        </span>
      </div>
      <div className="flex items-center gap-1.5">
        <Button
          variant="secondary"
          size="sm"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
        >
          <ChevronLeft className="h-3.5 w-3.5" />
        </Button>
        <span className="tabular-nums px-2 font-medium text-foreground">
          {page} / {totalPages}
        </span>
        <Button
          variant="secondary"
          size="sm"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
        >
          <ChevronRight className="h-3.5 w-3.5" />
        </Button>
      </div>
    </div>
  );
}

export function AlertBanner({
  variant = "info",
  children,
}: {
  variant?: "success" | "warning" | "danger" | "info";
  children: React.ReactNode;
}) {
  const styles: Record<string, string> = {
    success: "border-success/25 bg-success-soft text-success",
    warning: "border-warning/30 bg-warning-soft text-warning",
    danger: "border-danger/25 bg-danger-soft text-danger",
    info: "border-info/25 bg-info-soft text-info",
  };
  return (
    <div className={cn("khmer-safe rounded-xl border px-4 py-3 text-sm font-medium", styles[variant])}>
      {children}
    </div>
  );
}
