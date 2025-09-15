"use client";

import React, { useRef, useCallback } from "react";
import { ArrowRight, Loader2 } from "lucide-react";

interface SearchFormProps {
  query: string;
  setQuery: (query: string) => void;
  onSubmit: (e: React.FormEvent) => void;
  loading: boolean;
  isSticky?: boolean;
}

export const SearchForm: React.FC<SearchFormProps> = ({
  query,
  setQuery,
  onSubmit,
  loading,
  isSticky = false,
}) => {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        onSubmit(e as any);
      }
    },
    [onSubmit]
  );

  return (
    <div className={`w-full max-w-3xl ${isSticky ? "px-0 md:px-2" : "px-4"}`}>
      <div
        className={`w-full ${
          isSticky ? "py-4 bg-background/80 backdrop-blur-sm" : ""
        }`}
      >
        <form onSubmit={onSubmit} className="w-full">
          <div className="relative bg-secondary rounded-2xl p-4 border border-border focus-within:border-ring/50 transition-colors">
            <textarea
              rows={isSticky ? 2 : 3}
              ref={textareaRef}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask anything about Shakespeare"
              className="w-full bg-transparent text-md font-light placeholder:text-muted-foreground focus:outline-none resize-none pr-0 md:pr-20"
            />
            <div className="absolute right-4 bottom-4 flex items-center gap-2">
              <button
                type="submit"
                disabled={loading || !query.trim()}
                className="p-2.5 bg-cyan-500 hover:bg-cyan-600 rounded-xl text-white disabled:opacity-50 transition-colors"
              >
                {loading ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <ArrowRight className="w-5 h-5" />
                )}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};
