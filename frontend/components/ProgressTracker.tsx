"use client";
import { useEffect, useState, useCallback } from "react";
import { getJobStatus, JobStatus } from "@/lib/api";

interface Props {
  jobId: string;
  onDone: () => void;
}

export function ProgressTracker({ jobId, onDone }: Props) {
  const [status, setStatus] = useState<JobStatus | null>(null);

  const poll = useCallback(async () => {
    try {
      const s = await getJobStatus(jobId);
      setStatus(s);
      if (s.status === "done") {
        onDone();
      } else if (s.status === "failed") {
        // stop polling
      } else {
        setTimeout(poll, 2000);
      }
    } catch {
      setTimeout(poll, 5000);
    }
  }, [jobId, onDone]);

  useEffect(() => {
    poll();
  }, [poll]);

  if (!status) return (
    <div className="flex items-center gap-3 text-gray-400">
      <div className="h-4 w-4 rounded-full border-2 border-blue-500 border-t-transparent animate-spin" />
      <span>Initializing…</span>
    </div>
  );

  if (status.status === "failed") return (
    <div className="bg-red-950/30 border border-red-800/50 rounded-xl p-6">
      <p className="text-red-400 font-semibold">Generation failed</p>
      <p className="text-red-500/80 text-sm mt-1">{status.error ?? "Unknown error"}</p>
    </div>
  );

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between text-sm">
        <span className="text-gray-400">{status.progress_step || "Processing…"}</span>
        <span className="text-blue-400 font-mono font-semibold">{status.progress}%</span>
      </div>
      <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
        <div
          className="h-full bg-gradient-to-r from-blue-600 to-blue-400 rounded-full transition-all duration-500"
          style={{ width: `${status.progress}%` }}
        />
      </div>
      <p className="text-xs text-gray-600 text-center">
        This typically takes 3–10 minutes depending on repo size
      </p>
    </div>
  );
}
