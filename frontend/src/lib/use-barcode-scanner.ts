"use client";

import { useEffect, useRef } from "react";

/**
 * HID keyboard-wedge barcode scanner hook (<50ms inter-keystroke threshold).
 * Captures barcode scans on inventory, POS, and purchasing screens without stealing focus from regular typing.
 */
export function useBarcodeScanner(
  onScan: (barcode: string) => void,
  enabled: boolean = true
): void {
  const bufferRef = useRef<string>("");
  const lastTimeRef = useRef<number>(0);

  useEffect(() => {
    if (!enabled) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      const now = performance.now();
      const delta = now - lastTimeRef.current;
      lastTimeRef.current = now;

      if (e.key === "Enter") {
        if (bufferRef.current.length >= 4 && delta < 80) {
          e.preventDefault();
          const code = bufferRef.current;
          bufferRef.current = "";
          onScan(code);
          return;
        }
        bufferRef.current = "";
        return;
      }

      if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
        if (delta > 50) {
          bufferRef.current = e.key;
        } else {
          bufferRef.current += e.key;
        }
      }
    };

    window.addEventListener("keydown", handleKeyDown, { capture: true });
    return () => window.removeEventListener("keydown", handleKeyDown, { capture: true });
  }, [onScan, enabled]);
}
