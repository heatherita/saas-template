import { PiggyBank } from "lucide-react";
import abLogo from '@/assets/ab-logo.png';
import NavItem from "@/shared/ui/NavItem";
import { NavAudience, navItems } from "@/app/router/nav";
import { useAuth } from "@/app/providers/auth-provider";
import { BRAND_NAME } from "@/shared/lib/env";
import { useState } from "react";

export default function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [openTopGroup, setOpenTopGroup] = useState<string | null>(null);
  const [openMobileGroups, setOpenMobileGroups] = useState<Record<string, boolean>>({});

  const isAuthed = !!user;

  const show = (audience?: NavAudience) =>
    !audience ||
    audience === "any" ||
    (audience === "authed" && isAuthed) ||
    (audience === "guest" && !isAuthed) ||
    (audience === "admin" && !!user?.is_platform_admin);

  const topItems = navItems.filter(
    (n) => show(n.audience) && (n.area ?? "both") !== "sidebar"
  );
  const groupedTopItems = topItems.reduce<Record<string, typeof topItems>>((acc, item) => {
    if (!item.group) return acc;
    if (!acc[item.group]) acc[item.group] = [];
    acc[item.group].push(item);
    return acc;
  }, {});
  const ungroupedTopItems = topItems.filter((item) => !item.group);

  const toggleMobileGroup = (groupLabel: string) =>
    setOpenMobileGroups((prev) => ({
      ...prev,
      [groupLabel]: !prev[groupLabel],
    }));

  const renderTopItems = (mode: "desktop" | "mobile") => (
    <>
      {ungroupedTopItems.map((n) => (
        <NavItem key={n.to} to={n.to} label={n.label} icon={n.icon} external={n.external} variant="top" />
      ))}
      {Object.entries(groupedTopItems).map(([groupLabel, items]) =>
        mode === "desktop" ? (
          <div key={groupLabel} className="relative">
            <button
              type="button"
              aria-expanded={openTopGroup === groupLabel}
              aria-controls={`top-group-${groupLabel}`}
              onClick={() =>
                setOpenTopGroup((current) => (current === groupLabel ? null : groupLabel))
              }
              className="flex items-center rounded-xl px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-emerald-50 hover:text-emerald-700"
            >
              {groupLabel}
            </button>
            <div
              id={`top-group-${groupLabel}`}
              className={`absolute right-0 z-[60] mt-2 w-52 rounded-xl border bg-white/95 p-2 shadow-lg ${
                openTopGroup === groupLabel ? "block" : "hidden"
              }`}
            >
              <div className="flex flex-col gap-1">
                {items.map((n) => (
                  <NavItem key={n.to} to={n.to} label={n.label} icon={n.icon} external={n.external} variant="top" />
                ))}
              </div>
            </div>
          </div>
        ) : (
          <div key={groupLabel} className="pt-2">
            <button
              type="button"
              aria-expanded={!!openMobileGroups[groupLabel]}
              aria-controls={`mobile-group-${groupLabel}`}
              onClick={() => toggleMobileGroup(groupLabel)}
              className="w-full px-3 py-1 text-right text-xs font-semibold uppercase tracking-wide text-slate-500"
            >
              {groupLabel}
            </button>
            <div
              id={`mobile-group-${groupLabel}`}
              className={`flex flex-col gap-1 ${openMobileGroups[groupLabel] ? "block" : "hidden"}`}
            >
              {items.map((n) => (
                <NavItem key={n.to} to={n.to} label={n.label} icon={n.icon} external={n.external} variant="top" />
              ))}
            </div>
          </div>
        )
      )}
    </>
  );

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header / Top Nav */}
      <header className="sticky top-0 z-50 border-b bg-white/80 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-2">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-emerald-100">
              <a href="/"><img className="object-scale-down max-h-full drop-shadow-md rounded-md m-auto" src={abLogo} alt={BRAND_NAME} /></a>
            </div>
            <a href="/"><span className="text-sm font-semibold">{BRAND_NAME}</span></a>
            {isAuthed && (<span className="text-sm pl-10 font-normal right">Welcome, {user?.fullname}</span>)}
          </div>
          <button
            type="button"
            aria-label={mobileOpen ? "Close menu" : "Open menu"}
            aria-expanded={mobileOpen}
            aria-controls="mobile-menu"
            onClick={() => setMobileOpen((open) => !open)}
            className="inline-flex items-center justify-center rounded-xl border px-3 py-2 text-sm md:hidden"
          >
            {mobileOpen ? "Close" : "Menu"}
          </button>
          <nav className="hidden flex-wrap items-center gap-1 md:flex">
            {renderTopItems("desktop")}
            {isAuthed && (
              <button onClick={logout} className="ml-2 rounded-xl border px-3 py-1.5 text-sm">
                Sign Out
              </button>
            )}
          </nav>
        </div>
        <div
          id="mobile-menu"
          className={`border-t bg-white/95 md:hidden ${mobileOpen ? "block" : "hidden"}`}
        >
          <nav className="mx-auto flex max-w-7xl flex-col items-end gap-1 px-4 py-3 text-right">
            {renderTopItems("mobile")}
            {isAuthed && (
              <button onClick={logout} className="mt-2 rounded-xl border px-3 py-2 text-sm text-right">
                Sign Out
              </button>
            )}
          </nav>
        </div>
      </header>

      <div className="mx-auto flex max-w-7xl">
        {/* Sidebar */}
        <aside className="hidden w-56 border-r bg-white/80 p-4 md:block">
          <nav className="space-y-1">
            {navItems
              .filter((n) => show(n.audience) && (n.area ?? "both") !== "top")
              .map((n) => (
                <NavItem
                  key={n.to}
                  to={n.to}
                  label={n.label}
                  icon={n.icon}
                  external={n.external}
                  variant="sidebar"
                />
              ))}
          </nav>
        </aside>

        {/* Page */}
        <main className="flex-1">{children}</main>
      </div>
    </div>
  );
}
