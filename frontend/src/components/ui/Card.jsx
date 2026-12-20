export default function Card({ className = "", children }) {
  return (
    <section className={`mb-4 rounded-2xl border border-pine-200 bg-white p-5 dark:border-pine-800 dark:bg-pine-950/60 ${className}`}>
      {children}
    </section>
  );
}