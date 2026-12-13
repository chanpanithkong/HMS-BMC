"use client";

import kmDict from "./locales/km.json";

export type LocaleCode = "en" | "km";

const KM_MAP: Record<string, string> = kmDict;

let currentLocale: LocaleCode = "en";

export function setGlobalLocale(lang: LocaleCode): void {
  currentLocale = lang;
}

export function getGlobalLocale(): LocaleCode {
  return currentLocale;
}

export function tr(key: string, lang?: LocaleCode): string {
  const target = lang ?? currentLocale;
  const trimmed = key.trim();
  if (!trimmed || target === "en") return key;
  const direct = KM_MAP[trimmed];
  if (direct) return direct;
  const norm = trimmed.toUpperCase().replace(/\s+/g, "_");
  return KM_MAP[norm] || key;
}

export function tStatus(status: string, lang?: LocaleCode): string {
  const norm = status.trim().toUpperCase().replace(/\s+/g, "_");
  return tr(norm, lang);
}
