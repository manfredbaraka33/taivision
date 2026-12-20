import { useEffect, useState } from "react";
import { AlertIcon, CheckIcon, ChevronIcon, SlashIcon } from "../ui/icons";
import ActionCard from "./ActionCard";

const DECISION = { allow: "you allowed it", allow_chat: "allowed for this chat", allow_all: "allowed (all)", deny: "you said no" };
const ACTIVE = ["running", "pending", "approved"];

function StatusIcon({ status }) {
  if (status === "running" || status === "approved") {
    return (
      <span className="relative flex h-[18px] w-[18px] items-center justify-center" aria-label="Running">
        <span className="absolute h-3 w-3 rounded-full bg-eye-400/60 motion-safe:animate-ping" />
        <span className="h-2.5 w-2.5 rounded-full bg-eye-500" />
      </span>
    );
  }
  if (status === "done") return <CheckIcon className="text-pine-600 dark:text-pine-300" aria-label="Done" />;
  if (status === "denied") return <SlashIcon className="text-stone-400" aria-label="Denied" />;
  return <AlertIcon className="text-red-600 dark:text-red-400" aria-label="Failed" />;
}

function StepRow({ step }) {
  const [open, setOpen] = useState(false);
  const d = step.detail || {};
  const hasDetail = d.code || d.result || d.data_used;
  return (
    <div className="py-1.5">
      <div className="flex items-start gap-3">
        <span className="mt-0.5"><StatusIcon status={step.status} /></span>
        <div className="min-w-0 flex-1 text-sm">
          <span className={step.status === "denied" ? "text-stone-500 line-through" : "text-pine-950 dark:text-stone-100"}>
            {step.title}
          </span>
          {step.decision && <span className="text-stone-500"> · {DECISION[step.decision]}</span>}
          {step.user_reply && <p className="mt-0.5 text-stone-600 dark:text-stone-400">“{step.user_reply}”</p>}
          {hasDetail && (
            <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}
              className="ml-2 text-xs font-medium text-pine-700 hover:underline dark:text-pine-300">
              {open ? "Hide" : "Details"}
            </button>
          )}
          {open && (
            <div className="mt-2 space-y-2">
              {d.data_used && <p className="text-xs text-stone-500">Data used: {d.data_used}</p>}
              {d.code && <pre className="max-h-64 overflow-auto rounded-lg bg-pine-950 p-3 font-mono text-xs text-pine-50">{d.code}</pre>}
              {d.result && <pre className="max-h-64 overflow-auto rounded-lg bg-pine-50 p-3 font-mono text-xs text-pine-900 dark:bg-pine-900 dark:text-pine-100">{d.result}</pre>}
              {d.ai_result && (
                <div>
                  <p className="mb-1 text-xs text-stone-500">Sent to the AI (personal values replaced by codes):</p>
                  <pre className="max-h-64 overflow-auto rounded-lg border border-pine-100 p-3 font-mono text-xs dark:border-pine-800">{d.ai_result}</pre>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function StepGroup({ steps, onDecision }) {
  const active = steps.some((s) => ACTIVE.includes(s.status));
  const [open, setOpen] = useState(active);
  useEffect(() => { if (active) setOpen(true); }, [active]);

  const n = steps.length;
  const label = active ? `Working · ${n} step${n === 1 ? "" : "s"}` : `${n} step${n === 1 ? "" : "s"} done`;

  return (
    <div className="my-3">
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}
        className="flex items-center gap-2 rounded-lg py-1 text-sm text-stone-600 hover:text-pine-900 focus-visible:outline-2 focus-visible:outline-eye-500 dark:text-stone-400 dark:hover:text-white">
        <ChevronIcon className={`transition-transform ${open ? "rotate-90" : ""}`} />
        {label}
      </button>
      {open && (
        <div className="ml-2 mt-1 border-l-2 border-pine-100 pl-4 dark:border-pine-800">
          {steps.map((s) => s.status === "pending"
            ? <ActionCard key={s.id} step={s} onDecision={onDecision} />
            : <StepRow key={s.id} step={s} />)}
        </div>
      )}
    </div>
  );
}