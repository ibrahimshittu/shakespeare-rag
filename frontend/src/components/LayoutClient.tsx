"use client";

import React, { createContext, useContext, useState, ReactNode } from "react";
import { Drama, FileText } from "lucide-react";
import Link from "next/link";

interface QuestionContextType {
  currentQuestion: string;
  setCurrentQuestion: (question: string) => void;
  isStreaming: boolean;
  setIsStreaming: (streaming: boolean) => void;
}

const QuestionContext = createContext<QuestionContextType | undefined>(
  undefined
);

export const useQuestion = () => {
  const context = useContext(QuestionContext);
  if (!context) {
    throw new Error("useQuestion must be used within QuestionProvider");
  }
  return context;
};

interface LayoutClientProps {
  children: ReactNode;
}

export const LayoutClient: React.FC<LayoutClientProps> = ({ children }) => {
  const [currentQuestion, setCurrentQuestion] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);

  return (
    <QuestionContext.Provider
      value={{
        currentQuestion,
        setCurrentQuestion,
        isStreaming,
        setIsStreaming,
      }}
    >
      <div className="min-h-screen bg-background">
        {/* Logo Header */}
        <header className="fixed top-4 left-4 md:top-8 md:left-8 z-[70]">
          <Link
            href="/"
            className="flex items-center gap-3 bg-background px-3 py-2 rounded-lg"
          >
            <Drama className="w-8 h-8 text-primary" />
            <span className="text-lg md:text-xl font-medium text-primary">
              Ask Shakespeare
            </span>
          </Link>
        </header>

        {/* Question Header - Only show when there's a current question */}
        {currentQuestion && (
          <div className="fixed top-0 left-0 right-0 bg-background  md:pt-8 z-[60]">
            <div className="max-w-2xl mx-auto px-4 py-6 border-b border-border">
              <div className="flex items-center gap-4 pt-16 md:pt-0">
                <span className="p-2 bg-secondary rounded-full">
                  <FileText className="w-5 h-5 text-primary" />
                </span>
                <h1 className="text-xl md:text-2xl font-semibold text-primary">
                  {currentQuestion || "Ask Shakespeare"}
                </h1>
              </div>
            </div>
          </div>
        )}

        {/* Main Content */}
        <main className={currentQuestion ? "pt-32 md:pt-24" : ""}>
          {children}
        </main>
      </div>
    </QuestionContext.Provider>
  );
};
