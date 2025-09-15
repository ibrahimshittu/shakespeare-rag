/**
 * Environment configuration for the Shakespeare RAG frontend
 */

// API Configuration
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

// App Configuration
export const NODE_ENV = process.env.NODE_ENV || "development";

// API Endpoints
export const API_ENDPOINTS = {
  ASK: `${API_BASE_URL}/api/ask`,
  ASK_STREAM: `${API_BASE_URL}/api/ask/stream`,
} as const;

export default {
  API_BASE_URL,
  NODE_ENV,
  API_ENDPOINTS,
};
