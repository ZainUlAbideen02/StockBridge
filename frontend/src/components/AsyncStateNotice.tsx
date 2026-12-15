interface AsyncStateNoticeProps {
  variant: "loading" | "error" | "empty";
  title: string;
  message: string;
}

/**
 * Shared UI convention for future API-driven dashboard and marketplace views.
 */
export function AsyncStateNotice({
  variant,
  title,
  message,
}: AsyncStateNoticeProps) {
  const styles = {
    loading: "border-slate-200 bg-slate-50 text-slate-700",
    error: "border-rose-200 bg-rose-50 text-rose-900",
    empty: "border-amber-200 bg-amber-50 text-amber-900",
  }[variant];

  return (
    <div
      role={variant === "error" ? "alert" : "status"}
      className={`rounded-xl border p-4 text-sm ${styles}`}
    >
      <p className="font-semibold">{title}</p>
      <p className="mt-1 opacity-90">{message}</p>
    </div>
  );
}
