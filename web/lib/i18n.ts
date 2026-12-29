"use client";
import { createContext, useContext } from "react";
import { words, type Words } from "./i18n-core";

export * from "./i18n-core";
const Ctx = createContext<Words>(words("mn"));
export const WordsProvider = Ctx.Provider;
export const useWords = () => useContext(Ctx);
