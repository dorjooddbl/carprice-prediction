"use client";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { judge } from "@/lib/cars";
import { useWords } from "@/lib/i18n";
import type { Car, Range } from "@/lib/types";

/** Компьютерт хажуугийн самбар, утсан дээр доороос гарч ирэх цонх. Үнэ нь дээр тогтож, гулсуулах явцад харагдсаар байна. */
export function EditSheet({ children, car, r, ask, busy }: { children: ReactNode; car: Car; r: Range | null; ask: number | null; busy: boolean }) {
  const { t, label, mil, span } = useWords();
  const [open, setOpen] = useState(false);
  const [past, setPast] = useState(false); // том үнэ дэлгэцээс гарсан эсэх
  const button = useRef<HTMLButtonElement>(null), sheet = useRef<HTMLElement>(null), wasOpen = useRef(false);

  // Утасны «буцах» товч цонхыг хаана
  const show = () => { window.history.pushState({ step: 2 }, ""); setOpen(true); };
  const close = useCallback(() => window.history.back(), []);
  useEffect(() => {
    const back = () => setOpen(false);
    window.addEventListener("popstate", back);
    return () => window.removeEventListener("popstate", back);
  }, []);
  useEffect(() => {
    if (open) sheet.current?.focus();
    else if (wasOpen.current) button.current?.focus();
    wasOpen.current = open;
    if (!open) return;
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [open, close]);
  const ready = r !== null;
  useEffect(() => {
    const plate = document.querySelector(".plate");
    if (!plate) return;
    const see = new IntersectionObserver(([e]) => setPast(!e.isIntersecting && e.boundingClientRect.bottom <= 0));
    see.observe(plate);
    return () => see.disconnect();
  }, [ready]);

  const kind = r && ask !== null ? judge(ask, r) : null;
  return (
    <>
      {r && (open || past) && (
        <div className={`mini ${busy ? "busy" : ""}`}>
          <span>{label(car)}<small>{car.year}{t(" он", "")}, {span(r)}</small></span>
          {kind && <em className={kind}>{{ good: t("Хямд", "Cheap"), fair: t("Боломжийн", "Fair"), bad: t("Үнэтэй", "Expensive") }[kind]}</em>}
          <b role="status">{mil(r.price)}</b>
        </div>
      )}
      {open && <div className="shade" onClick={close} />}
      <section className={`panel sheet ${open ? "open" : ""}`} ref={sheet} tabIndex={-1} aria-label={t("Өөрчилж үзэх", "Try changing it")}>
        <div className="grip"><h3>{t("Өөрчилж үзэх", "Try changing it")}</h3><button className="btn" onClick={close}>{t("Болсон", "Done")}</button></div>
        {children}
      </section>
      <button className="btn main edit" ref={button} hidden={open} aria-expanded={open} onClick={show}>{t("Он, гүйлт, үнийг өөрчлөх", "Change year, mileage or price")}</button>
    </>
  );
}
