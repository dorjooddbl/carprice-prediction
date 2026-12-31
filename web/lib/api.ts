"use client";
import { useEffect, useState } from "react";

export class ApiError extends Error {
  constructor(public status: number) {
    super(`API ${status}`);
  }
}

const WAKING = [502, 503, 504]; // үнэгүй сервер унтаж байгаад сэрэх үеийн хариу
const PATIENCE = 150_000;

/** Унтаж байсан сервер сэрэх зуур 502 өгдөг тул бэлэн болтол нь дахин оролдоно. */
async function request(path: string, init: RequestInit): Promise<Response> {
  const giveUp = Date.now() + PATIENCE;
  for (;;) {
    const r = await fetch(`/api/${path}`, init);
    if (r.ok) return r;
    if (!WAKING.includes(r.status) || Date.now() > giveUp) throw new ApiError(r.status);
    await new Promise((next) => setTimeout(next, 3000));
    init.signal?.throwIfAborted();
  }
}

/** Хуудас нээгдмэгц API-г сэрээнэ: хүн машинаа сонгож дуустал бэлэн болох магадлалтай. */
export function wake() {
  request("health", { cache: "no-store" }).catch(() => {});
}

export async function post<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  return (await request(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal })).json();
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
