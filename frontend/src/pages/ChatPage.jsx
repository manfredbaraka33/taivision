import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  createChat, decideStep, deleteChat, getAgentSettings, getLibrary,
  listChats, sendMessage, updateAgentSettings, updateChat,
} from "../api/client";
import ChatSidebar from "../components/chat/ChatSidebar";
import Composer from "../components/chat/Composer";
import DataPanel from "../components/chat/DataPanel";
import MessageList from "../components/chat/MessageList";
import Alert from "../components/ui/Alert";
import Button from "../components/ui/Button";
import Modal from "../components/ui/Modal";
import { PanelIcon } from "../components/ui/icons";
import useChat from "../hooks/useChat";

const STATE_LABEL = { running: "Working", waiting: "Waiting for you" };
const toggle = "flex shrink-0 items-center gap-2 rounded-lg px-2.5 py-1.5 text-sm font-medium text-pine-800 hover:bg-pine-50 focus-visible:outline-2 focus-visible:outline-eye-500 dark:text-pine-200 dark:hover:bg-pine-900";

function MenuIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      <path d="M4 6h16M4 12h16M4 18h16" />
    </svg>
  );
}

export default function ChatPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { chat, setChat, error: loadError } = useChat(id);
  const [chats, setChats] = useState([]);
  const [library, setLibrary] = useState([]);
  const [allowAll, setAllowAll] = useState(false);
  const [draftDatasets, setDraftDatasets] = useState([]);   // for a chat not created yet
  const [listOpen, setListOpen] = useState(true);
  const [panelOpen, setPanelOpen] = useState(false);
  const [toDelete, setToDelete] = useState(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const refreshChats = () => listChats().then(setChats).catch(() => {});

  useEffect(() => {
    refreshChats();
    getLibrary().then(setLibrary).catch((e) => setError(e.message));
    getAgentSettings().then((s) => setAllowAll(s.allow_all)).catch(() => {});
  }, []);

  useEffect(() => {
    if (!chat) return;
    refreshChats();
    setAllowAll(chat.allow_all);
  }, [chat?.state, chat?.title]); // eslint-disable-line react-hooks/exhaustive-deps

  async function handleSend(text) {
    setSending(true); setError("");
    try {
      if (!id) {
        const created = await createChat(draftDatasets);
        await sendMessage(created.id, text);
        setDraftDatasets([]);
        navigate(`/chat/${created.id}`);
      } else {
        setChat(await sendMessage(id, text));
      }
      refreshChats();
    } catch (e) {
      setError(e.message);
    } finally {
      setSending(false);
    }
  }

  async function handleDecision(stepId, decision, reply) {
    try {
      setChat(await decideStep(id, stepId, decision, reply));
      if (decision === "allow_all") setAllowAll(true);
    } catch (e) {
      setError(e.message);
    }
  }

  async function handleDatasets(ids) {
    if (!id) { setDraftDatasets(ids); return; }
    try { setChat(await updateChat(id, { dataset_ids: ids })); } catch (e) { setError(e.message); }
  }

  async function handleAllowMode(mode) {
    try { setChat(await updateChat(id, { allow_mode: mode })); } catch (e) { setError(e.message); }
  }

  async function handleAllowAll(value) {
    try { setAllowAll((await updateAgentSettings({ allow_all: value })).allow_all); } catch (e) { setError(e.message); }
  }

  async function confirmDelete() {
    try {
      await deleteChat(toDelete.id);
      if (String(toDelete.id) === id) navigate("/chat");
      setToDelete(null);
      refreshChats();
    } catch (e) {
      setError(e.message);
    }
  }

  const selectedIds = id ? (chat?.datasets.map((d) => d.id) ?? []) : draftDatasets;
  const lastMessage = chat?.messages.at(-1);
  const suggestions = chat?.state === "idle" && lastMessage?.role === "assistant" ? (lastMessage.data?.suggestions ?? []) : [];
  const shownError = error || loadError;

  return (
    <div className="flex min-h-0 min-w-0 flex-1 overflow-clip">
      <ChatSidebar open={listOpen} onClose={() => setListOpen(false)} chats={chats} activeId={id}
                   libraryCount={library.length} onNew={() => navigate("/chat")} onDelete={setToDelete} />

      <section className="flex min-w-0 flex-1 flex-col">
        <div className="flex h-14 shrink-0 items-center justify-between gap-3 border-b border-pine-100 px-4 dark:border-pine-900">
          <div className="flex min-w-0 items-center gap-2">
            {!listOpen && (
              <button type="button" onClick={() => { setListOpen(true); setPanelOpen(false); }}
                aria-label="Show chat list" className={toggle}>
                <MenuIcon /> <span className="hidden sm:inline">Chats</span>
              </button>
            )}
            <h1 className="truncate font-display text-lg font-semibold">{chat?.title ?? "New chat"}</h1>
            {STATE_LABEL[chat?.state] && (
              <span className="shrink-0 rounded-full bg-eye-50 px-2.5 py-0.5 text-xs font-medium text-amber-800 dark:bg-eye-500/15 dark:text-eye-400">
                {STATE_LABEL[chat.state]}
              </span>
            )}
          </div>
          {!panelOpen && (
            <button type="button" onClick={() => { setPanelOpen(true); setListOpen(false); }}
              aria-label="Show data panel" className={toggle}>
              <PanelIcon /> <span className="hidden sm:inline">Data</span>
            </button>
          )}
        </div>

        {shownError && <div className="mx-auto w-full max-w-3xl px-6 pt-4"><Alert>{shownError}</Alert></div>}

        <MessageList chat={chat} libraryCount={library.length} onDecision={handleDecision} onPick={handleSend} />
        <Composer onSend={handleSend} busy={sending || chat?.state === "running"}
                  waiting={chat?.state === "waiting"} suggestions={suggestions} />
      </section>

      <DataPanel open={panelOpen} library={library} selectedIds={selectedIds} onChange={handleDatasets}
                 allowAll={allowAll} onAllowAll={handleAllowAll}
                 allowMode={chat?.allow_mode} onAllowMode={id ? handleAllowMode : null}
                 onClose={() => setPanelOpen(false)} />

      {toDelete && (
        <Modal title="Delete this chat?">
          <p className="mb-6 text-sm text-stone-700 dark:text-stone-300">
            “{toDelete.title}” and its steps will be removed. Your datasets stay in the library.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setToDelete(null)}>Keep it</Button>
            <Button variant="danger" onClick={confirmDelete}>Delete chat</Button>
          </div>
        </Modal>
      )}
    </div>
  );
}