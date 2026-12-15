import { AsyncStateNotice } from "@/components/AsyncStateNotice";

export default function Loading() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
      <AsyncStateNotice
        variant="loading"
        title="Loading StockBridge"
        message="Preparing marketplace view..."
      />
    </div>
  );
}
