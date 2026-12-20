const base = { width: 18, height: 18, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
               strokeWidth: 1.9, strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": true };

export const CheckIcon = (p) => <svg {...base} {...p}><path d="m5 12 5 5 9-10" /></svg>;
export const CloseIcon = (p) => <svg {...base} {...p}><path d="M18 6 6 18M6 6l12 12" /></svg>;
export const ChevronIcon = (p) => <svg {...base} {...p}><path d="m9 6 6 6-6 6" /></svg>;
export const TrashIcon = (p) => <svg {...base} width={16} height={16} {...p}><path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3" /></svg>;
export const SlashIcon = (p) => <svg {...base} {...p}><circle cx="12" cy="12" r="8" /><path d="m6.5 17.5 11-11" /></svg>;
export const AlertIcon = (p) => <svg {...base} {...p}><circle cx="12" cy="12" r="9" /><path d="M12 8v5M12 16h.01" /></svg>;
export const SendIcon = (p) => <svg {...base} {...p}><path d="M12 19V5M6 11l6-6 6 6" /></svg>;
export const PanelIcon = (p) => <svg {...base} {...p}><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M15 4v16" /></svg>;