# Shakespeare RAG System

An AI-powered question-answering system for exploring Shakespeare's complete works, built with a Retrieval Augmented Generation (RAG) architecture.

## 🎭 Features

- **Complete Shakespeare Corpus**: All 37 plays, 154 sonnets, and 2 long poems
- **Intelligent Q&A**: Ask complex questions about characters, themes, plots, and quotes
- **Source Citations**: Every answer includes references to specific acts, scenes, and works
- **Interactive UI**: Visual query builder with suggested questions and filters
- **Real-time Chat**: WebSocket-powered streaming responses
- **Advanced Analysis**: Character analysis, work comparisons, theme exploration

## 🏗️ Architecture

### Backend (FastAPI + Python)
- **RAG Engine**: LangChain orchestration with OpenAI embeddings
- **Vector Database**: ChromaDB for semantic search
- **Text Processing**: Smart chunking preserving dramatic context
- **Caching**: Redis for performance optimization
- **API**: RESTful endpoints + WebSocket for real-time chat

### Frontend (Next.js + TypeScript)
- **Modern UI**: Tailwind CSS + Shadcn/ui components
- **Interactive Features**: Query suggestions, filters, visual responses
- **Real-time Updates**: WebSocket integration for streaming

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- OpenAI API Key
- 8GB+ RAM recommended
- Node.js 18+ (for local development)
- Python 3+ (for local development)

### Option 1: Docker (Recommended)

1. Clone the repository:
```bash
git clone https://github.com/yourusername/shakespeare-rag.git
cd shakespeare-rag
```

2. Create `.env` file in the root directory:
```env
OPENAI_API_KEY=your_openai_api_key_here
```

3. Start the application:
```bash
docker-compose up --build
```

4. Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

### Option 2: Local Development

#### Backend Setup

1. Navigate to backend directory:
```bash
cd backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create `.env` file and add your OpenAI API key:
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key from https://platform.openai.com/api-keys
# The line should look like: OPENAI_API_KEY=sk-...
```

**Note:** You need an OpenAI API key to run this system. Get one at https://platform.openai.com/api-keys

5. Download Shakespeare data:
```bash
cd scripts
python download_shakespeare.py
```

6. Ingest data into vector store:
```bash
python ingest_data.py
```

7. Start the backend:
```bash
cd ..
uvicorn app.main:app --reload
```

#### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

4. Open http://localhost:3000

## 📖 Usage Examples

### Sample Questions

- "What is the significance of the 'To be or not to be' soliloquy?"
- "Compare the themes of ambition in Macbeth and Julius Caesar"
- "Analyze Lady Macbeth's character development"
- "Find all mentions of 'star-crossed lovers'"
- "Explain the role of the fool in King Lear"
- "What are the sources of comedy in A Midsummer Night's Dream?"

### API Endpoints

#### Main Query Endpoint
```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is Hamlet about?", "k": 5}'
```

#### Character Analysis
```bash
curl -X POST http://localhost:8000/api/analyze/character \
  -H "Content-Type: application/json" \
  -d '{"character_name": "Hamlet"}'
```

#### Compare Works
```bash
curl -X POST http://localhost:8000/api/compare/works \
  -H "Content-Type: application/json" \
  -d '{"work1": "Hamlet", "work2": "Macbeth", "aspect": "themes"}'
```

## 🎯 Design Decisions & Tradeoffs

### 1. Chunking Strategy
**Decision**: Chunk by scenes for plays, individual sonnets as single chunks
**Rationale**: Preserves dramatic context and character interactions
**Tradeoff**: Larger chunks = more context but fewer results

### 2. Vector Database Choice
**Decision**: ChromaDB for simplicity
**Rationale**: Easy setup, good performance for this scale
**Alternative**: Qdrant/Pinecone for production scale

### 3. Embedding Model
**Decision**: OpenAI text-embedding-3-small
**Rationale**: Best quality-to-cost ratio
**Alternative**: Sentence-transformers for open-source

### 4. Frontend Framework
**Decision**: Next.js with App Router
**Rationale**: SSR, performance, modern React patterns
**Tradeoff**: More complex than simple React SPA

### 5. Streaming Responses
**Decision**: WebSocket for real-time chat
**Rationale**: Better UX for long responses
**Tradeoff**: Added complexity vs simple REST

## 📊 Performance Considerations

- **Caching**: Redis caches frequent queries
- **Batch Processing**: Embeddings processed in batches
- **Lazy Loading**: Frontend components load on demand
- **Index Optimization**: Vector indices optimized for cosine similarity

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest tests/
```

### Frontend Tests
```bash
cd frontend
npm test
```

## 📁 Project Structure

```
shakespeare-rag/
├── backend/
│   ├── app/
│   │   ├── api/          # API routes
│   │   ├── core/         # Core logic (RAG engine)
│   │   ├── services/     # Services (vector store, text processing)
│   │   └── models/       # Pydantic schemas
│   ├── data/             # Data storage
│   ├── scripts/          # Data ingestion scripts
│   └── tests/            # Backend tests
├── frontend/
│   ├── src/
│   │   ├── app/          # Next.js app router
│   │   ├── components/   # React components
│   │   ├── lib/          # Utilities and API client
│   │   └── types/        # TypeScript types
│   └── public/           # Static assets
└── docker-compose.yml    # Docker orchestration
```

## 🔒 Security Considerations

- API key management via environment variables
- Input sanitization for all queries
- Rate limiting on API endpoints
- CORS configuration for frontend
- No sensitive data in logs

## 🚧 Known Limitations

1. **API Rate Limits**: OpenAI API has rate limits
2. **Context Window**: Limited by LLM context size
3. **Old English**: Some archaic language may affect search
4. **Performance**: Initial data ingestion takes ~10-15 minutes

## 🔧 Troubleshooting

### Module Import Errors
If you see "Cannot import 'setuptools.build_meta'":
```bash
pip install --upgrade setuptools wheel
pip install --upgrade pip
```

### OpenAI API Key Issues
- Ensure your API key is correctly set in `.env`
- Check you have sufficient credits in your OpenAI account
- The system uses `text-embedding-3-small` model by default

## 🔮 Future Enhancements

- [ ] Support for multiple embedding models
- [ ] Advanced filtering (by year, genre, character)
- [ ] Export functionality for research
- [ ] Collaborative annotations
- [ ] Mobile app version
- [ ] Offline mode with local models

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

MIT License - See LICENSE file for details

## 🙏 Acknowledgments

- Shakespeare texts from MIT Shakespeare project
- Built with FastAPI, LangChain, Next.js, and OpenAI
- UI components from Shadcn/ui

## 📞 Support

For issues or questions, please open a GitHub issue or contact [your-email]

---

Built with ❤️ for Shakespeare enthusiasts and AI explorers
