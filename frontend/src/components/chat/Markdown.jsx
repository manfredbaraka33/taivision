import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/* eslint-disable no-unused-vars */
const components = {
  a: ({ node, ...p }) => (
    <a {...p} target="_blank" rel="noreferrer" className="font-medium text-pine-700 underline underline-offset-2 dark:text-pine-300" />
  ),
  table: ({ node, ...p }) => (
    <div className="overflow-x-auto rounded-xl border border-pine-100 dark:border-pine-800">
      <table {...p} className="w-full border-collapse text-sm" />
    </div>
  ),
  th: ({ node, ...p }) => (
    <th {...p} className="border-b border-pine-100 bg-pine-50/60 px-3 py-2 text-left text-xs font-medium text-pine-800 dark:border-pine-800 dark:bg-pine-900/60 dark:text-pine-200" />
  ),
  td: ({ node, ...p }) => <td {...p} className="border-b border-pine-100 px-3 py-2 tabular-nums dark:border-pine-900" />,
  pre: ({ node, ...p }) => (
    <pre {...p} className="overflow-x-auto rounded-xl bg-pine-950 p-4 font-mono text-xs leading-relaxed text-pine-50" />
  ),
  code: ({ node, ...p }) => <code {...p} className="rounded bg-pine-50 px-1 py-0.5 font-mono text-[0.9em] dark:bg-pine-900" />,
};

export default function Markdown({ children }) {
  return (
    <div className="space-y-3 leading-relaxed [&_h1]:font-display [&_h1]:text-xl [&_h1]:font-semibold [&_h2]:font-display [&_h2]:text-lg [&_h2]:font-semibold [&_h3]:font-semibold [&_ol]:list-decimal [&_ol]:space-y-1 [&_ol]:pl-5 [&_pre_code]:bg-transparent [&_pre_code]:p-0 [&_strong]:font-semibold [&_ul]:list-disc [&_ul]:space-y-1 [&_ul]:pl-5">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>{children}</ReactMarkdown>
    </div>
  );
}