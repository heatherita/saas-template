// src/app/router/nav.ts
import type { LucideIcon } from "lucide-react";
import { Images, LogIn, Mails, ShieldCheck, Settings } from "lucide-react";

export type NavAudience = "any" | "authed" | "guest" | "admin";
export type NavArea = "both" | "top" | "sidebar";

export type NavItemConfig = {
  to: string;
  label: string;
  icon?: LucideIcon;
  external?: boolean;
  audience?: NavAudience;  // default "any"
  area?: NavArea;          // default "both"
  group?: string;          // optional top-menu group label
};

export const navItems: NavItemConfig[] = [
  { to: "/gallery", label: "Add Media", icon: Images, audience: "authed" },
  { to: "/moderate", label: "Pending Media", icon: ShieldCheck, audience: "admin" },
  { to: "/m", label: "View All", icon: Images, audience: "any", area: "top" },
  { to: "/contact", label: "Contact", icon: Mails, audience: "any", area: "sidebar" },
  { to: "/settings", label: "Settings", icon: Settings, audience: "authed" },

  // Guest-only links (top bar)
  { to: "/signin", label: "Login", icon: LogIn, audience: "guest", area: "top" },
];
