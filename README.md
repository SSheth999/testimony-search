# Testimony Search

A comprehensive AI-powered research platform for searching and analyzing U.S. congressional hearing testimony. This platform provides access to 237,000+ testimony chunks from 500+ congressional hearings sourced from the GovInfo API, enabling researchers, journalists, and policy analysts to find, analyze, and understand what was said in congressional hearings.

## Features

- **Semantic Search**: Advanced semantic search across all testimony using embeddings
- **Speaker Analysis**: Find and compare testimony from specific speakers
- **Timeline Analysis**: Track how discussions evolved over time
- **Legislation Tracking**: Extract and track legislation mentioned in hearings
- **Quote Extraction**: Find quotable excerpts with proper citations
- **Fact Checking**: Verify claims against actual testimony
- **Conversation History**: Multi-turn conversations with context awareness
- **Modern UI**: Clean, responsive React frontend with streaming responses

## Architecture

### Backend
- **Framework**: FastAPI (Python)
- **AI Model**: Google Gemini 3 Flash Preview
- **Vector Database**: Pinecone
- **Database**: PostgreSQL (Supabase)
- **Tool System**: MCP (Model Context Protocol) for agent-tool communication
- **Embeddings**: HuggingFace transformers

### Frontend
- **Framework**: React
- **Styling**: CSS3
- **API Communication**: Server-Sent Events (SSE) for streaming responses

### Infrastructure
- **Containerization**: Docker & Docker Compose
- **Web Server**: Nginx (for frontend)
- **Development**: Hot reload enabled

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- Node.js 18+ (for local frontend development)
- API Keys:
  - Google API Key (for Gemini)
  - Pinecone API Key
  - Supabase PostgreSQL connection string

### Environment Variables

Create a `.env` file in the root directory:

```env
# Google Gemini API
GOOGLE_API_KEY=your_google_api_key_here

# Pinecone
PINECONE_API_KEY=your_pinecone_api_key_here
PINECONE_INDEX_NAME=your_index_name_here

# Database (Supabase PostgreSQL)
DATABASE_URL=postgresql://user:password@host:port/database

# Frontend API URL
REACT_APP_API_URL=http://localhost:8000

# Optional: GovInfo API (for data ingestion)
GOVINFO_API_KEY=your_govinfo_api_key_here
```

### Running with Docker (Recommended)

1. **Clone the repository**:
   ```bash
   git clone git@github.com:SSheth999/testimony-search.git
   cd testimony-search
   ```

2. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

3. **Start the services**:
   ```bash
   docker-compose up --build
   ```

4. **Access the application**:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Local Development

#### Backend

1. **Set up Python environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Initialize database**:
   ```bash
   python scripts/init_db.py
   ```

3. **Run the backend**:
   ```bash
   uvicorn backend.api.main:app --reload --host 0.0.0.0 --port 8000
   ```

#### Frontend

1. **Install dependencies**:
   ```bash
   cd frontend
   npm install
   ```

2. **Run the frontend**:
   ```bash
   npm start
   ```

3. **Access**: http://localhost:3000

## Project Structure

```
testimony-search/
├── backend/                 # Python backend
│   ├── api/                # FastAPI application
│   │   ├── main.py        # API entry point
│   │   └── agent.py       # Gemini agent logic
│   ├── db/                # Database models and connection
│   ├── ingestion/         # Data ingestion scripts
│   ├── mcp/               # MCP server and client
│   └── tools/              # Agent tools (12 specialized tools)
├── frontend/               # React frontend
│   ├── src/
│   │   ├── api/           # API client
│   │   └── components/   # React components
│   └── public/
├── scripts/                # Utility scripts
│   ├── init_db.py         # Database initialization
│   └── embeddings/        # Embedding generation
├── docker-compose.yml      # Docker orchestration
├── Dockerfile.backend      # Backend Docker image
├── Dockerfile.frontend     # Frontend Docker image
├── nginx.conf              # Nginx configuration
├── requirements.txt        # Python dependencies
├── AGENT.MD                # System prompt for AI agent
└── README.md              # This file
```

## Available Tools

The platform includes 12 specialized tools for testimony analysis:

1. **semantic_search** - Fallback search tool (use specific tools first)
2. **get_speaker_testimony** - Get testimony from specific speakers
3. **get_hearing** - Retrieve hearing metadata
4. **get_hearing_text** - Get full hearing text
5. **get_chunks_by_hearing** - Get all chunks from a hearing
6. **list_speakers** - Discover speaker names
7. **compare_speakers** - Compare positions across speakers
8. **timeline** - Chronological analysis
9. **get_legislation_mentioned** - Extract bill references
10. **extract_quotes** - Get quotable excerpts
11. **fact_check** - Verify claims against testimony
12. **get_related_hearings** - Find similar hearings
13. **get_all_speakers** - Get all unique speakers with statistics

## API Endpoints

### Chat

- `GET /chat/stream` - Stream chat responses
  - Query params:
    - `message` (required): The message to send to the agent
    - `conversation_id` (optional): Continue an existing conversation

### Health

- `GET /health` - Health check endpoint

See full API documentation at http://localhost:8000/docs when running.

## Agent Capabilities

The AI agent is specialized for congressional testimony research with:

- **Conversation History**: Remembers context across multiple turns
- **Tool Selection**: Intelligently chooses the right tool for each task
- **Quote Requirements**: Every statement is supported by direct quotes
- **Citation Format**: Proper citations with speaker, hearing, and date
- **Multi-Tool Chaining**: Combines multiple tools for complex queries

### Example Queries

- "What did Mark Zuckerberg say about data privacy?"
- "Compare SEC and CFTC positions on cryptocurrency regulation"
- "Show me a timeline of AI regulation discussions from 2022-2024"
- "Find all legislation mentioned in hearing #45"
- "Extract quotes about Section 230 from industry witnesses"
- "Fact-check: Did anyone claim that TikTok is owned by China?"

## Data Ingestion

To ingest new testimony data:

1. **Download hearings**:
   ```bash
   python backend/ingestion/download.py
   ```

2. **Parse and chunk**:
   ```bash
   python backend/ingestion/parse.py
   python backend/ingestion/chunk.py
   ```

3. **Generate embeddings**:
   ```bash
   python scripts/embeddings/embed.py
   ```

4. **Upload to Pinecone**:
   ```bash
   # Configure Pinecone index and upload vectors
   ```

## Development

### Code Style

- Backend: Follow PEP 8 Python style guide
- Frontend: Follow React best practices
- Use type hints in Python where possible

### Testing

```bash
# Backend tests (when implemented)
pytest backend/tests/

# Frontend tests (when implemented)
cd frontend && npm test
```

### Docker Development

The `docker-compose.yml` includes volume mounts for hot reload:

- Backend code changes trigger automatic reload
- Frontend requires rebuild: `docker-compose up --build frontend`

## Production Deployment

1. **Use production compose file**:
   ```bash
   docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
   ```

2. **Set production environment variables**:
   - Update `.env` with production values
   - Ensure `REACT_APP_API_URL` points to production backend

3. **Configure Nginx** (if needed):
   - Update `nginx.conf` for production settings
   - Set up SSL certificates

## Troubleshooting

### Database Connection Issues

- Verify `DATABASE_URL` in `.env` is correct
- Check Supabase connection settings
- Ensure database is accessible from your network

### Pinecone Issues

- Verify `PINECONE_API_KEY` and `PINECONE_INDEX_NAME`
- Check Pinecone index exists and is accessible
- Verify embeddings are uploaded to the index

### API Key Issues

- Ensure all required API keys are in `.env`
- Check key permissions and quotas
- Verify keys are not expired

### Docker Issues

- Ensure Docker and Docker Compose are installed
- Check ports 3000 and 8000 are not in use
- Review logs: `docker-compose logs`

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- **GovInfo API** for congressional hearing data
- **Google Gemini** for AI capabilities
- **Pinecone** for vector search infrastructure
- **Supabase** for PostgreSQL hosting

## Support

For issues, questions, or contributions, please open an issue on GitHub.

## Roadmap

- [ ] Enhanced search filters
- [ ] Export functionality (PDF, CSV)
- [ ] User authentication
- [ ] Saved searches and bookmarks
- [ ] Advanced analytics dashboard
- [ ] API rate limiting
- [ ] Caching layer
- [ ] Multi-language support

---

Built with ❤️ for researchers, journalists, and policy analysts.

