const base = "inline-flex items-center justify-center rounded-lg px-4 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-eye-500 disabled:cursor-not-allowed disabled:opacity-50";
const outline = "border border-pine-200 text-pine-900 hover:bg-pine-50 dark:border-pine-800 dark:text-pine-100 dark:hover:bg-pine-900";

export function buttonClass(variant = "primary", active = false) {
  const variants = {
    primary: "bg-pine-700 text-white hover:bg-pine-800 dark:bg-pine-600 dark:hover:bg-pine-700",
    secondary: outline,
    danger: "bg-red-600 text-white hover:bg-red-700",
    toggle: active ? "border border-pine-700 bg-pine-700 text-white" : outline,
  };
  return `${base} ${variants[variant]}`;
}

export default function Button({ variant = "primary", active = false, className = "", ...props }) {
  return <button className={`${buttonClass(variant, active)} ${className}`} {...props} />;
}