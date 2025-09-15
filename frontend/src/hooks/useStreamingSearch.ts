"use client";

import { useState, useCallback, useRef } from "react";
import { Message, StreamChunk, Source } from "@/types";
import { API_ENDPOINTS } from "@/config/env";

export const useStreamingSearch = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [streamingAnswer, setStreamingAnswer] = useState("");
  const [streamingSources, setStreamingSources] = useState<Source[]>([]);
  const [streamingStatus, setStreamingStatus] = useState("");

  // Use refs to capture the latest values for the final answer
  const currentAnswerRef = useRef("");
  const currentSourcesRef = useRef<Source[]>([]);

  const handleSearch = useCallback(
    async (query: string) => {
      if (!query.trim() || loading) return;

      const newMessages: Message[] = [
        ...messages,
        { role: "user", question: query },
      ];
      setMessages(newMessages);
      setLoading(true);

      // Reset streaming state
      setStreamingAnswer("");
      setStreamingSources([]);
      setStreamingStatus("");
      currentAnswerRef.current = "";
      currentSourcesRef.current = [];

      try {
        const res = await fetch(API_ENDPOINTS.ASK_STREAM, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question: query }),
        });

        if (!res.ok) throw new Error("Failed to fetch");

        const reader = res.body?.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        if (!reader) throw new Error("No reader available");

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n");
          buffer = lines.pop() || "";

          for (const line of lines) {
            if (line.startsWith("data: ")) {
              try {
                const chunk: StreamChunk = JSON.parse(line.slice(6));

                switch (chunk.type) {
                  case "start":
                    setStreamingStatus("Starting search...");
                    break;
                  case "status":
                    setStreamingStatus(chunk.data.message || "");
                    break;
                  case "sources":
                    const sources = chunk.data.sources || [];
                    setStreamingSources(sources);
                    currentSourcesRef.current = sources;
                    setStreamingStatus("Generating answer...");
                    break;
                  case "content":
                    const accumulated = chunk.data.accumulated || "";
                    setStreamingAnswer(accumulated);
                    currentAnswerRef.current = accumulated;
                    break;
                  case "metadata":
                    // Store final metadata but don't finalize yet
                    break;
                  case "end":
                    // Finalize the streaming response - use refs for latest values
                    const finalAnswer =
                      currentAnswerRef.current || chunk.data.final_answer || "";
                    const finalSources = currentSourcesRef.current;

                    setMessages([
                      ...newMessages,
                      {
                        role: "assistant",
                        question: query,
                        answer: finalAnswer,
                        sources: finalSources,
                      },
                    ]);
                    setLoading(false);
                    // Clear streaming state after a small delay to ensure smooth transition
                    setTimeout(() => {
                      setStreamingStatus("");
                      setStreamingAnswer("");
                      setStreamingSources([]);
                      currentAnswerRef.current = "";
                      currentSourcesRef.current = [];
                    }, 100);
                    break;
                  case "error":
                    throw new Error(chunk.data.error || "Stream error");
                }
              } catch (parseError) {
                console.error("Error parsing chunk:", parseError);
              }
            }
          }
        }
      } catch (error) {
        console.error("Error:", error);
        setMessages([
          ...newMessages,
          {
            role: "assistant",
            question: query,
            answer: "Sorry, I encountered an error. Please try again.",
          },
        ]);
        setLoading(false);
        setStreamingStatus("");
      }
    },
    [messages, loading, streamingAnswer, streamingSources]
  );

  return {
    messages,
    loading,
    streamingAnswer,
    streamingSources,
    streamingStatus,
    handleSearch,
  };
};
