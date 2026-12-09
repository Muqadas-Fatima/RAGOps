
import os
import uuid
from pathlib import Path

from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import QdrantClient, models


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
PDF_DIR = BASE_DIR / "data" / "policies"

COLLECTION = os.getenv(
    "QDRANT_COLLECTION",
    "insurance_policies"
)

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 512))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 51))

if CHUNK_SIZE <= 0:
    raise ValueError("CHUNK_SIZE must be greater than zero")

if CHUNK_OVERLAP < 0 or CHUNK_OVERLAP >= CHUNK_SIZE:
    raise ValueError("CHUNK_OVERLAP must be non-negative and smaller than CHUNK_SIZE")

QDRANT_URL = os.getenv(
    "QDRANT_URL",
    "http://localhost:6333"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
VECTOR_SIZE = 384


# ==========================================
# 2. LOAD EMBEDDING MODEL
# ==========================================

print("\nLoading embedding model...")

model = SentenceTransformer(
    MODEL_NAME,
    device="cpu"
)

print("Embedding model loaded successfully.")


# ==========================================
# 3. CONNECT TO QDRANT
# ==========================================

print("\nConnecting to Qdrant...")

client = QdrantClient(
    url=QDRANT_URL,
    timeout=120
)

print("Connected to Qdrant successfully.")


# ==========================================
# 4. CREATE COLLECTION
# ==========================================

if not client.collection_exists(COLLECTION):

    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=models.VectorParams(
            size=VECTOR_SIZE,
            distance=models.Distance.COSINE
        )
    )

    print(f"Collection '{COLLECTION}' created.")

else:

    print(f"Collection '{COLLECTION}' already exists.")


# ==========================================
# 5. CONFIGURE TEXT SPLITTER
# ==========================================

splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP
)

print(f"Chunk size: {CHUNK_SIZE}")
print(f"Chunk overlap: {CHUNK_OVERLAP}")
print(f"Collection: {COLLECTION}")


# ==========================================
# 6. CHECK PDF DIRECTORY
# ==========================================

if not PDF_DIR.exists():
    raise FileNotFoundError(
        f"PDF directory not found: {PDF_DIR}"
    )

pdf_files = list(PDF_DIR.glob("*.pdf"))

if not pdf_files:
    raise FileNotFoundError(
        f"No PDF files found inside: {PDF_DIR}"
    )

print(f"\nFound {len(pdf_files)} PDF files.")


# ==========================================
# 7. PROCESS PDF DOCUMENTS
# ==========================================

points = []

for pdf_path in pdf_files:

    print(f"\nProcessing: {pdf_path.name}")

    try:

        reader = PdfReader(str(pdf_path))

        for page_number, page in enumerate(
            reader.pages,
            start=1
        ):

            # Extract PDF text
            text = page.extract_text()

            # Validate extracted text
            if not isinstance(text, str) or not text.strip():
                print(f"Skipping empty page: {page_number}")
                continue

            # Split text into chunks
            chunks = splitter.split_text(text)

            # Remove invalid or empty chunks
            chunks = [
                chunk.strip()
                for chunk in chunks
                if isinstance(chunk, str) and chunk.strip()
            ]

            if not chunks:
                continue

            print(
                f"Page {page_number}: "
                f"{len(chunks)} chunks"
            )

            # ==================================
            # 8. GENERATE EMBEDDINGS
            # ==================================

            if not all(
                isinstance(chunk, str) and chunk.strip()
                for chunk in chunks
            ):
                print(
                    f"Invalid chunks found on page {page_number}"
                )
                continue

            embeddings = model.encode(
                [str(chunk) for chunk in chunks],
                convert_to_numpy=True,
                show_progress_bar=False
            )

            # ==================================
            # 9. PREPARE QDRANT POINTS
            # ==================================

            for index, (chunk, embedding) in enumerate(
                zip(chunks, embeddings)
            ):

                point_id = str(
                    uuid.uuid5(
                        uuid.NAMESPACE_URL,
                        f"{pdf_path.name}-{page_number}-{index}"
                    )
                )

                points.append(
                    models.PointStruct(
                        id=point_id,
                        vector=embedding.tolist(),
                        payload={
                            "text": chunk,
                            "document": pdf_path.name,
                            "page": page_number,
                            "chunk": index
                        }
                    )
                )

    except Exception as e:

        print(
            f"Error processing {pdf_path.name}: {e}"
        )


# ==========================================
# 10. STORE VECTORS IN QDRANT
# ==========================================

print("\nStoring vectors in Qdrant...")

if points:

    BATCH_SIZE = 100

    for i in range(0, len(points), BATCH_SIZE):

        batch = points[i:i + BATCH_SIZE]

        client.upsert(
            collection_name=COLLECTION,
            points=batch,
            wait=True
        )

        print(
            f"Uploaded {min(i + BATCH_SIZE, len(points))}"
            f"/{len(points)} points"
        )

    print(
        f"\nSuccessfully indexed {len(points)} chunks."
    )

else:

    print("\nNo valid text chunks were found.")


# ==========================================
# 11. DISPLAY COLLECTION INFORMATION
# ==========================================

print("\nCollection information:")

collection_info = client.get_collection(COLLECTION)

print(collection_info)

print("\nIngestion process completed.")
