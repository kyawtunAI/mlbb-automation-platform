"use client";

/**
 * Toast.tsx
 * ---------
 * A small message that slides up at the bottom, then disappears. Use it for
 * "Deleted 3 screenshots" or error messages — a cool replacement for alert().
 */

import { useEffect } from "react";

export type ToastKind = "success" | "error";

export default function Toast({
  message,
  kind = "success",
  onDone,
}: {
  message: string | null;
  kind?: ToastKind;
  onDone: () => void;
}) {
  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(onDone, 3000);
    return () => clearTimeout(timer);
  }, [message, onDone]);

  if (!message) return null;
  const color = kind === "error" ? "bg-red-600" : "bg-gray-900";
  return (
    <div className="fixed bottom-6 left-1/2 z-50 -translate-x-1/2">
      <div className={`rounded-full ${color} px-5 py-2.5 text-sm font-medium text-white shadow-lg`}>
        {message}
      </div>
    </div>
  );
}
