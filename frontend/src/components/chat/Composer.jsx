import { useRef, useState } from "react";
import { SendIcon } from "../ui/icons";

export default function Composer({ onSend, busy, waiting, suggestions = [] }) {
  const [text, setText] = useState("");
  const box = useRef(null);
  const blocked = busy || waiting;

  function grow() {
    const el = box.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }

  function send(value = text) {
    const v = value.trim();
    if (!v || blocked) return;
    onSend(v);
    setText("");
    requestAnimationFrame(grow);
  }

  return (
    <div className="shrink-0 border-t border-pine-100 bg-white/70 backdrop-blur dark:border-pine-900 dark:bg-pine-950/70">
      <div className="mx-auto max-w-3xl px-6 py-4">
        {suggestions.length > 0 && !blocked && (
          <div className="mb-3 flex flex-wrap gap-2">
            {suggestions.map((s) => (
              <button key={s} type="button" onClick={() => send(s)}
                className="rounded-full border border-pine-200 bg-white px-3.5 py-1.5 text-sm text-pine-900 transition-colors hover:border-pine-400 hover:bg-pine-50 focus-visible:outline-2 focus-visible:outline-eye-500 dark:border-pine-800 dark:bg-pine-950 dark:text-pine-100 dark:hover:bg-pine-900">
                {s}
              </button>
            ))}
          </div>
        )}
        {waiting && (
          <p className="mb-2 text-sm text-amber-800 dark:text-eye-400" aria-live="polite">
            TaiVision is waiting for your decision above.
          </p>
        )}
        <div className="flex items-end gap-2 rounded-2xl border border-pine-200 bg-white p-2 focus-within:border-pine-400 focus-within:outline-2 focus-within:outline-eye-500 dark:border-pine-800 dark:bg-pine-950">
          <label htmlFor="composer" className="sr-only">Message TaiVision</label>
          <textarea id="composer" ref={box} rows={1} value={text}
            onChange={(e) => { setText(e.target.value); grow(); }}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
            placeholder={busy ? "TaiVision is working…" : "Ask about your data…"}
            className="max-h-[200px] min-h-[40px] flex-1 resize-none bg-transparent px-2 py-2 text-sm focus:outline-none" />
          <button type="button" onClick={() => send()} disabled={blocked || !text.trim()} aria-label="Send"
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-pine-700 text-white transition-colors hover:bg-pine-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-eye-500 disabled:opacity-40 dark:bg-pine-600">
            <SendIcon />
          </button>
        </div>
      </div>
    </div>
  );
}