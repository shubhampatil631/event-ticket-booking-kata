import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "ghost" | "danger";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
}

const VARIANT_CLASSES: Record<Variant, string> = {
  primary:
    "bg-[#C2410C] text-white hover:bg-[#9A3412] disabled:bg-stone-200 disabled:text-stone-500",
  secondary:
    "border border-[#E6E2D8] bg-white text-zinc-900 hover:bg-stone-50 disabled:opacity-50",
  ghost: "text-zinc-700 hover:bg-stone-100 disabled:opacity-50",
  danger:
    "bg-red-700 text-white hover:bg-red-800 disabled:bg-stone-200 disabled:text-stone-500",
};

export function Button({
  variant = "primary",
  className = "",
  type = "button",
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center rounded-lg px-4 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C2410C] focus-visible:ring-offset-2 disabled:cursor-not-allowed ${VARIANT_CLASSES[variant]} ${className}`}
      {...rest}
    />
  );
}
