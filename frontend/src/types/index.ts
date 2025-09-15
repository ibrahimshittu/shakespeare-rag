export interface Source {
  content: string;
  metadata: {
    work_type?: string;
    scene?: number;
    location?: string;
    characters?: string;
    work_title?: string;
    act?: number;
  };
  score: number;
}

export interface StreamChunk {
  type: string; // "start", "content", "sources", "metadata", "end", "error", "status"
  data: any;
  timestamp: number;
}

export interface ApiResponse {
  question: string;
  answer: string;
  sources: Source[];
  metadata: {
    works_referenced: string[];
    total_sources_found: number;
  };
  processing_time: number;
}

export interface Message {
  role: "user" | "assistant";
  question: string;
  answer?: string;
  sources?: Source[];
  isStreaming?: boolean;
}
