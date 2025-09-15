from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import time
import uuid
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.rag_engine import ShakespeareRAGEngine


# Simplified schema for the unified API
class UnifiedQueryRequest(BaseModel):
    """Single request model for all Shakespeare queries"""
    question: str = Field(..., description="Any question about Shakespeare's works")
    advanced_options: Optional[Dict] = Field(
        default=None,
        description="Optional: {'max_sources': 10, 'include_analysis': true}"
    )


class UnifiedQueryResponse(BaseModel):
    """Comprehensive response for any Shakespeare query"""
    question: str
    answer: str
    sources: Optional[List[Dict]]
    metadata: Dict
    follow_up_questions: Optional[List[str]]
    processing_time: float


class HealthResponse(BaseModel):
    status: str
    message: str
    capabilities: List[str]


# Global instance
rag_engine = None
active_sessions: Dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global rag_engine
    print("🎭 Initializing Enhanced Shakespeare RAG Engine...")
    rag_engine = ShakespeareRAGEngine()
    print("✅ Shakespeare RAG Engine ready!")
    yield
    # Shutdown
    print("👋 Shutting down...")


app = FastAPI(
    title="Shakespeare Intelligence API",
    description="""
    A single, powerful API endpoint that can answer ANY complex question about Shakespeare's complete works.

    ## Capabilities
    - Character analysis across multiple plays
    - Theme exploration and comparison
    - Quote identification and context
    - Plot summaries and scene analysis
    - Literary device analysis
    - Historical context
    - Work comparisons
    - Philosophical discussions

    ## Example Questions
    - "Compare how madness is portrayed in Hamlet and King Lear"
    - "What is the significance of the storm in King Lear and The Tempest?"
    - "Analyze the development of Lady Macbeth's character throughout the play"
    - "Find all references to 'nothing' in King Lear and explain their significance"
    - "How does Shakespeare use comedy in his tragedies?"
    """,
    version="2.0.0",
    lifespan=lifespan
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
            "Complex Multi-Work Queries"
        ]
    )


@app.post("/api/ask", response_model=UnifiedQueryResponse)
async def ask_shakespeare(request: UnifiedQueryRequest):
    """
    The single, unified endpoint for all Shakespeare queries.

    This endpoint intelligently handles any type of question about Shakespeare's works:
    - Simple factual queries
    - Complex analytical questions
    - Comparative analysis across multiple works
    - Thematic explorations
    - Character studies
    - And much more...

    The system automatically:
    1. Classifies your question
    2. Determines optimal search strategy
    3. Retrieves relevant context
    4. Generates comprehensive, cited answers
    5. Suggests follow-up questions
    """
    try:
        start_time = time.time()

        # Extract advanced options
        options = request.advanced_options or {}
        max_sources = options.get("max_sources", None)
        include_analysis = options.get("include_analysis", True)

        # Process the query with the enhanced engine
        result = rag_engine.process_complex_query(
            question=request.question,
            override_k=max_sources,
            return_sources=True,
            include_analysis=include_analysis
        )

        # Generate follow-up questions
        follow_ups = rag_engine.suggest_follow_up_questions(
            request.question,
            result["answer"]
        )

        processing_time = time.time() - start_time

        return UnifiedQueryResponse(
            question=result["question"],
            answer=result["answer"],
            sources=result.get("sources"),
            metadata=result.get("metadata", {}),
            follow_up_questions=follow_ups,
            processing_time=processing_time
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing your question: {str(e)}"
        )


@app.get("/api/examples")
async def get_example_questions():
    """Get example questions to demonstrate capabilities"""
    return {
        "character_analysis": [
            "How does Hamlet's character evolve throughout the play?",
            "Compare Iago and Edmund as villains",
            "What makes Falstaff such a memorable character?"
        ],
        "theme_exploration": [
            "How is the theme of power explored in Macbeth and Julius Caesar?",
            "Trace the theme of appearance vs reality across Shakespeare's works",
            "How does Shakespeare portray love in his comedies vs tragedies?"
        ],
        "literary_analysis": [
            "Analyze Shakespeare's use of soliloquies in Hamlet",
            "How does Shakespeare use imagery of darkness in Macbeth?",
            "Explain the role of the supernatural in Shakespeare's plays"
        ],
        "complex_queries": [
            "What are the parallels between the father-child relationships in King Lear and The Tempest?",
            "How does Shakespeare's treatment of gender roles differ between his comedies and tragedies?",
            "Analyze how Shakespeare uses madness as a dramatic device across multiple plays"
        ],
        "quote_context": [
            "What is the full context and meaning of 'To be or not to be'?",
            "Find the origin and significance of 'All the world's a stage'",
            "Explain 'The fault, dear Brutus, is not in our stars' in context"
        ]
    }


@app.websocket("/ws/shakespeare")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time Shakespeare conversations"""
    await websocket.accept()
    session_id = str(uuid.uuid4())
    active_sessions[session_id] = []

    try:
        await websocket.send_json({
            "type": "welcome",
            "message": "Connected to Shakespeare Intelligence. Ask any question!",
            "session_id": session_id
        })

        while True:
            data = await websocket.receive_json()

            if data.get("type") == "question":
                question = data.get("question", "")

                # Send thinking indicator
                await websocket.send_json({
                    "type": "thinking",
                    "message": "Searching through Shakespeare's works..."
                })

                try:
                    # Process query
                    result = rag_engine.process_complex_query(
                        question=question,
                        return_sources=True,
                        include_analysis=False  # Lighter for real-time
                    )

                    # Store in session
                    active_sessions[session_id].append({
                        "question": question,
                        "answer": result["answer"]
                    })

                    # Send response
                    await websocket.send_json({
                        "type": "answer",
                        "answer": result["answer"],
                        "sources": result.get("sources", [])[:3],  # Top 3 sources
                        "follow_up_questions": rag_engine.suggest_follow_up_questions(
                            question, result["answer"]
                        )
                    })

                except Exception as e:
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Error: {str(e)}"
                    })

    except WebSocketDisconnect:
        if session_id in active_sessions:
            del active_sessions[session_id]
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })
        await websocket.close()


@app.get("/api/stats")
async def get_stats():
    """Get system statistics"""
    try:
        stats = rag_engine.vector_store.get_collection_stats()
        return {
            "status": "operational",
            "total_chunks": stats["total_chunks"],
            "active_sessions": len(active_sessions),
            "capabilities": {
                "plays": 36,
                "sonnets": 154,
                "total_works": 37
            }
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload
    )