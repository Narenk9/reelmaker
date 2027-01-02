"use client";

import type { ReactNode } from "react";
import { useFormStatus } from "react-dom";

/** A form's main button. It can't be pressed again while the form is being sent. */
export function SubmitButton({ children }: { children: ReactNode }) {
  const { pending } = useFormStatus();
  return (
    <button disabled={pending} className="btn-main w-full">
      {children}
    </button>
  );
}
