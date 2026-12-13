"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BedDouble,
  Bell,
  Building2,
  CalendarCheck,
  Check,
  ChevronDown,
  ChevronRight,
  ClipboardList,
  CreditCard,
  DollarSign,
  FileBarChart2,
  Globe,
  Hotel as HotelIcon,
  KeyRound,
  LayoutDashboard,
  LogOut,
  Maximize2,
  Menu,
  Moon,
  Package,
  Plus,
  Search,
  Settings,
  Sparkles,
  Sun,
  UserCheck,
  UserCircle,
  Users,
  UtensilsCrossed,
  Wrench,
  X,
} from "lucide-react";
import { AccentColor, TextSize, useAuth } from "@/components/auth-provider";
import { cn, useDismissPopover } from "@/components/ui";
import { apiFetch, formatDateDMY } from "@/lib/api";
import { tr } from "@/lib/i18n";

interface NavItem {
  label: string;
  href: string;
  module: string;
  icon: React.ComponentType<{ className?: string }>;
}

interface NavGroup {
  title: string;
  items: NavItem[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    title: "Operations",
    items: [
      { label: "Dashboard", href: "/", module: "dashboard", icon: LayoutDashboard },
      { label: "Front Office", href: "/front-office", module: "front_office", icon: KeyRound },
      { label: "Reservations", href: "/reservations", module: "reservations", icon: CalendarCheck },
      { label: "Rooms & Rates", href: "/rooms", module: "rooms", icon: BedDouble },
      { label: "Guests & Companies", href: "/guests", module: "guests", icon: Users },
    ],
  },
  {
    title: "Finance & Services",
    items: [
      { label: "Billing & Folios", href: "/billing", module: "folios", icon: CreditCard },
      { label: "Services & Outlets", href: "/services", module: "services", icon: UtensilsCrossed },
      { label: "Expenses", href: "/expenses", module: "expenses", icon: DollarSign },
    ],
  },
  {
    title: "Property & Back Office",
    items: [
      { label: "Housekeeping", href: "/housekeeping", module: "housekeeping", icon: Sparkles },
      { label: "Maintenance", href: "/maintenance", module: "maintenance", icon: Wrench },
      { label: "Inventory & Purchasing", href: "/inventory", module: "inventory", icon: Package },
      { label: "Staff & Shifts", href: "/staff", module: "staff", icon: UserCheck },
    ],
  },
  {
    title: "Governance",
    items: [
      { label: "Reports & Journal", href: "/reports", module: "reports", icon: FileBarChart2 },
      { label: "Settings & RBAC", href: "/settings", module: "settings", icon: Settings },
    ],
  },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const {
    user,
    loading,
    locale,
    setLocale,
    theme,
    setTheme,
    accent,
    setAccent,
    textSize,
    setTextSize,
    switchBranch,
    can,
    logout,
  } = useAuth();
  const pathname = usePathname();
  const router = useRouter();

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [quickOpen, setQuickOpen] = useState(false);
  const [branchOpen, setBranchOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<Array<{ type: string; id: string; title: string; subtitle: string; href: string }>>([]);
  const [notifs, setNotifs] = useState<{ unread_count: number; items: any[] }>({ unread_count: 0, items: [] });

  const quickRef = useDismissPopover(quickOpen, () => setQuickOpen(false));
  const branchRef = useDismissPopover(branchOpen, () => setBranchOpen(false));
  const notifRef = useDismissPopover(notifOpen, () => setNotifOpen(false));
  const userRef = useDismissPopover(userMenuOpen, () => setUserMenuOpen(false));

  // Public portal and login routes render without staff AppShell chrome
  const isPublicShellFree = pathname === "/login" || pathname.startsWith("/portal");

  useEffect(() => {
    if (!loading && !user && !isPublicShellFree) {
      router.replace("/login");
    }
  }, [loading, user, isPublicShellFree, router]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((v) => !v);
      }
      if (e.key === "Escape") {
        setSearchOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const loadNotifs = useCallback(async () => {
    if (!user || isPublicShellFree) return;
    try {
      const data = await apiFetch<{ unread_count: number; items: any[] }>("/notifications");
      setNotifs(data);
    } catch {
      // ignore
    }
  }, [user, isPublicShellFree]);

  useEffect(() => {
    loadNotifs();
    const timer = setInterval(loadNotifs, 45000);
    return () => clearInterval(timer);
  }, [loadNotifs]);

  useEffect(() => {
    if (!searchOpen || !searchQuery.trim()) {
      setSearchResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await apiFetch<{ items: any[] }>(`/search?q=${encodeURIComponent(searchQuery.trim())}`);
        setSearchResults(res.items || []);
      } catch {
        setSearchResults([]);
      }
    }, 180);
    return () => clearTimeout(timer);
  }, [searchOpen, searchQuery]);

  if (isPublicShellFree) {
    return <>{children}</>;
  }

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-bg text-sm text-muted">
        {tr("Loading workspace...")}
      </div>
    );
  }

  const activeBranch = user.hotel;
  const branches = user.branches || (activeBranch ? [activeBranch] : []);

  const currentNavLabel =
    NAV_GROUPS.flatMap((g) => g.items).find((it) => it.href === pathname)?.label ||
    (pathname === "/account" ? "My Account" : "Workspace");

  const markAllRead = async () => {
    await apiFetch("/notifications/read-all", { method: "POST" });
    loadNotifs();
  };

  return (
    <div className="flex min-h-screen bg-bg text-foreground">
      {/* Mobile Sidebar Backdrop */}
      {mobileNavOpen && (
        <div
          onClick={() => setMobileNavOpen(false)}
          className="fixed inset-0 z-40 bg-black/40 lg:hidden"
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex flex-col border-r border-border bg-card transition-all duration-200 lg:static",
          sidebarCollapsed ? "w-[72px]" : "w-64",
          mobileNavOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-border px-4">
          <Link href="/" className="flex min-w-0 items-center gap-2.5">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
              <HotelIcon className="h-5 w-5" />
            </div>
            {!sidebarCollapsed && (
              <div className="min-w-0">
                <div className="truncate text-sm font-bold tracking-tight text-foreground">HMS-BMC</div>
                <div className="khmer-safe truncate text-[11px] text-muted">
                  {locale === "km" && activeBranch?.name_km ? activeBranch.name_km : activeBranch?.name_en || "Hotel OS"}
                </div>
              </div>
            )}
          </Link>
          <button
            type="button"
            onClick={() => setSidebarCollapsed((v) => !v)}
            className="hidden rounded-lg p-1.5 text-muted hover:bg-card-muted hover:text-foreground lg:inline-flex"
          >
            <Menu className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setMobileNavOpen(false)}
            className="rounded-lg p-1.5 text-muted hover:bg-card-muted lg:hidden"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
          {NAV_GROUPS.map((group) => {
            const visibleItems = group.items.filter((it) => can(it.module, "view"));
            if (visibleItems.length === 0) return null;
            return (
              <div key={group.title}>
                {!sidebarCollapsed && (
                  <div className="khmer-safe mb-1.5 px-2.5 text-[10px] font-bold uppercase tracking-wider text-muted">
                    {tr(group.title)}
                  </div>
                )}
                <div className="space-y-0.5">
                  {visibleItems.map((it) => {
                    const Icon = it.icon;
                    const active = pathname === it.href;
                    return (
                      <Link
                        key={it.href}
                        href={it.href}
                        onClick={() => setMobileNavOpen(false)}
                        className={cn(
                          "khmer-safe flex items-center gap-3 rounded-xl px-2.5 py-2 text-[13px] font-medium transition",
                          active
                            ? "bg-accent text-primary shadow-2xs"
                            : "text-muted hover:bg-card-muted hover:text-foreground"
                        )}
                      >
                        <Icon className="h-4 w-4 shrink-0" />
                        {!sidebarCollapsed && <span className="truncate">{tr(it.label)}</span>}
                      </Link>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </nav>

        <div className="border-t border-border p-3">
          <Link
            href="/portal"
            className="khmer-safe flex items-center gap-2.5 rounded-xl border border-border bg-card-muted px-3 py-2 text-xs font-medium text-foreground hover:border-primary/40"
          >
            <Globe className="h-4 w-4 shrink-0 text-primary" />
            {!sidebarCollapsed && <span className="truncate">{tr("Guest Portal")}</span>}
          </Link>
        </div>
      </aside>

      {/* Main Content Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Header */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-border bg-card/95 px-4 backdrop-blur-xs sm:px-6">
          <div className="flex min-w-0 items-center gap-2.5">
            <button
              type="button"
              onClick={() => setMobileNavOpen(true)}
              className="rounded-lg p-2 text-muted hover:bg-card-muted lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>

            {/* Ctrl+K Search Trigger */}
            <button
              type="button"
              onClick={() => setSearchOpen(true)}
              className="flex items-center gap-2 rounded-full border border-border bg-card-muted px-3 py-1.5 text-xs text-muted transition hover:border-primary/40 hover:text-foreground"
            >
              <Search className="h-3.5 w-3.5" />
              <span className="khmer-safe hidden sm:inline">{tr("Search...")}</span>
              <kbd className="hidden rounded border border-border bg-card px-1.5 py-0.5 text-[10px] font-semibold text-muted md:inline">
                Ctrl+K
              </kbd>
            </button>

            {/* Custom BranchSwitcher Popover */}
            {activeBranch && (
              <div ref={branchRef} className="relative">
                <button
                  type="button"
                  onClick={() => setBranchOpen((v) => !v)}
                  className="flex items-center gap-2 rounded-full border border-border bg-card px-2.5 py-1 text-xs font-medium text-foreground hover:border-primary/50"
                >
                  <Building2 className="h-3.5 w-3.5 text-primary" />
                  <span className="rounded bg-accent px-1.5 py-0.5 text-[10px] font-bold text-primary">
                    {activeBranch.code}
                  </span>
                  <span className="khmer-safe hidden max-w-[160px] truncate md:inline">
                    {locale === "km" && activeBranch.name_km ? activeBranch.name_km : activeBranch.name_en}
                  </span>
                  <ChevronDown className={cn("h-3 w-3 text-muted transition-transform", branchOpen && "rotate-180")} />
                </button>
                {branchOpen && (
                  <div
                    role="listbox"
                    className="absolute left-0 mt-2 w-72 rounded-xl border border-border bg-card p-1.5 shadow-xl"
                  >
                    <div className="khmer-safe px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-muted">
                      {tr("Property / Branch")}
                    </div>
                    {branches.map((b) => (
                      <button
                        key={b.id}
                        type="button"
                        onClick={async () => {
                          await switchBranch(b.id);
                          setBranchOpen(false);
                        }}
                        className={cn(
                          "flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-left text-xs transition",
                          b.id === activeBranch.id ? "bg-accent text-primary" : "hover:bg-card-muted"
                        )}
                      >
                        <div className="min-w-0">
                          <div className="font-semibold">{b.code} — {b.name_en}</div>
                          {b.name_km && <div className="khmer-safe truncate text-[11px] text-muted">{b.name_km}</div>}
                        </div>
                        {b.id === activeBranch.id && <Check className="h-4 w-4 shrink-0" />}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Business Date & Exchange Rate Pill */}
            {activeBranch && (
              <div className="tabular-nums hidden items-center gap-2 rounded-full border border-border bg-card-muted px-3 py-1 text-[11px] font-medium text-muted xl:flex">
                <span>{tr("Biz Date")}: <strong className="text-foreground">{formatDateDMY(activeBranch.business_date)}</strong></span>
                <span className="text-border">|</span>
                <span>1 USD = <strong className="text-foreground">4,100 KHR</strong></span>
              </div>
            )}
          </div>

          {/* Right Header Controls */}
          <div className="flex items-center gap-2">
            {/* Quick Create Popover */}
            <div ref={quickRef} className="relative">
              <button
                type="button"
                onClick={() => setQuickOpen((v) => !v)}
                className="flex items-center gap-1 rounded-lg bg-primary px-2.5 py-1.5 text-xs font-semibold text-primary-foreground shadow-xs hover:opacity-90"
              >
                <Plus className="h-3.5 w-3.5" />
                <span className="khmer-safe hidden sm:inline">{tr("Quick Create")}</span>
              </button>
              {quickOpen && (
                <div className="absolute right-0 mt-2 w-56 rounded-xl border border-border bg-card p-1.5 shadow-xl">
                  {[
                    { label: "New Reservation", href: "/reservations", show: can("reservations", "create") },
                    { label: "Front Office Check-in", href: "/front-office", show: can("front_office", "create") },
                    { label: "Post Folio / Payment", href: "/billing", show: can("payments", "create") },
                    { label: "Register Expense", href: "/expenses", show: can("expenses", "create") },
                    { label: "Report Work Order", href: "/maintenance", show: can("maintenance", "create") },
                  ]
                    .filter((x) => x.show)
                    .map((item) => (
                      <Link
                        key={item.label}
                        href={item.href}
                        onClick={() => setQuickOpen(false)}
                        className="khmer-safe block rounded-lg px-3 py-2 text-xs font-medium text-foreground hover:bg-card-muted"
                      >
                        {tr(item.label)}
                      </Link>
                    ))}
                </div>
              )}
            </div>

            {/* EN / KM Switcher */}
            <div className="flex overflow-hidden rounded-lg border border-border bg-card-muted p-0.5 text-[11px] font-semibold">
              <button
                type="button"
                onClick={() => setLocale("en")}
                className={cn(
                  "rounded-md px-2 py-1 transition",
                  locale === "en" ? "bg-card text-primary shadow-2xs" : "text-muted hover:text-foreground"
                )}
              >
                EN
              </button>
              <button
                type="button"
                onClick={() => setLocale("km")}
                className={cn(
                  "khmer-safe rounded-md px-2 py-1 transition",
                  locale === "km" ? "bg-card text-primary shadow-2xs" : "text-muted hover:text-foreground"
                )}
              >
                ខ្មែរ
              </button>
            </div>

            {/* Notifications Dropdown */}
            <div ref={notifRef} className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen((v) => !v)}
                className="relative rounded-lg border border-border bg-card p-2 text-muted hover:text-foreground"
              >
                <Bell className="h-4 w-4" />
                {notifs.unread_count > 0 && (
                  <span className="tabular-nums absolute -top-1 -right-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-danger px-1 text-[10px] font-bold text-white">
                    {notifs.unread_count}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-xl border border-border bg-card shadow-xl">
                  <div className="flex items-center justify-between border-b border-border px-3.5 py-2.5">
                    <span className="khmer-safe text-xs font-semibold">{tr("Notifications")}</span>
                    <button
                      type="button"
                      onClick={markAllRead}
                      className="khmer-safe text-[11px] font-medium text-primary hover:underline"
                    >
                      {tr("Mark all read")}
                    </button>
                  </div>
                  <div className="max-h-72 divide-y divide-border overflow-y-auto">
                    {notifs.items.length === 0 ? (
                      <div className="khmer-safe p-4 text-center text-xs text-muted">
                        {tr("No notifications")}
                      </div>
                    ) : (
                      notifs.items.map((n) => (
                        <button
                          key={n.id}
                          type="button"
                          onClick={async () => {
                            await apiFetch(`/notifications/${n.id}/read`, { method: "POST" });
                            setNotifOpen(false);
                            loadNotifs();
                            if (n.link_path) router.push(n.link_path);
                          }}
                          className={cn(
                            "w-full px-3.5 py-2.5 text-left transition hover:bg-card-muted",
                            !n.is_read && "bg-accent/35"
                          )}
                        >
                          <div className="khmer-safe text-xs font-semibold text-foreground">
                            {locale === "km" && n.title_km ? n.title_km : n.title_en}
                          </div>
                          <div className="khmer-safe mt-0.5 text-[11px] text-muted">
                            {locale === "km" && n.message_km ? n.message_km : n.message_en}
                          </div>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* User Menu */}
            <div ref={userRef} className="relative">
              <button
                type="button"
                onClick={() => setUserMenuOpen((v) => !v)}
                className="flex items-center gap-2 rounded-xl border border-border bg-card px-2.5 py-1.5 text-xs hover:bg-card-muted"
              >
                <div className="flex h-6 w-6 items-center justify-center rounded-full bg-accent text-[11px] font-bold text-primary">
                  {user.display_name.slice(0, 1).toUpperCase()}
                </div>
                <div className="hidden text-left sm:block">
                  <div className="max-w-[110px] truncate font-semibold text-foreground">{user.display_name}</div>
                  <div className="text-[10px] text-muted">{user.roles.join(", ")}</div>
                </div>
                <ChevronDown className="h-3.5 w-3.5 text-muted" />
              </button>

              {userMenuOpen && (
                <div className="absolute right-0 mt-2 w-64 rounded-xl border border-border bg-card p-3 shadow-xl">
                  <div className="mb-2 border-b border-border pb-2">
                    <div className="text-xs font-semibold text-foreground">{user.display_name}</div>
                    <div className="text-[11px] text-muted">{user.email}</div>
                  </div>

                  {/* Theme Switcher */}
                  <div className="mb-2.5 flex items-center justify-between">
                    <span className="khmer-safe text-xs text-muted">{tr("Theme")}</span>
                    <div className="flex rounded-lg border border-border bg-card-muted p-0.5">
                      <button
                        type="button"
                        onClick={() => setTheme("light")}
                        className={cn("rounded-md p-1", theme === "light" ? "bg-card text-primary shadow-2xs" : "text-muted")}
                      >
                        <Sun className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => setTheme("dark")}
                        className={cn("rounded-md p-1", theme === "dark" ? "bg-card text-primary shadow-2xs" : "text-muted")}
                      >
                        <Moon className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>

                  {/* Accent Swatches */}
                  <div className="mb-2.5 flex items-center justify-between">
                    <span className="khmer-safe text-xs text-muted">{tr("Accent")}</span>
                    <div className="flex items-center gap-1.5">
                      {(["teal", "indigo", "amber", "slate"] as AccentColor[]).map((a) => (
                        <button
                          key={a}
                          type="button"
                          onClick={() => setAccent(a)}
                          className={cn(
                            "h-4 w-4 rounded-full border",
                            a === "teal" && "bg-[#0f766e]",
                            a === "indigo" && "bg-[#4338ca]",
                            a === "amber" && "bg-[#b45309]",
                            a === "slate" && "bg-[#334155]",
                            accent === a ? "ring-2 ring-primary ring-offset-1" : "opacity-60"
                          )}
                        />
                      ))}
                    </div>
                  </div>

                  {/* Text Size */}
                  <div className="mb-3 flex items-center justify-between">
                    <span className="khmer-safe text-xs text-muted">{tr("Text Size")}</span>
                    <div className="flex rounded-lg border border-border bg-card-muted p-0.5 text-[10px] font-semibold">
                      {(["sm", "md", "lg", "xl"] as TextSize[]).map((sz) => (
                        <button
                          key={sz}
                          type="button"
                          onClick={() => setTextSize(sz)}
                          className={cn(
                            "rounded px-1.5 py-0.5 uppercase",
                            textSize === sz ? "bg-card text-primary shadow-2xs" : "text-muted"
                          )}
                        >
                          {sz}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="space-y-1 border-t border-border pt-2">
                    <button
                      type="button"
                      onClick={() => {
                        if (document.fullscreenElement) document.exitFullscreen();
                        else document.documentElement.requestFullscreen().catch(() => {});
                        setUserMenuOpen(false);
                      }}
                      className="khmer-safe flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs hover:bg-card-muted"
                    >
                      <Maximize2 className="h-3.5 w-3.5 text-muted" />
                      {tr("Toggle Fullscreen")}
                    </button>
                    <Link
                      href="/account"
                      onClick={() => setUserMenuOpen(false)}
                      className="khmer-safe flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs hover:bg-card-muted"
                    >
                      <UserCircle className="h-3.5 w-3.5 text-muted" />
                      {tr("My Account")}
                    </Link>
                    <button
                      type="button"
                      onClick={async () => {
                        setUserMenuOpen(false);
                        await logout();
                        router.replace("/login");
                      }}
                      className="khmer-safe flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs text-danger hover:bg-danger-soft"
                    >
                      <LogOut className="h-3.5 w-3.5" />
                      {tr("Sign Out")}
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Breadcrumbs */}
        <div className="flex items-center gap-1.5 border-b border-border bg-card/50 px-4 py-2 text-xs text-muted sm:px-6">
          <Link href="/" className="khmer-safe hover:text-foreground">{tr("HMS-BMC")}</Link>
          <ChevronRight className="h-3 w-3" />
          <span className="khmer-safe font-medium text-foreground">{tr(currentNavLabel)}</span>
        </div>

        <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 sm:p-6">
          {children}
        </main>
      </div>

      {/* Ctrl+K Global Command Search Palette */}
      {searchOpen && (
        <div className="fixed inset-0 z-[120] flex items-start justify-center bg-black/50 p-4 pt-20 backdrop-blur-xs">
          <div className="w-full max-w-lg overflow-hidden rounded-2xl border border-border bg-card shadow-2xl">
            <div className="flex items-center gap-2.5 border-b border-border px-4 py-3">
              <Search className="h-4 w-4 text-muted" />
              <input
                autoFocus
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={tr("Search booking ref, guest name, phone, or room...")}
                className="khmer-safe w-full bg-transparent text-sm text-foreground placeholder:text-muted focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setSearchOpen(false)}
                className="rounded p-1 text-muted hover:bg-card-muted"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="max-h-72 divide-y divide-border overflow-y-auto">
              {searchResults.length === 0 ? (
                <div className="khmer-safe p-6 text-center text-xs text-muted">
                  {searchQuery.trim() ? tr("No matching records found") : tr("Type to search reservations, guests, or rooms")}
                </div>
              ) : (
                searchResults.map((item) => (
                  <button
                    key={`${item.type}-${item.id}`}
                    type="button"
                    onClick={() => {
                      setSearchOpen(false);
                      router.push(item.href);
                    }}
                    className="flex w-full items-center justify-between px-4 py-2.5 text-left hover:bg-card-muted"
                  >
                    <div>
                      <div className="text-sm font-medium text-foreground">{item.title}</div>
                      <div className="text-xs text-muted">{item.subtitle}</div>
                    </div>
                    <span className="rounded bg-accent px-2 py-0.5 text-[10px] font-bold uppercase text-primary">
                      {item.type}
                    </span>
                  </button>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
