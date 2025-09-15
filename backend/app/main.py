from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from contextlib import asynccontextmanager
import time
import json
import asyncio
from typing import Dict, List, Optional, AsyncGenerator
from pydantic import BaseModel, Field
from app.core.config import settings
from app.core.rag_engine import ShakespeareRAGEngine


# schema for the API
class QueryRequest(BaseModel):
    """Request model for all Shakespeare queries"""

    question: str = Field(..., description="Any question about Shakespeare's works")


class QueryResponse(BaseModel):
    """Response model for any Shakespeare query"""

    question: str
    answer: str
    sources: Optional[List[Dict]]
    metadata: Dict
    processing_time: float


class HealthResponse(BaseModel):
    """Health response model"""

    status: str
    message: str
    capabilities: List[str]


class StreamChunk(BaseModel):
    """Individual chunk in a streaming response"""

    type: str  # "start", "content", "sources", "metadata", "end", "error"
    data: Dict
    timestamp: float


# Global instance
rag_engine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global rag_engine
    print("🎭 Initializing Shakespeare RAG Engine...")
    rag_engine = ShakespeareRAGEngine()
    print("✅ Shakespeare RAG Engine ready!")
    yield
    # Shutdown
    print("👋 Shutting down...")


app = FastAPI(
    title="Shakespeare Intelligence API",
    description="""
    An API for answering questions about Shakespeare's complete works.

    ## Features
    - Simple, direct question answering
    - Fast response times
    - Source citations from actual texts
    - Covers all 36 plays and 154 sonnets

    ## Example Questions
    - "Who is Hamlet?"
    - "What does 'To be or not to be' mean?"
    - "Compare madness in Hamlet and King Lear"
    - "What is the significance of the storm in King Lear?"
    - "Explain Lady Macbeth's character"
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_model=HealthResponse)
async def root():
    """Health check and capabilities endpoint"""
    return HealthResponse(
        status="ready",
        message="Shakespeare Intelligence API - Ask any question about Shakespeare's works",
        capabilities=[
            "Character Analysis",
            "Theme Exploration",
            "Quote Identification",
            "Plot Summaries",
            "Work Comparisons",
            "Literary Analysis",
            "Historical Context",
            "Complex Multi-Work Queries",
        ],
    )


@app.post("/api/ask", response_model=QueryResponse)
async def ask_shakespeare(request: QueryRequest):
    """
    The single, unified endpoint for all Shakespeare queries.
    """
    try:
        start_time = time.time()

        # Process the query with the simplified engine
        result = rag_engine.query(question=request.question, k=5)

        processing_time = time.time() - start_time

        return QueryResponse(
            question=result["question"],
            answer=result["answer"],
            sources=result.get("sources"),
            metadata=result.get("metadata", {}),
            processing_time=processing_time,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error processing your question: {str(e)}"
        )


@app.post("/api/ask/stream")
async def ask_shakespeare_stream(request: QueryRequest):
    """
    Streaming version of the Shakespeare query endpoint.
    Returns Server-Sent Events (SSE) stream with real-time response chunks.
    """

    async def generate_stream() -> AsyncGenerator[str, None]:
        try:
            start_time = time.time()

            # Send start event
            start_chunk = StreamChunk(
                type="start",
                data={"question": request.question, "status": "processing"},
                timestamp=time.time(),
            )
            yield f"data: {start_chunk.model_dump_json()}\n\n"

            # Process the query with streaming support
            async for chunk in rag_engine.query_stream(question=request.question, k=5):
                chunk_data = StreamChunk(
                    type=chunk["type"], data=chunk["data"], timestamp=time.time()
                )
                yield f"data: {chunk_data.model_dump_json()}\n\n"

            # Send completion event
            processing_time = time.time() - start_time
            end_chunk = StreamChunk(
                type="end",
                data={"status": "completed", "processing_time": processing_time},
                timestamp=time.time(),
            )
            yield f"data: {end_chunk.model_dump_json()}\n\n"

        except Exception as e:
            # Send error event
            error_chunk = StreamChunk(
                type="error",
                data={"error": str(e), "status": "failed"},
                timestamp=time.time(),
            )
            yield f"data: {error_chunk.model_dump_json()}\n\n"

    return StreamingResponse(
        generate_stream(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
        },
    )


@app.get("/api/examples")
async def get_example_questions():
    """Get example questions to demonstrate capabilities"""
    return {
        "character_analysis": [
            "How does Hamlet's character evolve throughout the play?",
            "Compare Iago and Edmund as villains",
            "What makes Falstaff such a memorable character?",
        ],
        "theme_exploration": [
            "How is the theme of power explored in Macbeth and Julius Caesar?",
            "Trace the theme of appearance vs reality across Shakespeare's works",
            "How does Shakespeare portray love in his comedies vs tragedies?",
        ],
        "literary_analysis": [
            "Analyze Shakespeare's use of soliloquies in Hamlet",
            "How does Shakespeare use imagery of darkness in Macbeth?",
            "Explain the role of the supernatural in Shakespeare's plays",
        ],
        "complex_queries": [
            "What are the parallels between the father-child relationships in King Lear and The Tempest?",
            "How does Shakespeare's treatment of gender roles differ between his comedies and tragedies?",
            "Analyze how Shakespeare uses madness as a dramatic device across multiple plays",
        ],
        "quote_context": [
            "What is the full context and meaning of 'To be or not to be'?",
            "Find the origin and significance of 'All the world's a stage'",
            "Explain 'The fault, dear Brutus, is not in our stars' in context",
        ],
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app", host=settings.host, port=settings.port, reload=settings.reload
    )
