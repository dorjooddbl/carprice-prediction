"use client";
import { useEffect, useState } from "react";

export class ApiError extends Error {
  constructor(public status: number) {
    super(`API ${status}`);
  }
}

export async function post<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  const r = await fetch(`/api/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal });
  if (!r.ok) throw new ApiError(r.status);
  return r.json();
}

/**
 * Утга өөрчлөгдөх бүрд дахин тооцуулна. Шинэ хариу иртэл өмнөх үр дүн (for) хэвээр харагдана.
 * body null бол хүсэлт илгээхгүй.
 */
export function useApi<T, B>(path: string, body: B | null) {
  const [got, setGot] = useState<{ key: string; body: B; data: T } | null>(null);
  const [failed, setFailed] = useState<string | null>(null);
  const [slow, setSlow] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const key = body === null ? null : JSON.stringify(body);
  const fresh = got !== null && got.key === key;

  useEffect(() => {
    if (key === null || fresh) return;
    const stop = new AbortController();
    const send = setTimeout(() => {
      post<T>(path, JSON.parse(key), stop.signal).then(
        (data) => { setGot({ key, body: JSON.parse(key), data }); setFailed(null); },
        () => { if (!stop.signal.aborted) setFailed(key); },
      );
    }, 180);
    const wait = setTimeout(() => setSlow(true), 4000);
    return () => { clearTimeout(send); clearTimeout(wait); stop.abort(); setSlow(false); };
  }, [path, key, fresh, attempt]);

  return {
    data: got?.data ?? null, for: got?.body ?? null, busy: key !== null && !fresh,
    failed: failed !== null && failed === key, slow,
    retry: () => { setFailed(null); setAttempt((n) => n + 1); },
  };
}
