"use client";

import React, { useState } from "react";
import { HelpCircle, ChevronDown, ChevronUp, Info } from "lucide-react";

interface ContextualWhyCardProps {
  title: string; // e.g. "Why was this test recommended?" or "Why is professional review recommended?"
  explanation: string;
  category?: "test" | "review" | "confidence" | "uncertainty" | "availability";
  className?: string;
}

export function ContextualWhyCard({
  title,
  explanation,
  category = "review",
  className = "",
}: ContextualWhyCardProps) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div className={`rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-900/60 overflow-hidden ${className}`}>
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="w-full p-3.5 flex items-center justify-between text-left hover:bg-slate-100/60 dark:hover:bg-slate-800/60 transition-colors"
      >
        <div className="flex items-center gap-2">
          <HelpCircle className="h-4 w-4 text-teal-600 dark:text-teal-400 shrink-0" />
          <span className="text-xs font-bold text-slate-800 dark:text-slate-200">
            {title}
          </span>
        </div>
        {isOpen ? <ChevronUp className="h-3.5 w-3.5 text-slate-400" /> : <ChevronDown className="h-3.5 w-3.5 text-slate-400" />}
      </button>

      {isOpen && (
        <div className="px-4 pb-4 pt-1 text-xs text-slate-600 dark:text-slate-400 leading-relaxed border-t border-slate-200/60 dark:border-slate-800/60">
          <p>{explanation}</p>
        </div>
      )}
    </div>
  );
}
