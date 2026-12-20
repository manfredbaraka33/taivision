import { BrowserRouter, Navigate, NavLink, Route, Routes } from "react-router-dom";
import ChatPage from "./pages/ChatPage";
import DatasetPage from "./pages/DatasetPage";
import LibraryPage from "./pages/LibraryPage";
import SandboxPage from "./pages/SandboxPage";
import UploadPage from "./pages/UploadPage";
import ReportPage from "./pages/ReportPage";
import ReportsPage from "./pages/ReportsPage";

const link = ({ isActive }) =>
  `shrink-0 whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-eye-500 ${isActive
    ? "bg-pine-700 text-white"
    : "text-pine-800 hover:bg-pine-100 dark:text-pine-200 dark:hover:bg-pine-900"}`;

function Page({ children }) {
  return (
    <div className="min-h-0 min-w-0 flex-1 overflow-y-auto overflow-x-hidden">
      <main className="mx-auto max-w-6xl px-5 py-8">{children}</main>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex h-dvh flex-col overflow-x-hidden bg-paper font-sans text-pine-950 dark:bg-pine-950 dark:text-stone-100">
        <header className="shrink-0 border-b border-pine-100 bg-white/70 backdrop-blur dark:border-pine-900 dark:bg-pine-950/70">
          <div className="flex items-center gap-4 px-5 py-3">
            <span className="shrink-0 font-display text-xl font-bold tracking-tight">TaiVision</span>
            <nav aria-label="Main" className="min-w-0 flex-1 overflow-x-auto [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
              <div className="mx-auto flex w-max gap-1">
                <NavLink to="/chat" className={link}>Chat</NavLink>
                <NavLink to="/library" className={link}>Library</NavLink>
                <NavLink to="/reports" className={link}>Reports</NavLink>
                <NavLink to="/upload" className={link}>Upload</NavLink>
                <NavLink to="/sandbox" className={link}>Sandbox</NavLink>
              </div>
            </nav>
          </div>
        </header>
        <div className="flex min-h-0 min-w-0 flex-1">
          <Routes>
            <Route path="/" element={<Navigate to="/chat" replace />} />
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/chat/:id" element={<ChatPage />} />
            <Route path="/upload" element={<Page><UploadPage /></Page>} />
            <Route path="/library" element={<Page><LibraryPage /></Page>} />
            <Route path="/library/:id" element={<Page><DatasetPage /></Page>} />
            <Route path="/sandbox" element={<Page><SandboxPage /></Page>} />
            <Route path="/reports" element={<Page><ReportsPage /></Page>} />
            <Route path="/reports/:id" element={<Page><ReportPage /></Page>} />
          </Routes>
        </div>
      </div>
    </BrowserRouter>
  );
}