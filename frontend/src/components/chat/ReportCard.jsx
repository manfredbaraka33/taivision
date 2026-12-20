import { Link } from "react-router-dom";
import { reportExportUrl } from "../../api/client";
import { buttonClass } from "../ui/Button";

export default function ReportCard({ m }) {
  const d = m.data;
  return (
    <div className="my-4 rounded-2xl border border-pine-200 bg-white p-5 dark:border-pine-800 dark:bg-pine-950/60">
      <div className="text-xs font-semibold text-pine-700 dark:text-pine-300">Report ready</div>
      <h3 className="mt-1 font-display text-xl font-semibold text-pine-950 dark:text-white">{d.title}</h3>
      <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">
        {d.sections} section{d.sections === 1 ? "" : "s"}
        {d.flagged > 0 && (
          <span className="text-amber-800 dark:text-eye-400">
            {" "}· {d.flagged} number{d.flagged === 1 ? "" : "s"} to check
          </span>
        )}
      </p>
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Link to={`/reports/${d.report_id}`} className={buttonClass()}>Open report</Link>
        <span className="ml-2 text-sm text-stone-500">Download</span>
        <a href={reportExportUrl(d.report_id, "docx")} className={buttonClass("secondary")}>Word</a>
        <a href={reportExportUrl(d.report_id, "pdf")} className={buttonClass("secondary")}>PDF</a>
        <a href={reportExportUrl(d.report_id, "pptx")} className={buttonClass("secondary")}>PowerPoint</a>
      </div>
    </div>
  );
}