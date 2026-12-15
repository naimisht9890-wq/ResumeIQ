"use client";

import { useEffect, useState } from "react";
import { API_BASE_URL, getAuthHeaders, JobStatusResult } from "../lib/apiClient";

export function useJobResult(jobId: string | null, pollInterval: number = 2000) {
  const [result, setResult] = useState<{ jobId: string; data: JobStatusResult } | null>(null);
  const [loadingJobId, setLoadingJobId] = useState<string | null>(null);
  const [failure, setFailure] = useState<{ jobId: string; message: string } | null>(null);

  useEffect(() => {
    if (!jobId) return;
    let active = true;
    let timer: number | undefined;

    const checkJob = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/v1/jobs/${jobId}`, {
          headers: { ...getAuthHeaders() },
        });
        if (!res.ok) {
          throw new Error("Failed to check job status.");
        }
        const job: JobStatusResult = await res.json();
        if (!active) return;
        setResult({ jobId, data: job });

        if (job.status === "completed" || job.status === "failed") {
          setLoadingJobId(null);
        } else {
          timer = window.setTimeout(checkJob, pollInterval);
        }
      } catch (err) {
        if (!active) return;
        setFailure({
          jobId,
          message: err instanceof Error ? err.message : "Failed polling job.",
        });
        setLoadingJobId(null);
      }
    };

    timer = window.setTimeout(() => {
      setLoadingJobId(jobId);
      setFailure(null);
      void checkJob();
    }, 0);

    return () => {
      active = false;
      if (timer !== undefined) window.clearTimeout(timer);
    };
  }, [jobId, pollInterval]);

  return {
    data: result?.jobId === jobId ? result.data : null,
    isLoading: jobId !== null && loadingJobId === jobId,
    error: failure?.jobId === jobId ? failure.message : null,
  };
}
