import { Link, NavLink } from "react-router-dom";
import Button from "../ui/Button";
import { CloseIcon, TrashIcon } from "../ui/icons";

function StateDot({ state }) {
  if (state === "running") return <span className="h-2 w-2 shrink-0 rounded-full bg-eye-500 motion-safe:animate-pulse" aria-label="Working" />;
  if (state === "waiting") return <span className="h-2 w-2 shrink-0 rounded-full bg-eye-500" aria-label="Waiting for you" />;
  return <span className="h-2 w-2 shrink-0" />;
}

export default function ChatSidebar({ open, onClose, chats, activeId, libraryCount, onNew, onDelete }) {
  if (!open) return null;
  return (
    <aside aria-label="Chats"
      className="flex w-64 min-w-[11rem] shrink flex-col overflow-x-hidden border-r border-pine-100 bg-white/60 dark:border-pine-900 dark:bg-pine-950/40">
      <div className="flex items-center gap-2 p-3">
        <Button className="min-w-0 flex-1" onClick={onNew}>New chat</Button>
        <button type="button" onClick={onClose} aria-label="Hide chat list"
          className="shrink-0 rounded-lg p-2 text-stone-400 hover:bg-pine-50 hover:text-pine-900 focus-visible:outline-2 focus-visible:outline-eye-500 dark:hover:bg-pine-900 dark:hover:text-white">
          <CloseIcon />
        </button>
      </div>
      <nav aria-label="Chat list" className="min-h-0 flex-1 overflow-y-auto overflow-x-hidden px-2 pb-3">
        <h2 className="px-2 pb-1 pt-2 text-xs font-medium text-stone-500">Chats</h2>
        {chats.length === 0 && <p className="px-2 py-1 text-sm text-stone-500">No chats yet.</p>}
        <ul>
          {chats.map((c) => (
            <li key={c.id} className="group relative">
              <NavLink to={`/chat/${c.id}`}
                className={({ isActive }) => `flex min-w-0 items-center gap-2 rounded-lg py-2 pl-2 pr-8 text-sm transition-colors focus-visible:outline-2 focus-visible:outline-eye-500 ${isActive || String(c.id) === activeId
                  ? "bg-pine-100 font-medium text-pine-950 dark:bg-pine-900 dark:text-white"
                  : "text-pine-900 hover:bg-pine-50 dark:text-pine-100 dark:hover:bg-pine-900/60"}`}>
                <StateDot state={c.state} />
                <span className="truncate">{c.title}</span>
              </NavLink>
              <button type="button" aria-label={`Delete chat: ${c.title}`} onClick={() => onDelete(c)}
                className="absolute right-1 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-stone-400 transition-opacity hover:text-red-600 focus-visible:outline-2 focus-visible:outline-eye-500">
                <TrashIcon />
              </button>
            </li>
          ))}
        </ul>
      </nav>
      <div className="border-t border-pine-100 p-2 text-sm dark:border-pine-900">
        <Link to="/library" className="flex items-center justify-between gap-2 rounded-lg px-2 py-2 hover:bg-pine-50 dark:hover:bg-pine-900/60">
          <span className="font-medium">Library</span>
          <span className="truncate tabular-nums text-stone-500">{libraryCount} dataset{libraryCount === 1 ? "" : "s"}</span>
        </Link>
        <Link to="/upload" className="block rounded-lg px-2 py-2 font-medium hover:bg-pine-50 dark:hover:bg-pine-900/60">
          Upload files
        </Link>
      </div>
    </aside>
  );
}