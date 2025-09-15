from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import time
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from app.core.config import settings
from app.core.rag_engine import ShakespeareRAGEngine


# Simplified schema for the unified API
class QueryRequest(BaseModel):
    """Single request model for all Shakespeare queries"""

    question: str = Field(..., description="Any question about Shakespeare's works")


class QueryResponse(BaseModel):
    """Comprehensive response for any Shakespeare query"""

    question: str
    answer: str
    sources: Optional[List[Dict]]
    metadata: Dict
    processing_time: float


class HealthResponse(BaseModel):
    status: str
    message: str
    capabilities: List[str]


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
        result = rag_engine.query(question=request.question, k=5, return_sources=True)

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
