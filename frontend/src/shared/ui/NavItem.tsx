// src/shared/ui/NavItem.tsx
import { NavLink } from "react-router-dom";
import type { LucideIcon } from "lucide-react";

type Props = {
  to: string;
  label: string;
  icon?: LucideIcon;
  external?: boolean;
  variant?: "top" | "sidebar";
};

export default function NavItem({ to, label, icon: Icon, external = false, variant = "top" }: Props) {
  const base = "flex items-center gap-2 rounded-xl text-sm font-medium transition";
  const styles =
    variant === "sidebar"
      ? "px-3 py-2 text-slate-700 hover:bg-emerald-50 hover:text-emerald-700 [&.active]:bg-emerald-600 [&.active]:text-white"
      : "px-3 py-1.5 text-slate-700 hover:bg-emerald-50 hover:text-emerald-700 [&.active]:bg-emerald-600 [&.active]:text-white";

  if (external) {
    return (
      <a href={to} className={`${base} ${styles}`}>
        {Icon && <Icon className="h-4 w-4" />}
        <span>{label}</span>
      </a>
    );
  }

  return (
    <NavLink to={to} className={`${base} ${styles}`}>
      {Icon && <Icon className="h-4 w-4" />}
      <span>{label}</span>
    </NavLink>
  );
}
