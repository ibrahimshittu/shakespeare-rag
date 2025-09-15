from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import time
import json
import uuid
from typing import Dict, List
import asyncio

from app.core.config import settings
from app.core.rag_engine import ShakespeareRAGEngine
from app.models.schemas import (
    QueryRequest, QueryResponse,
    CharacterAnalysisRequest, WorkComparisonRequest,
    QuoteSearchRequest, ThemeExplorationRequest,
    SceneSummaryRequest, SimilarWorksRequest,
    SearchRequest, SearchResponse, SearchResult,
    SuggestionsResponse, SuggestedQuery,
    HealthCheckResponse, ErrorResponse,
    ChatMessage, ChatSession
)


# Global instances
rag_engine = None
active_sessions: Dict[str, ChatSession] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global rag_engine
    print("Initializing Shakespeare RAG Engine...")
    rag_engine = ShakespeareRAGEngine()
    print("RAG Engine initialized successfully!")
    yield
    # Shutdown
    print("Shutting down...")


app = FastAPI(
    title="Shakespeare RAG API",
    description="AI-powered Q&A system for Shakespeare's complete works",
    version="1.0.0",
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


@app.get("/", response_model=Dict)
async def root():
    return {
        "message": "Welcome to the Shakespeare RAG API",
        "documentation": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    try:
        stats = rag_engine.vector_store.get_collection_stats()
        return HealthCheckResponse(
            status="healthy",
            vector_store_status="connected",
            total_chunks=stats['total_chunks']
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/query", response_model=QueryResponse)
async def query_shakespeare(request: QueryRequest):
    """Main endpoint for querying Shakespeare's works"""
    try:
        start_time = time.time()
        
        result = rag_engine.query(
            question=request.question,
            k=request.k,
            filter_dict=request.filter,
            return_sources=request.return_sources
        )
        
        processing_time = time.time() - start_time
        
        return QueryResponse(
            question=result['question'],
            answer=result['answer'],
            sources=result.get('sources'),
            processing_time=processing_time
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze/character", response_model=QueryResponse)
async def analyze_character(request: CharacterAnalysisRequest):
    """Analyze a specific character across Shakespeare's works"""
    try:
        result = rag_engine.analyze_character(request.character_name)
        return QueryResponse(
            question=f"Analysis of {request.character_name}",
            answer=result['answer'],
            sources=result.get('sources')
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/compare/works", response_model=QueryResponse)
async def compare_works(request: WorkComparisonRequest):
    """Compare two Shakespeare works"""
    try:
        result = rag_engine.compare_works(request.work1, request.work2, request.aspect)
        return QueryResponse(
            question=f"Comparison of {request.work1} and {request.work2}",
            answer=result['answer'],
            sources=result.get('sources')
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/search/quote", response_model=QueryResponse)
async def search_quote(request: QuoteSearchRequest):
    """Find the source and context of a quote"""
    try:
        result = rag_engine.find_quote(request.partial_quote)
        return QueryResponse(
            question=f"Finding quote: '{request.partial_quote}'",
            answer=result['answer'],
            sources=result.get('sources')
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/explore/theme", response_model=QueryResponse)
async def explore_theme(request: ThemeExplorationRequest):
    """Explore a theme across Shakespeare's works"""
    try:
        result = rag_engine.explore_theme(request.theme)
        return QueryResponse(
            question=f"Exploring theme: {request.theme}",
            answer=result['answer'],
            sources=result.get('sources')
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/scene/summary", response_model=QueryResponse)
async def get_scene_summary(request: SceneSummaryRequest):
    """Get a summary of a specific scene"""
    try:
        result = rag_engine.get_scene_summary(request.play, request.act, request.scene)
        return QueryResponse(
            question=f"Summary of {request.play}, Act {request.act}, Scene {request.scene}",
            answer=result['answer'],
            sources=result.get('sources')
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/similar/works", response_model=QueryResponse)
async def suggest_similar_works(request: SimilarWorksRequest):
    """Suggest similar works based on themes and style"""
    try:
        result = rag_engine.suggest_similar_works(request.work_title)
        return QueryResponse(
            question=f"Works similar to {request.work_title}",
            answer=result['answer'],
            sources=result.get('sources')
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/search", response_model=SearchResponse)
async def search_content(request: SearchRequest):
    """Search Shakespeare's works with various search types"""
    try:
        results = rag_engine.vector_store.search(
            query=request.query,
            k=request.limit,
            filter_dict=request.filters
        )
        
        search_results = [
            SearchResult(
                chunk_id=r['chunk_id'],
                content=r['content'],
                metadata=r['metadata'],
                score=r['score']
            )
            for r in results
        ]
        
        return SearchResponse(
            query=request.query,
            results=search_results,
            total_results=len(search_results),
            search_type=request.search_type
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/suggestions", response_model=SuggestionsResponse)
async def get_suggestions():
    """Get suggested queries for exploring Shakespeare's works"""
    suggestions = [
        SuggestedQuery(
            query="What is the significance of the 'To be or not to be' soliloquy?",
            category="quote",
            description="Explore Hamlet's famous contemplation on existence"
        ),
        SuggestedQuery(
            query="Compare the themes of ambition in Macbeth and Julius Caesar",
            category="theme",
            description="Analyze how ambition drives tragedy in both plays"
        ),
        SuggestedQuery(
            query="Analyze the character development of Lady Macbeth",
            category="character",
            description="Trace Lady Macbeth's psychological journey"
        ),
        SuggestedQuery(
            query="What role does the fool play in King Lear?",
            category="character",
            description="Understand the Fool's wisdom and commentary"
        ),
        SuggestedQuery(
            query="Explore the theme of appearance vs reality in Shakespeare's works",
            category="theme",
            description="Discover how Shakespeare uses deception and disguise"
        ),
        SuggestedQuery(
            query="What are the sources of comedy in A Midsummer Night's Dream?",
            category="plot",
            description="Understand Shakespeare's comedic techniques"
        ),
        SuggestedQuery(
            query="Compare Romeo and Juliet with the love story in A Midsummer Night's Dream",
            category="theme",
            description="Contrast tragic and comic approaches to love"
        ),
        SuggestedQuery(
            query="Find the origin of 'All the world's a stage'",
            category="quote",
            description="Locate and analyze this famous metaphor"
        )
    ]
    
    return SuggestionsResponse(suggestions=suggestions)


@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """WebSocket endpoint for real-time chat"""
    await websocket.accept()
    session_id = str(uuid.uuid4())
    
    # Create new session
    session = ChatSession(
        session_id=session_id,
        messages=[]
    )
    active_sessions[session_id] = session
    
    try:
        await websocket.send_json({
            "type": "session_start",
            "session_id": session_id
        })
        
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            
            if data.get("type") == "query":
                question = data.get("question", "")
                
                # Add user message to session
                user_message = ChatMessage(role="user", content=question)
                session.messages.append(user_message)
                
                # Send typing indicator
                await websocket.send_json({
                    "type": "typing",
                    "message": "Thinking..."
                })
                
                # Process query
                try:
                    result = rag_engine.query(
                        question=question,
                        k=5,
                        return_sources=True
                    )
                    
                    # Add assistant message to session
                    assistant_message = ChatMessage(
                        role="assistant",
                        content=result['answer']
                    )
                    session.messages.append(assistant_message)
                    
                    # Send response
                    await websocket.send_json({
                        "type": "response",
                        "answer": result['answer'],
                        "sources": [
                            {
                                "content": s['content'][:200] + "...",
                                "metadata": s['metadata']
                            }
                            for s in result.get('sources', [])[:3]
                        ]
                    })
                    
                except Exception as e:
                    await websocket.send_json({
                        "type": "error",
                        "message": str(e)
                    })
                    
    except WebSocketDisconnect:
        # Clean up session
        if session_id in active_sessions:
            del active_sessions[session_id]
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })
        await websocket.close()


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    """Get chat session history"""
    if session_id not in active_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = active_sessions[session_id]
    return {
        "session_id": session.session_id,
        "messages": [
            {"role": msg.role, "content": msg.content, "timestamp": msg.timestamp}
            for msg in session.messages
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload
    )