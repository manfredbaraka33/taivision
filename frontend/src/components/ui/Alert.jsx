export default function Alert({ children }) {
  return (
    <div role="alert"
         className="mb-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/60 dark:text-red-200">
      {children}
    </div>
  );
}