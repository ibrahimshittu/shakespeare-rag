"use client";

import { useState, useRef, useEffect } from "react";
import { WelcomeScreen } from "@/components/WelcomeScreen";
import { SearchForm } from "@/components/SearchForm";
import { useStreamingSearch } from "@/hooks/useStreamingSearch";
import { useQuestion } from "@/components/LayoutClient";
import ReactMarkdown from "react-markdown";
import { Loader2 } from "lucide-react";

export default function Home() {
  const [query, setQuery] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { setCurrentQuestion, setIsStreaming } = useQuestion();

  const { messages, loading, streamingAnswer, streamingStatus, handleSearch } =
    useStreamingSearch();

  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  useEffect(() => {
    // Only scroll to bottom when a message is completed, not during streaming
    if (!loading && messages.length > 0) {
      messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, loading]);

  const onSearchSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || loading) return;

    setCurrentQuestion(query);
    setIsStreaming(true);
    await handleSearch(query);
    setQuery("");
    setIsStreaming(false);
  };

  const lastMessage = messages.at(-1);
  const isCurrentlyStreaming = loading && lastMessage?.role === "user";

  // Welcome screen when no messages
  if (messages.length === 0) {
    return (
      <WelcomeScreen
        query={query}
        setQuery={setQuery}
        onSubmit={onSearchSubmit}
        loading={loading}
      />
    );
  }

  // Chat interface with results
  return (
    <div className="flex flex-col h-screen bg-background text-foreground">
      <main className="flex-grow">
        <div className="max-w-2xl mx-auto px-4 pt-8 overflow-y-auto pb-40 scrollbar-hide scroll-smooth">
          {lastMessage?.role === "assistant" && (
            <div className="pt-8">
              <ReactMarkdown className="prose prose-lg prose-invert max-w-none text-foreground mb-12">
                {lastMessage.answer}
              </ReactMarkdown>
              {lastMessage.sources && lastMessage.sources.length > 0 && (
                <div className="mt-12 pt-8 border-t border-border">
                  <h2 className="text-lg font-semibold text-primary mb-6 flex items-center gap-2">
                    Sources
                  </h2>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {lastMessage.sources.map((source, index) => (
                      <div
                        key={index}
                        className="p-4 bg-secondary rounded-lg border border-border"
                      >
                        <p className="font-medium text-primary">
                          {source.metadata.work_title || "Unknown Work"}
                        </p>
                        {source.metadata.act && source.metadata.scene && (
                          <p className="text-sm text-muted-foreground mt-1">
                            Act {source.metadata.act}, Scene{" "}
                            {source.metadata.scene}
                          </p>
                        )}
                        {source.metadata.work_type === "sonnet" && (
                          <p className="text-sm text-muted-foreground mt-1">
                            Sonnet
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
          {isCurrentlyStreaming && lastMessage && (
            <div className="pt-8">
              {streamingStatus && (
                <div className="flex items-center gap-2 text-muted-foreground mb-4">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span className="text-sm">{streamingStatus}</span>
                </div>
              )}
              {streamingAnswer && (
                <ReactMarkdown className="prose prose-lg prose-invert max-w-none text-foreground">
                  {streamingAnswer}
                </ReactMarkdown>
              )}
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
      </main>
      <footer className="fixed bottom-0 left-0 right-0 flex justify-center">
        <SearchForm
          query={query}
          setQuery={setQuery}
          onSubmit={onSearchSubmit}
          loading={loading}
          isSticky
        />
      </footer>
    </div>
  );
}
