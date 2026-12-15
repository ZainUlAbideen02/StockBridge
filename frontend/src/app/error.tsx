"use client";

import { AsyncStateNotice } from "@/components/AsyncStateNotice";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="mx-auto max-w-3xl space-y-4 px-4 py-16 sm:px-6">
      <AsyncStateNotice
        variant="error"
        title="Something went wrong"
        message={error.message || "An unexpected error occurred while loading this page."}
      />
      <button
        type="button"
        onClick={reset}
        className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800"
      >
        Try again
      </button>
    </div>
  );
}
