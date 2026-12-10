# RAGOps – Technical Report
## Scalable Insurance Policy Question Answering System

### 1. Introduction

RAGOps is a containerized Retrieval-Augmented Generation (RAG) system developed to answer questions from insurance policy documents. It retrieves relevant information from a vector database and uses a language model to generate context-based answers with source references.

The main objective is to build a scalable and maintainable RAG application with independent services, containerized deployment, monitoring, centralized logging, load testing, and automated evaluation.

### 2. System Architecture

The system consists of the following components:

- **API Gateway:** Receives user questions and coordinates communication between services.
- **Retrieval Service:** Generates query embeddings and retrieves relevant document chunks.
- **Qdrant:** Stores document embeddings and performs vector similarity searches.
- **Generation Service:** Uses retrieved context and the Groq API to generate answers.
- **Ingestion Process:** Extracts text from PDF documents, creates chunks and embeddings, and stores them in Qdrant.
- **Prometheus:** Collects monitoring metrics.
- **Grafana:** Displays monitoring dashboards.
- **Grafana Alloy:** Collects Docker container logs.
- **Loki:** Stores centralized logs.

The detailed architecture diagram is available in `docs/architecture.md`.

### 3. Technologies Used

| Component | Technology |
|---|---|
| Backend | Python and FastAPI |
| Embedding model | all-MiniLM-L6-v2 |
| Vector database | Qdrant |
| LLM provider | Groq API |
| Containerization | Docker |
| Orchestration | Docker Compose |
| Metrics monitoring | Prometheus |
| Visualization | Grafana |
| Log collection | Grafana Alloy |
| Log storage | Loki |
| Load testing | Locust |
| Evaluation | Custom Python script |

### 4. Implementation and Deployment

The application was divided into independent services to support modular development and deployment.

The API Gateway is accessible at port 8010. The Retrieval Service uses port 8002 internally, while the Generation Service uses port 8003. Qdrant is accessible at port 6333.

Dockerfiles were created for the API Gateway, Retrieval, Generation, and Ingestion components. Docker Compose manages the application and monitoring services.

The deployment command is:

`docker compose up --build -d`

The application exposes its question-answering endpoint through:

`POST http://localhost:8010/ask`

The gateway also provides a health endpoint:

`GET http://localhost:8010/health`

### 5. Document Ingestion and Retrieval

The sample insurance policy PDF is processed through the ingestion pipeline.

The pipeline extracts text, divides it into smaller chunks, generates embeddings using the all-MiniLM-L6-v2 model, and stores the vectors in Qdrant.

The configured embedding dimension is 384, and cosine similarity is used for vector retrieval.

The Qdrant collection used in the project is `insurance_policies_A`.

The sample policy is synthetic test data created for this project and does not represent a real insurance contract.

### 6. Monitoring and Centralized Logging

Prometheus is configured to collect metrics from Prometheus and Qdrant.

Grafana provides dashboards for monitoring service availability, Qdrant memory usage, allocated memory, and stored vectors.

Grafana Alloy collects Docker container logs and forwards them to Loki. Grafana uses Loki as a datasource to display centralized logs.

The locally configured monitoring endpoints are:

- Grafana: `http://localhost:3001`
- Prometheus: `http://localhost:9090`
- Loki: `http://localhost:3100`
- Alloy: `http://localhost:12345`

These endpoints are locally accessible and are not public internet URLs.

### 7. Scalability

Docker Compose supports running multiple instances of the Retrieval Service.

A scaling test was performed using:

`docker compose -p ragops up -d --scale retrieval=2`

The application was tested with two Retrieval Service replicas. A subsequent API request returned an answer with source references.

After testing, the service was returned to one replica to reduce resource consumption on the development machine.

### 8. Automated RAG Evaluation

A custom Python evaluation script was developed to test the system using 50 questions and their reference answers.

The script sends questions to the API Gateway, records responses, and checks whether expected fact phrases appear in generated answers.

**Observed evaluation results:**

| Metric | Result |
|---|---:|
| Total questions | 50 |
| Successful API responses | 50 |
| Failed requests | 0 |
| API success rate | 100% |
| Average latency | Approximately 4.996 seconds |
| Average fact phrase coverage | 50% |

The 100% result represents successful API responses, not 100% answer accuracy.

Fact phrase coverage is a simple exact-phrase matching measure. It does not fully measure semantic correctness, factual faithfulness, or answer quality.

Detailed results are stored in `evaluation/results/`.

### 9. Load Testing

Locust was used to perform a baseline load test against the API Gateway.

The test used two simulated users, a spawn rate of one user per second, and a duration of one minute.

**Observed results:**

| Metric | Result |
|---|---:|
| Total requests | 15 |
| Failed requests | 2 |
| Failure rate | 13.33% |
| Average response time | 5,054 ms |
| Median response time | 2,200 ms |
| Minimum response time | 868 ms |
| Maximum response time | 15,698 ms |
| Throughput | 0.28 requests/second |

Two requests returned HTTP 502 errors. Their exact underlying cause was not conclusively established during this test.

The results indicate that further performance investigation and optimization are required before production deployment.

The Locust script is available in `locustfile.py`, and generated reports are stored in `results/`.

### 10. Challenges and Limitations

The project has the following limitations:

1. The evaluation script uses exact phrase matching, which cannot fully assess semantic answer quality.
2. The baseline load test recorded two failed requests.
3. Response latency can increase due to retrieval and external LLM API calls.
4. The sample insurance policy is synthetic and does not represent real-world policy coverage.
5. Monitoring endpoints are configured for local access rather than public deployment.
6. Additional security, authentication, and production-readiness testing would be required before real-world use.

### 11. Future Improvements

Potential improvements include:

- Improving retrieval relevance through better chunking and retrieval strategies.
- Introducing semantic evaluation and answer faithfulness metrics.
- Investigating HTTP 502 failures and improving service reliability.
- Performing larger load tests with more concurrent users.
- Adding authentication, authorization, and secure deployment configurations.
- Deploying monitoring dashboards and services to a cloud environment.
- Improving observability with application-level metrics and tracing.

### 12. Conclusion

RAGOps demonstrates a modular, containerized RAG architecture for insurance policy question answering. The project integrates document ingestion, vector retrieval, LLM-based generation, monitoring, centralized logging, automated evaluation, and load testing.

The evaluation achieved 50 successful API responses out of 50 questions, while the baseline load test identified reliability and latency issues requiring further investigation.

The project provides a foundation for a scalable RAG application and demonstrates the practical use of MLOps practices for deployment, monitoring, testing, and evaluation.