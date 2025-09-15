"use client";

import React from "react";
import { SearchForm } from "./SearchForm";

interface WelcomeScreenProps {
  query: string;
  setQuery: (query: string) => void;
  onSubmit: (e: React.FormEvent) => void;
  loading: boolean;
}

export const WelcomeScreen: React.FC<WelcomeScreenProps> = ({
  query,
  setQuery,
  onSubmit,
  loading,
}) => {
  return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-background text-foreground scroll-smooth">
      <div className="w-full max-w-3xl px-4 flex flex-col items-center">
        <h1 className="text-4xl font-medium text-center text-primary mb-2">
          Ask Shakespeare
        </h1>
        <p className="text-lg text-center text-muted-foreground mb-12 max-w-2xl">
          Get answers, find sources, and delve deeper into Shakespeare's
          timeless masterpieces.
        </p>
        <SearchForm
          query={query}
          setQuery={setQuery}
          onSubmit={onSubmit}
          loading={loading}
        />
      </div>
    </div>
  );
};
