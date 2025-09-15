from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime


class QueryRequest(BaseModel):
    question: str = Field(..., description="The question to ask about Shakespeare's works")
    k: int = Field(default=5, description="Number of relevant chunks to retrieve")
    filter: Optional[Dict[str, Any]] = Field(default=None, description="Optional filters for search")
    return_sources: bool = Field(default=True, description="Whether to return source citations")


class CharacterAnalysisRequest(BaseModel):
    character_name: str = Field(..., description="Name of the character to analyze")


class WorkComparisonRequest(BaseModel):
    work1: str = Field(..., description="First work to compare")
    work2: str = Field(..., description="Second work to compare")
    aspect: str = Field(default="themes", description="Aspect to compare (themes, characters, style, etc.)")


class QuoteSearchRequest(BaseModel):
    partial_quote: str = Field(..., description="Partial quote to search for")


class ThemeExplorationRequest(BaseModel):
    theme: str = Field(..., description="Theme to explore across works")


class SceneSummaryRequest(BaseModel):
    play: str = Field(..., description="Name of the play")
    act: int = Field(..., description="Act number")
    scene: int = Field(..., description="Scene number")


class SimilarWorksRequest(BaseModel):
    work_title: str = Field(..., description="Work to find similar works for")


class SourceDocument(BaseModel):
    content: str
    metadata: Dict[str, Any]
    score: Optional[float] = None


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: Optional[List[SourceDocument]] = None
    processing_time: Optional[float] = None


class ChatMessage(BaseModel):
    role: str = Field(..., description="Role of the message sender (user/assistant)")
    content: str = Field(..., description="Content of the message")
    timestamp: Optional[datetime] = Field(default_factory=datetime.now)


class ChatSession(BaseModel):
    session_id: str
    messages: List[ChatMessage]
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class WorkInfo(BaseModel):
    title: str
    type: str  # play, sonnet, poem
    description: Optional[str] = None
    metadata: Dict[str, Any] = {}


class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query")
    search_type: str = Field(default="semantic", description="Type of search: semantic, keyword, hybrid")
    filters: Optional[Dict[str, Any]] = None
    limit: int = Field(default=10, ge=1, le=50)


class SearchResult(BaseModel):
    chunk_id: str
    content: str
    metadata: Dict[str, Any]
    score: float
    highlight: Optional[str] = None


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
    total_results: int
    search_type: str


class SuggestedQuery(BaseModel):
    query: str
    category: str  # e.g., "character", "theme", "plot", "quote"
    description: str


class SuggestionsResponse(BaseModel):
    suggestions: List[SuggestedQuery]


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    status_code: int


class HealthCheckResponse(BaseModel):
    status: str
    vector_store_status: str
    total_chunks: int
    timestamp: datetime = Field(default_factory=datetime.now)