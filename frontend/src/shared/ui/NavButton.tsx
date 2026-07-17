// src/shared/ui/NavButton.tsx
import { useLocation, useNavigate } from "react-router-dom";
import type { LucideIcon } from "lucide-react";

type Props = {
    label: string;
    icon?: LucideIcon;
    variant?: "top" | "sidebar";
    /** optional route to navigate after click */
    to?: string;
    /** optional click handler for non-nav actions */
    onClick?: () => void;
    /** force active styling (e.g., for controlled menus) */
    isActive?: boolean;
    disabled?: boolean;
};

export default function NavButton({
    label,
    icon: Icon,
    variant = "top",
    to,
    onClick,
    isActive: isActiveProp,
    disabled,
}: Props) {
    const navigate = useNavigate();
    const { pathname } = useLocation();

    // treat as active when current path matches `to`; can be overridden by prop
    const isActive = isActiveProp ?? (to ? pathname === to : false);

    const base = "flex bg-black text-white items-center gap-2 rounded-xl text-sm font-medium transition";
    const styles =
        variant === "sidebar"
            ? "px-3 py-2 text-slate-700 hover:bg-emerald-50 hover:text-emerald-700"
            : "px-3 py-1.5 text-slate-700 hover:bg-emerald-50 hover:text-emerald-700";

    const active = " bg-emerald-600 text-white";
    const disabledCls = " opacity-60 pointer-events-none";

    return (
        <button
            type="button"
            className={`${base} ${styles}${isActive ? active : ""}${disabled ? disabledCls : ""}`}
            aria-current={isActive ? "page" : undefined}
            disabled={disabled}
            onClick={() => {
                onClick?.();
                if (to) navigate(to);
            }}
        >
            {Icon && <Icon className="h-4 w-4" />}
            <span>{label}</span>
        </button>
    );
}