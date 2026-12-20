import { formatPeriod, VERSION_LABEL } from "../../lib/format";
import { CloseIcon } from "../ui/icons";

function Switch({ checked, onChange, label }) {
  return (
    <button type="button" role="switch" aria-checked={checked} aria-label={label} onClick={() => onChange(!checked)}
      className={`relative h-6 w-11 shrink-0 rounded-full transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-eye-500 ${checked ? "bg-pine-700" : "bg-stone-300 dark:bg-pine-800"}`}>
      <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${checked ? "translate-x-5" : "translate-x-0.5"}`} />
    </button>
  );
}

export default function DataPanel({ open, library, selectedIds, onChange, allowAll, onAllowAll, allowMode, onAllowMode, onClose }) {
  if (!open) return null;
  const selected = library.filter((d) => selectedIds.includes(d.id));
  const available = library.filter((d) => !selectedIds.includes(d.id));

  return (
    <aside aria-label="Data in this chat"
      className="flex w-80 min-w-[14rem] shrink flex-col overflow-y-auto overflow-x-auto border-l border-pine-100 bg-white/60 [overflow-wrap:anywhere] dark:border-pine-900 dark:bg-pine-950/40">
      <div className="flex items-center justify-between gap-2 px-5 pb-2 pt-4">
        <h2 className="min-w-0 font-display text-lg font-semibold">Data in this chat</h2>
        <button type="button" onClick={onClose} aria-label="Hide data panel"
          className="shrink-0 rounded-lg p-1.5 text-stone-400 hover:bg-pine-50 hover:text-pine-900 focus-visible:outline-2 focus-visible:outline-eye-500 dark:hover:bg-pine-900 dark:hover:text-white">
          <CloseIcon />
        </button>
      </div>
      <p className="px-5 text-sm text-stone-600 dark:text-stone-400">
        TaiVision sees your whole library. Datasets added here are the ones it focuses on first.
      </p>

      <ul className="mt-4 space-y-2 px-5">
        {selected.length === 0 && (
          <li className="rounded-xl border border-dashed border-pine-200 px-4 py-3 text-sm text-stone-500 dark:border-pine-800">
            None added. TaiVision will pick from the library itself.
          </li>
        )}
        {selected.map((d) => (
          <li key={d.id} className="rounded-xl border border-pine-100 p-3 dark:border-pine-800">
            <div className="flex items-start justify-between gap-2">
              <p className="min-w-0 font-medium text-pine-950 dark:text-white">{d.title}</p>
              <button type="button" aria-label={`Remove ${d.title}`} onClick={() => onChange(selectedIds.filter((x) => x !== d.id))}
                className="shrink-0 rounded-md p-1 text-stone-400 hover:text-red-600 focus-visible:outline-2 focus-visible:outline-eye-500">
                <CloseIcon width={16} height={16} />
              </button>
            </div>
            <p className="mt-0.5 text-xs text-stone-500">{formatPeriod(d.period)} · {d.rows.toLocaleString()} rows</p>
            <div className="mt-2 flex flex-wrap gap-1">
              {Object.keys(d.versions).map((k) => (
                <span key={k} className="rounded-full bg-pine-50 px-2 py-0.5 text-[11px] font-medium text-pine-800 dark:bg-pine-900 dark:text-pine-200">
                  {VERSION_LABEL[k]}
                </span>
              ))}
            </div>
          </li>
        ))}
      </ul>

      {available.length > 0 && (
        <div className="mt-3 px-5">
          <label htmlFor="add-dataset" className="sr-only">Add a dataset</label>
          <select id="add-dataset" value="" onChange={(e) => e.target.value && onChange([...selectedIds, Number(e.target.value)])}
            className="w-full min-w-0 rounded-lg border border-pine-200 bg-white px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-eye-500 dark:border-pine-800 dark:bg-pine-950">
            <option value="">Add a dataset from the library…</option>
            {available.map((d) => <option key={d.id} value={d.id}>{d.title}</option>)}
          </select>
        </div>
      )}

      <div className="mt-8 border-t border-pine-100 px-5 py-5 dark:border-pine-900">
        <h2 className="font-display text-lg font-semibold">Permissions</h2>
        {onAllowMode && (
          <div className="mt-3 flex items-start justify-between gap-4">
            <div className="min-w-0">
              <p className="text-sm font-medium">Allow for this chat</p>
              <p className="text-xs text-stone-500">Steps in this chat run without asking.</p>
            </div>
            <Switch checked={allowMode === "chat"} label="Allow for this chat"
              onChange={(v) => onAllowMode(v ? "chat" : "ask")} />
          </div>
        )}
        <div className="mt-4 flex items-start justify-between gap-4">
          <div className="min-w-0">
            <p className="text-sm font-medium">Allow all</p>
            <p className="text-xs text-stone-500">Every chat runs without asking. Steps still appear, so you always see what ran.</p>
          </div>
          <Switch checked={allowAll} label="Allow all" onChange={onAllowAll} />
        </div>
      </div>
    </aside>
  );
}