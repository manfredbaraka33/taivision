export default function Modal({ title, children }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-pine-950/60 p-5 backdrop-blur-sm">
      <div role="dialog" aria-modal="true" aria-label={title}
           className="max-h-[80vh] w-full max-w-lg overflow-auto rounded-2xl border border-pine-200 bg-white p-6 shadow-xl dark:border-pine-800 dark:bg-pine-950">
        <h2 className="mb-3 font-display text-xl font-semibold text-pine-950 dark:text-white">{title}</h2>
        {children}
      </div>
    </div>
  );
}