# RAGOps – Scalable Insurance Policy Question Answering System

## 1. Project Overview

RAGOps is a containerized Retrieval-Augmented Generation (RAG) system designed to answer questions from insurance policy documents.

The system retrieves relevant document chunks from Qdrant and uses an AI generation service to produce context-based answers with source references.

The project focuses on scalable deployment, monitoring, centralized logging, load testing, and automated evaluation.

## 2. System Architecture

**Detailed Architecture Diagram:** [View System Architecture](docs/architecture.md)

The system consists of the following services:

- **API Gateway:** Receives user questions and coordinates retrieval and generation.
- **Retrieval Service:** Generates query embeddings and retrieves relevant document chunks.
- **Qdrant:** Stores document embeddings and performs vector similarity search.
- **Generation Service:** Generates answers using retrieved context and the Groq API.
- **Prometheus:** Collects monitoring metrics.
- **Grafana:** Visualizes monitoring dashboards.
- **Loki:** Stores centralized application logs.
- **Grafana Alloy:** Collects Docker container logs and forwards them to Loki.

## 3. Technologies Used

| Component | Technology |
|---|---|
| Backend APIs | Python, FastAPI |
| Embeddings | Sentence Transformers |
| Embedding Model | all-MiniLM-L6-v2 |
| Vector Database | Qdrant |
| AI Generation | Groq API |
| Containerization | Docker |
| Orchestration | Docker Compose |
| Metrics Monitoring | Prometheus |
| Dashboards | Grafana |
| Centralized Logging | Loki and Grafana Alloy |
| Load Testing | Locust |
| Evaluation | Custom Python evaluation script |

## 4. Project Structure

```text
RAGOps/
│
├── api_gateway/
│   ├── Dockerfile
│   └── main.py
│
├── retrieval/
│   ├── Dockerfile
│   └── main.py
│
├── generation/
│   ├── Dockerfile
│   └── main.py
│
├── ingestion/
│   ├── Dockerfile
│   └── main.py
│
├── data/
│   └── policies/
│
├── evaluation/
│   ├── datasets/
│   │   └── evaluation_dataset.json
│   ├── results/
│   ├── evaluate.py
│   └── extract_pdf.py
│
├── monitoring/
│   ├── prometheus/
│   ├── loki/
│   └── alloy/
│
├── load-testing/
│
├── results/
│
├── docs/
│
├── locustfile.py
├── docker-compose.yml
└── README.md
```

## 5. Prerequisites

Install the following before deployment:

- Docker Desktop
- Docker Compose
- Python 3.11 or later
- Git
- A valid Groq API key

Ensure Docker Desktop is running before executing deployment commands.

## 6. Installation and Configuration

Clone the repository:

```bash
git clone https://github.com/Muqadas-Fatima/RAGOps.git
cd RAGOps
```

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Replace the placeholder with your actual API key.

**Important:** Never commit the `.env` file or expose API credentials in GitHub.

## 7. Deployment

Build and start all services:

```bash
docker compose up --build -d
```

Check running containers:

```bash
docker compose ps
```

To view logs:

```bash
docker compose logs -f
```

To stop services without deleting persistent volumes:

```bash
docker compose down
```

## 8. Document Ingestion

The ingestion service extracts text from PDF policy documents, splits it into chunks, generates embeddings, and stores them in Qdrant.

The project uses:

- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`
- Vector dimension: 384
- Similarity metric: Cosine
- Qdrant collection: `insurance_policies_A`

Run ingestion using the configured retrieval image and Docker network:

```powershell
docker run --rm --network ragops_default `
  -v "${PWD}:/workspace" `
  -w /workspace `
  -e QDRANT_URL=http://qdrant:6333 `
  -e QDRANT_COLLECTION=insurance_policies_A `
  ragops-retrieval `
  sh -c "pip install pypdf langchain-text-splitters && python ingestion/main.py"
```

The ingestion process stores the processed document chunks and their embeddings in Qdrant.

## 9. API Documentation

### Base URL

```text
http://localhost:8010
```

### Health Check

**Endpoint:**

```http
GET /health
```

Checks whether the API Gateway is running.

### Ask a Question

**Endpoint:**

```http
POST /ask
```

**Request Body:**

```json
{
  "question": "What is the annual coverage limit?",
  "top_k": 5
}
```

**Parameters:**

- `question`: User's question (required).
- `top_k`: Number of relevant chunks requested (default: 5, range: 1–20).

**Example PowerShell Request:**

```powershell
$body = @{
    question = "What is the annual coverage limit?"
    top_k = 5
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri "http://localhost:8010/ask" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

The response includes:

- Original question
- Generated answer
- Source document references
- Number of retrieved chunks
- Selected top_k
- Response latency

## 10. Monitoring and Centralized Logging

The project uses Prometheus, Grafana, Loki, and Grafana Alloy.

| Service | Local URL |
|---|---|
| Grafana | http://localhost:3001 |
| Prometheus | http://localhost:9090 |
| Loki | http://localhost:3100 |
| Alloy | http://localhost:12345 |
| Qdrant Dashboard | http://localhost:6333/dashboard |

### Monitoring

Prometheus collects Qdrant and Prometheus service metrics.

Grafana dashboards visualize:

- Qdrant service availability
- Prometheus service availability
- Qdrant memory usage
- Qdrant allocated memory
- Total stored vectors

### Centralized Logging

Grafana Alloy discovers Docker containers and collects their logs.

Loki receives and stores these logs, which can be queried through Grafana using:

```logql
{project="RAGOps"}
```

**Note:** These URLs are local development endpoints, not publicly accessible live URLs.

## 11. Automated RAG Evaluation

The project includes an automated evaluation dataset containing 50 questions.

Dataset location:

```text
evaluation/datasets/evaluation_dataset.json
```

Each evaluation record contains:

- Question ID
- Question
- Reference answer
- Expected facts

The evaluation script sends questions to the API Gateway and records generated answers, source references, retrieved chunks, latency, and expected-fact phrase coverage.

Run evaluation:

```powershell
py -m pip install requests
py .\evaluation\evaluate.py
```

Results are saved in:

```text
evaluation/results/evaluation_results.json
evaluation/results/evaluation_summary.json
```

### Evaluation Results

| Metric | Result |
|---|---:|
| Total Questions | 50 |
| Successful Requests | 50 |
| Failed Requests | 0 |
| Request Success Rate | 100% |
| Average Latency | 4.996 seconds |
| Average Fact Phrase Coverage | 0.50 |

**Evaluation limitation:** Fact phrase coverage uses exact phrase matching. It is a simple evaluation proxy and does not represent full semantic correctness, answer faithfulness, or a complete RAGAS evaluation.

## 12. Load Testing

Locust is used to simulate concurrent users sending questions to the RAG API.

Load-testing script:

```text
locustfile.py
```

Install Locust:

```powershell
py -m pip install locust
```

Run a headless load test:

```powershell
New-Item -ItemType Directory -Force .\results

py -m locust -f .\locustfile.py `
  --host http://localhost:8010 `
  --headless -u 2 -r 1 -t 1m `
  --csv .\results\locust `
  --html .\results\locust_report.html
```

### Recorded Baseline Results

| Metric | Result |
|---|---:|
| Total Requests | 15 |
| Failed Requests | 2 |
| Average Response Time | 5054 ms |
| Median Response Time | 2200 ms |
| Minimum Response Time | 868 ms |
| Maximum Response Time | 15698 ms |

The baseline load test recorded two HTTP 502 failures. These results indicate that further performance and reliability improvements are needed.

Results are stored in the `results/` directory, including CSV statistics and an HTML report.

## 13. Horizontal Scaling

Docker Compose supports scaling the retrieval service:

```powershell
docker compose -p ragops up -d --scale retrieval=2
```

Verify the replicas:

```powershell
docker compose -p ragops ps
```

After testing, restore one retrieval replica:

```powershell
docker compose -p ragops up -d --scale retrieval=1
```

The two-replica configuration was tested with a successful API request.

## 14. Dataset Information

The project uses an illustrative synthetic insurance policy PDF for testing and demonstration purposes.

It is not a real insurance contract and must not be treated as actual insurance guidance.

The evaluation dataset contains 50 questions with corresponding reference answers and expected facts based on the sample policy.

## 15. Limitations and Future Improvements

Current limitations include:

- Load testing recorded HTTP 502 failures.
- Average response latency can be improved.
- Exact phrase matching cannot fully measure semantic answer quality.
- The demonstration dataset is synthetic and limited in scope.
- Additional monitoring of API latency and service-level metrics can be implemented.

Potential improvements include:

- More comprehensive semantic evaluation and faithfulness testing.
- Improved backend error handling and retry mechanisms.
- Increased load testing with larger user counts.
- API-level Prometheus instrumentation.
- Testing with larger and more diverse policy datasets.

## 16. Conclusion

RAGOps demonstrates a containerized RAG architecture with independent retrieval and generation services, vector search, centralized logging, monitoring, horizontal scaling, automated evaluation, and load testing.

The project provides a foundation for building and evaluating scalable document question-answering systems.
