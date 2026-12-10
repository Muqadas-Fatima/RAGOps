

# RAGOps System Architecture

## 1. Architecture Diagram

```mermaid
flowchart TB
    U[User] -->|Question| API[API Gateway - FastAPI :8010]

    subgraph RAG["RAG Application Services"]
        API -->|Retrieve request| RET[Retrieval Service :8002]
        RET -->|Vector search| Q[(Qdrant :6333)]
        Q -->|Relevant chunks| RET
        RET -->|Retrieved context| API

        API -->|Question and context| GEN[Generation Service :8003]
        GEN -->|LLM request| GROQ[Groq API]
        GROQ -->|Generated response| GEN
        GEN -->|Answer and sources| API
    end

    API -->|Final answer and sources| U

    subgraph ING["Document Ingestion"]
        PDF[Insurance Policy PDF] --> INGEST[Ingestion Process]
        INGEST -->|Extract, chunk, embed| Q
    end

    subgraph MON["Monitoring and Centralized Logging"]
        PROM[Prometheus :9090]
        GRAF[Grafana :3001]
        ALLOY[Grafana Alloy :12345]
        LOKI[Loki :3100]

        Q -->|Metrics| PROM
        PROM -->|Metrics datasource| GRAF
        ALLOY -->|Container logs| LOKI
        LOKI -->|Logs datasource| GRAF
    end
```

## 2. Component Responsibilities

- **API Gateway:** Receives user questions and coordinates retrieval and generation.
- **Retrieval Service:** Searches relevant document chunks from Qdrant.
- **Qdrant:** Stores document embeddings and performs vector similarity search.
- **Generation Service:** Uses retrieved context and Groq API to generate answers.
- **Ingestion Process:** Extracts text, creates chunks and embeddings, and stores them in Qdrant.
- **Prometheus:** Collects application and Qdrant metrics.
- **Grafana:** Displays monitoring dashboards.
- **Grafana Alloy:** Collects Docker container logs.
- **Loki:** Stores and provides centralized log access.

## 3. Request Flow

1. User submits a question to the API Gateway.
2. Gateway sends a retrieval request to the Retrieval Service.
3. Retrieval Service searches Qdrant for relevant chunks.
4. Retrieved context is sent to the Generation Service.
5. Generation Service uses Groq API to generate an answer.
6. Gateway returns the answer and source information to the user.

## 4. Document Ingestion Flow

1. Insurance policy PDF is provided.
2. Ingestion process extracts its text.
3. Extracted text is divided into chunks.
4. Embeddings are generated using the configured embedding model.
5. Embeddings and associated document information are stored in Qdrant.

## 5. Monitoring and Logging Flow

1. Prometheus collects Qdrant metrics.
2. Grafana visualizes metrics through dashboards.
3. Grafana Alloy collects Docker container logs.
4. Loki stores centralized logs.
5. Grafana displays logs through the Loki datasource.
