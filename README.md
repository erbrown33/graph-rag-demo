# Graph RAG Demo

A demonstration application comparing **Vector RAG** vs **Graph RAG** using the IMDB dataset. This project shows how graph-based retrieval can reduce hallucinations and improve accuracy for complex relational queries compared to traditional vector-based RAG.

## Key Features

- **Side-by-side comparison** of Vector RAG and Graph RAG responses
- **Real-time streaming** responses from both approaches
- **Automatic evaluation** with hallucination detection
- **Interactive graph visualization** of Neo4j query results
- **Pre-built demo queries** showcasing different query types

## Why Graph RAG?

Traditional Vector RAG struggles with:
- **Multi-hop relationships**: "Which actors worked with both Nolan and Tarantino?"
- **Aggregations**: "How many movies did Morgan Freeman appear in during the 1990s?"
- **Path finding**: "How are Kevin Bacon and Tom Hanks connected?"
- **Complete enumeration**: "List all Tarantino films chronologically"

Graph RAG excels at these queries because it can:
- Traverse relationships directly in the graph
- Execute precise Cypher queries for counting and aggregation
- Find shortest paths between entities
- Return complete, ordered results

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend (React)                      │
│  - Side-by-side comparison UI                               │
│  - Streaming response display                               │
│  - Graph visualization (react-force-graph)                  │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                    Backend (FastAPI)                         │
│  ┌─────────────────┐     ┌─────────────────────┐           │
│  │   Vector RAG    │     │     Graph RAG       │           │
│  │   - Embed query │     │   - Extract entities │           │
│  │   - ChromaDB    │     │   - Generate Cypher  │           │
│  │   - LLM answer  │     │   - Neo4j traverse   │           │
│  └────────┬────────┘     └──────────┬──────────┘           │
│           │                         │                       │
│           └──────────┬──────────────┘                       │
│                      ▼                                      │
│           ┌─────────────────────┐                          │
│           │ Comparison Service  │                          │
│           │ + Evaluation        │                          │
│           └─────────────────────┘                          │
└─────────────────────────────────────────────────────────────┘
         │                              │
    ┌────▼────┐                   ┌─────▼─────┐
    │ ChromaDB │                   │   Neo4j   │
    │ (vectors)│                   │  (graph)  │
    └──────────┘                   └───────────┘
```

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.11, FastAPI |
| LLM Framework | LangChain |
| LLM Provider | Claude (Anthropic) |
| Embeddings | OpenAI text-embedding-3-small |
| Graph Database | Neo4j 5.x |
| Vector Database | ChromaDB |
| Frontend | React 18, Vite, Tailwind CSS |
| Visualization | react-force-graph-2d |

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker and Docker Compose
- API keys for Anthropic and OpenAI

### 1. Clone and Configure

```bash
cd GraphRagDemo

# Copy environment template
cp .env.example .env

# Edit .env and add your API keys
# ANTHROPIC_API_KEY=your-key-here
# OPENAI_API_KEY=your-key-here
```

### 2. Start Services

```bash
# Start Neo4j, ChromaDB, Redis
make dev

# Wait for services to be healthy
docker-compose ps
```

### 3. Download and Ingest Data

```bash
# Download IMDB datasets (~1GB)
make data

# Run ingestion pipeline (takes ~30-60 minutes)
make ingest
```

### 4. Access the Demo

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **Neo4j Browser**: http://localhost:7474

## Demo Queries

Try these queries to see the difference between Vector and Graph RAG:

### Multi-hop Relationships
> "Which actors have worked with both Christopher Nolan and Quentin Tarantino?"

Graph RAG traverses relationships directly to find the intersection.

### Aggregation
> "How many movies did Morgan Freeman appear in during the 1990s?"

Graph RAG executes a precise Cypher count query.

### Path Finding
> "How are Kevin Bacon and Tom Hanks connected through movies?"

Graph RAG uses shortest path algorithms.

### Simple Factual
> "Who directed The Shawshank Redemption?"

Both approaches should work well for simple queries.

## Project Structure

```
GraphRagDemo/
├── backend/
│   ├── app/
│   │   ├── api/routes/      # FastAPI endpoints
│   │   ├── services/        # RAG implementations
│   │   ├── core/            # LLM, embeddings config
│   │   ├── db/              # Database clients
│   │   └── prompts/         # LLM prompts
│   └── data_pipeline/       # IMDB ingestion
├── frontend/
│   └── src/
│       ├── components/      # React components
│       ├── hooks/           # Custom hooks
│       └── store/           # Zustand state
├── scripts/                 # Setup scripts
├── data/                    # IMDB data (gitignored)
└── docker-compose.yml
```

## Configuration

Key environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | Claude API key | Required |
| `OPENAI_API_KEY` | OpenAI API key (embeddings) | Required |
| `NEO4J_PASSWORD` | Neo4j password | graphrag2024 |
| `CHROMA_HOST` | ChromaDB host | localhost |

## Development

### Running Locally (without Docker)

```bash
# Terminal 1: Start Neo4j and ChromaDB via Docker
docker-compose up neo4j chroma redis

# Terminal 2: Start backend
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload

# Terminal 3: Start frontend
cd frontend
npm install
npm run dev
```

### Running Tests

```bash
make test
```

## Evaluation Metrics

Responses are evaluated on:

- **Factual Accuracy**: Are stated facts correct?
- **Groundedness**: Are claims supported by retrieved context?
- **Completeness**: Does it fully answer the question?
- **Consistency**: Are there contradictions?

Hallucinations are detected and highlighted in the UI.

## License

MIT License - See LICENSE file for details.

## Acknowledgments

- [IMDB Non-Commercial Datasets](https://developer.imdb.com/non-commercial-datasets/)
- [Neo4j](https://neo4j.com/)
- [LangChain](https://langchain.com/)
- [Anthropic Claude](https://anthropic.com/)
