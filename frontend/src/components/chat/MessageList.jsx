import { useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import { AlertIcon } from "../ui/icons";
import Markdown from "./Markdown";
import DatasetCard from "./DatasetCard";
import ReportCard from "./ReportCard";
import FilesCard from "./FilesCard";
import ResultBlock from "./Results";
import StepGroup from "./StepGroup";

const STARTERS = [
  "What data do I have?",
  "Summarise my most recent upload",
  "Check the quality of my latest data",
  "Compare revenue in my last two months",
];

function timeline(chat) {
  const items = [
    ...chat.messages.map((m) => ({ type: "message", at: m.created_at, m })),
    ...chat.steps.map((s) => ({ type: "step", at: s.created_at, s })),
  ].sort((a, b) => (a.at < b.at ? -1 : a.at > b.at ? 1 : 0));

  const grouped = [];   // consecutive steps become one group
  for (const item of items) {
    const last = grouped[grouped.length - 1];
    if (item.type === "step" && last?.type === "steps") last.steps.push(item.s);
    else if (item.type === "step") grouped.push({ type: "steps", key: `g${item.s.id}`, steps: [item.s] });
    else grouped.push({ type: "message", key: `m${item.m.id}`, m: item.m });
  }
  return grouped;
}

function UserMessage({ m }) {
  return (
    <div className="my-4 flex justify-end">
      <div className="max-w-[75%] whitespace-pre-wrap rounded-2xl rounded-br-md bg-pine-700 px-4 py-2.5 text-white dark:bg-pine-600">
        {m.content}
      </div>
    </div>
  );
}

function AssistantMessage({ m }) {
  const kind = m.data?.kind;
  if (kind === "kpis" || kind === "chart" || kind === "table") return <ResultBlock m={m} />;
  if (kind === "files") return <FilesCard m={m} />;
  if (kind === "report") return <ReportCard m={m} />;
  if (kind === "dataset") return <DatasetCard m={m} />;
  if (kind === "notice" || kind === "error") {
    const tone = kind === "notice"
      ? "border-eye-400/60 bg-eye-50 text-amber-900 dark:border-eye-500/40 dark:bg-eye-500/10 dark:text-eye-400"
      : "border-red-200 bg-red-50 text-red-800 dark:border-red-900 dark:bg-red-950/60 dark:text-red-200";
    return (
      <div className={`my-4 flex gap-3 rounded-xl border px-4 py-3 text-sm ${tone}`}>
        <AlertIcon className="mt-0.5 shrink-0" />
        <p>{m.content}</p>
      </div>
    );
  }
      return <div className="my-4 text-pine-950 dark:text-stone-100"><Markdown>{m.content}</Markdown></div>;
}

function Welcome({ libraryCount, onPick }) {
  return (
    <div className="flex min-h-full flex-col items-center justify-center py-16 text-center">
      <h2 className="font-display text-3xl font-bold tracking-tight text-pine-950 dark:text-white">
        What do you need from your data?
      </h2>
      {libraryCount === 0 ? (
        <p className="mt-3 max-w-md text-stone-600 dark:text-stone-400">
          Your library is empty. <Link to="/upload" className="font-medium text-pine-700 underline dark:text-pine-300">Upload a file</Link> first,
          and TaiVision will be able to work with it.
        </p>
      ) : (
        <>
          <p className="mt-3 max-w-md text-stone-600 dark:text-stone-400">
            TaiVision can see all {libraryCount} dataset{libraryCount === 1 ? "" : "s"} in your library. Ask anything, or start with one of these.
          </p>
          <div className="mt-6 flex max-w-xl flex-wrap justify-center gap-2">
            {STARTERS.map((s) => (
              <button key={s} type="button" onClick={() => onPick(s)}
                className="rounded-full border border-pine-200 bg-white px-4 py-2 text-sm text-pine-900 transition-colors hover:border-pine-400 hover:bg-pine-50 focus-visible:outline-2 focus-visible:outline-eye-500 dark:border-pine-800 dark:bg-pine-950 dark:text-pine-100 dark:hover:bg-pine-900">
                {s}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export default function MessageList({ chat, libraryCount, onDecision, onPick }) {
  const bottom = useRef(null);
  const items = chat ? timeline(chat) : [];
  const lastStamp = chat ? `${chat.messages.length}-${chat.steps.map((s) => s.status).join("")}` : "";

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end", behavior: "smooth" });
  }, [lastStamp]);

  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <div className="mx-auto h-full max-w-3xl px-6 py-6">
        {!chat || items.length === 0 ? (
          <Welcome libraryCount={libraryCount} onPick={onPick} />
        ) : (
          <>
            {items.map((it) => it.type === "message"
              ? (it.m.role === "user" ? <UserMessage key={it.key} m={it.m} /> : <AssistantMessage key={it.key} m={it.m} />)
              : <StepGroup key={it.key} steps={it.steps} onDecision={onDecision} />)}
            {chat.state === "running" && !chat.steps.some((s) => s.status === "running") && (
              <div className="my-4 flex items-center gap-2 text-sm text-stone-500" aria-live="polite">
                <span className="h-2 w-2 rounded-full bg-eye-500 motion-safe:animate-pulse" />
                TaiVision is thinking
              </div>
            )}
          </>
        )}
        <div ref={bottom} />
      </div>
    </div>
  );
}