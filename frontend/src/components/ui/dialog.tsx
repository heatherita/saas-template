import React, {
    createContext,
    useContext,
    useEffect,
    useId,
    useMemo,
    useRef,
    useState,
    isValidElement,
    cloneElement,
    type ReactNode,
    type ReactElement,
} from "react";
import { createPortal } from "react-dom";

type DialogCtx = {
    open: boolean;
    setOpen: (v: boolean) => void;
    titleId: string;
    descriptionId: string;
};
const Ctx = createContext<DialogCtx | null>(null);

type DialogProps = {
    open?: boolean;                         // optional controlled mode
    onOpenChange?: (open: boolean) => void; // optional controlled mode
    children: ReactNode;
};
export function Dialog({ open: controlledOpen, onOpenChange, children }: DialogProps) {
    const [uncontrolled, setUncontrolled] = useState(false);
    const open = controlledOpen ?? uncontrolled;
    const setOpen = (v: boolean) => (onOpenChange ? onOpenChange(v) : setUncontrolled(v));
    const uid = useId();

    const value = useMemo<DialogCtx>(() => ({
        open,
        setOpen,
        titleId: `dialog-title-${uid}`,
        descriptionId: `dialog-desc-${uid}`,
    }), [open, uid]);

    return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

type DialogTriggerProps = { asChild?: boolean; children: React.ReactElement };

export function DialogTrigger({ asChild, children }: DialogTriggerProps) {
    const ctx = useRequiredCtx("DialogTrigger");

    // assert it's a valid element and type its props to include onClick
    if (!isValidElement(children)) throw new Error("DialogTrigger needs a single React element child");
    const child = children as React.ReactElement<{ onClick?: (e: React.MouseEvent) => void }>;

    const handleClick = (e: React.MouseEvent) => {
        child.props.onClick?.(e);
        if (!e.defaultPrevented) ctx.setOpen(true);
    };

    return asChild
        ? cloneElement(child, { onClick: handleClick })
        : <button type="button" onClick={handleClick}>{children}</button>;
}

type DialogContentProps = {
    children: ReactNode;
    className?: string;
    onInteractOutside?: () => void;
};
export function DialogContent({ children, className, onInteractOutside }: DialogContentProps) {
    const ctx = useRequiredCtx("DialogContent");
    const overlayRef = useRef<HTMLDivElement | null>(null);
    const panelRef = useRef<HTMLDivElement | null>(null);

    // Close on ESC
    useEffect(() => {
        if (!ctx.open) return;
        const onKey = (e: KeyboardEvent) => {
            if (e.key === "Escape") ctx.setOpen(false);
            if (e.key === "Tab") trapTab(e, panelRef.current);
        };
        document.addEventListener("keydown", onKey);
        return () => document.removeEventListener("keydown", onKey);
    }, [ctx]);

    // Initial focus inside panel
    useEffect(() => {
        if (!ctx.open || !panelRef.current) return;
        const focusables = getFocusable(panelRef.current);
        (focusables[0] ?? panelRef.current).focus();
    }, [ctx.open]);

    if (!ctx.open) return null;

    const overlay = (
        <div
            ref={overlayRef}
            className="fixed inset-0 z-50 bg-black/40 backdrop-blur-[2px]"
            onMouseDown={(e) => {
                if (e.target === overlayRef.current) {
                    onInteractOutside?.();
                    ctx.setOpen(false);
                }
            }}
        />
    );

    const panel = (
        <div className="fixed inset-0 z-[51] flex items-center justify-center p-4">
            <div
                ref={panelRef}
                role="dialog"
                aria-modal="true"
                aria-labelledby={ctx.titleId}
                aria-describedby={ctx.descriptionId}
                tabIndex={-1}
                className={
                    "w-full max-w-lg rounded-2xl bg-white p-5 shadow-xl outline-none ring-1 ring-black/5 " +
                    "transition-transform duration-150 ease-out animate-[fadeIn_120ms_ease-out] " +
                    (className ?? "")
                }
                onMouseDown={(e) => e.stopPropagation()}
            >
                {children}
            </div>
        </div>
    );

    return createPortal(
        <>
            {overlay}
            {panel}
        </>,
        document.body
    );
}

export function DialogHeader({ children }: { children: ReactNode }) {
    return <div className="mb-3">{children}</div>;
}

export function DialogTitle({ children }: { children: ReactNode }) {
    const { titleId } = useRequiredCtx("DialogTitle");
    return (
        <h3 id={titleId} className="text-lg font-semibold text-slate-900">
            {children}
        </h3>
    );
}

export function DialogDescription({ children }: { children: ReactNode }) {
    const { descriptionId } = useRequiredCtx("DialogDescription");
    return (
        <p id={descriptionId} className="mt-1 text-sm text-slate-600 leading-relaxed">
            {children}
        </p>
    );
}

/* ----------------- helpers ----------------- */
function useRequiredCtx(component: string): DialogCtx {
    const ctx = useContext(Ctx);
    if (!ctx) throw new Error(`${component} must be used inside <Dialog>`);
    return ctx;
}

function getFocusable(root: HTMLElement): HTMLElement[] {
    const sel = [
        "a[href]", "button:not([disabled])", "textarea:not([disabled])",
        "input:not([disabled])", "select:not([disabled])", "[tabindex]:not([tabindex='-1'])"
    ].join(",");
    return Array.from(root.querySelectorAll<HTMLElement>(sel)).filter(el => !el.hasAttribute("disabled"));
}

function trapTab(e: KeyboardEvent, container: HTMLElement | null) {
    if (!container) return;
    const f = getFocusable(container);
    if (f.length === 0) return;
    const first = f[0], last = f[f.length - 1];
    const active = document.activeElement as HTMLElement | null;
    if (e.shiftKey && active === first) { last.focus(); e.preventDefault(); }
    else if (!e.shiftKey && active === last) { first.focus(); e.preventDefault(); }
}

/* Tailwind tiny fade-in animation (optional). Add once to your globals:
@keyframes fadeIn { from { opacity: 0; transform: translateY(4px) scale(0.98); } to { opacity: 1; transform: none; } }
*/
