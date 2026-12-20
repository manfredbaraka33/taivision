import { useState } from "react";
import Button from "../ui/Button";

function PlanList({ plan, excluded, onToggle, editable }) {
  return (
    <ul className="mt-3 divide-y divide-pine-100 rounded-xl border border-pine-100 dark:divide-pine-900 dark:border-pine-800">
      {plan.map((p, i) => {
        const on = !excluded.has(i);
        return (
          <li key={i}>
            <label className={`flex gap-3 px-3 py-2.5 text-sm ${editable ? "cursor-pointer" : ""} ${on ? "" : "opacity-50"}`}>
              {editable && (
                <input type="checkbox" checked={on} onChange={() => onToggle(i)} className="mt-0.5 h-4 w-4 shrink-0 accent-pine-700" />
              )}
              <span>
                <span className={`font-medium text-pine-950 dark:text-white ${on ? "" : "line-through"}`}>{p.label ?? p}</span>
                {p.affects && <span className="block text-stone-600 dark:text-stone-400">{p.affects}</span>}
              </span>
            </label>
          </li>
        );
      })}
    </ul>
  );
}

export default function ActionCard({ step, onDecision }) {
  const [reply, setReply] = useState("");
  const [showCode, setShowCode] = useState(false);
  const [excluded, setExcluded] = useState(new Set());
  const [busy, setBusy] = useState(false);
  const d = step.detail || {};
  const isPlan = ["clean_data", "propose_report"].includes(step.kind) && Array.isArray(d.plan);
  const isReport = step.kind === "propose_report";

  function toggle(i) {
    setExcluded((prev) => {
      const next = new Set(prev);
      if (next.has(i)) next.delete(i); else next.add(i);
      return next;
    });
  }

  async function decide(decision) {
    setBusy(true);
    await onDecision(step.id, decision, reply, [...excluded]);
    setBusy(false);
  }

  return (
    <div role="group" aria-label="Permission needed"
         className="my-3 rounded-2xl border-2 border-eye-400/70 bg-white p-5 shadow-sm dark:border-eye-500/50 dark:bg-pine-950">
      <div className="flex items-center gap-2 text-xs font-semibold text-amber-800 dark:text-eye-400">
        <span className="h-2 w-2 rounded-full bg-eye-500 motion-safe:animate-pulse" />
                {isPlan ? (isReport ? "Report plan: your approval needed" : "Cleaning plan: your approval needed") : "Permission needed"}
      </div>
      <h3 className="mt-2 font-display text-lg font-semibold text-pine-950 dark:text-white">{step.title}</h3>
      {d.why && <p className="mt-1 text-sm text-stone-700 dark:text-stone-300">{d.why}</p>}

      {(d.affects || d.data_used) && (
        <dl className="mt-3 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
          {d.affects && <div><dt className="text-xs text-stone-500">Affects</dt><dd>{d.affects}</dd></div>}
          {d.data_used && <div><dt className="text-xs text-stone-500">Data used</dt><dd>{d.data_used}</dd></div>}
        </dl>
      )}

      {isPlan && (
        <>
          <p className="mt-3 text-sm text-stone-600 dark:text-stone-400">
                       {isReport
              ? "Untick any section you don’t want, or tell TaiVision below what to add or change."
              : "Untick any step you don’t want. The original stays untouched; removed rows are set aside, not deleted."}
          </p>
          <PlanList plan={d.plan} excluded={excluded} onToggle={toggle} editable />
        </>
      )}
      {d.plan_error && <p className="mt-3 text-sm text-red-700 dark:text-red-300">Couldn’t preview this plan: {d.plan_error}</p>}

      {d.code && (
        <div className="mt-3">
          <button type="button" onClick={() => setShowCode(!showCode)} aria-expanded={showCode}
            className="text-sm font-medium text-pine-700 hover:underline focus-visible:outline-2 focus-visible:outline-eye-500 dark:text-pine-300">
            {showCode ? "Hide the code" : "Show the code"}
          </button>
          {showCode && (
            <pre className="mt-2 max-h-80 overflow-auto rounded-xl bg-pine-950 p-4 font-mono text-xs leading-relaxed text-pine-50">{d.code}</pre>
          )}
        </div>
      )}

      <label htmlFor={`reply-${step.id}`} className="mt-4 block text-sm font-medium text-pine-900 dark:text-pine-100">
        Anything to tell TaiVision? <span className="font-normal text-stone-500">(optional)</span>
      </label>
      <textarea id={`reply-${step.id}`} rows={2} value={reply} onChange={(e) => setReply(e.target.value)}
        placeholder="For example: don’t merge with October, use the September file."
        className="mt-1 w-full resize-y rounded-lg border border-pine-200 bg-white px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-eye-500 dark:border-pine-800 dark:bg-pine-950" />

      <div className="mt-4 flex flex-wrap gap-2">
        <Button onClick={() => decide("allow")} disabled={busy}>
                    {isPlan && excluded.size ? `Approve ${d.plan.length - excluded.size} of ${d.plan.length}` : isPlan ? "Approve" : "Allow"}
        </Button>
        <Button variant="secondary" onClick={() => decide("allow_chat")} disabled={busy}>Allow for this chat</Button>
        <Button variant="secondary" onClick={() => decide("allow_all")} disabled={busy}>Allow all</Button>
        <Button variant="secondary" onClick={() => decide("deny")} disabled={busy} className="sm:ml-auto">
          {reply.trim() ? "Don’t run it, send my reply" : "Deny"}
        </Button>
      </div>
    </div>
  );
}