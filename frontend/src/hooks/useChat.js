import { useCallback, useEffect, useRef, useState } from "react";
import { getChat } from "../api/client";

export default function useChat(chatId) {
  const [chat, setChat] = useState(null);
  const [error, setError] = useState("");
  const timer = useRef(null);

  const load = useCallback(async () => {
    if (!chatId) { setChat(null); return; }
    try {
      setChat(await getChat(chatId));
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }, [chatId]);

  useEffect(() => { setChat(null); load(); }, [load]);

  useEffect(() => {
    clearTimeout(timer.current);
    if (chat?.state === "running") timer.current = setTimeout(load, 1000);
    return () => clearTimeout(timer.current);
  }, [chat, load]);

  return { chat, setChat, error };
}