
from pathlib import Path

from sentence_transformers import SentenceTransformer
from sqlalchemy import create_engine, text
from pgvector.sqlalchemy import Vector


# Project configuration
DATABASE_URL = "postgresql+psycopg://datapulse:datapulse_dev@db:5432/datapulse"

KNOWLEDGE_DIR = Path(__file__).parent

MODEL_NAME = "all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


# Initialize model and database
print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

engine = create_engine(DATABASE_URL)


def split_into_chunks(content):
    """Split document text into overlapping chunks."""

    chunks = []
    start = 0

    while start < len(content):
        end = start + CHUNK_SIZE
        chunk = content[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start += CHUNK_SIZE - CHUNK_OVERLAP

    return chunks


def create_table():
    """Create the document_chunks table if it does not exist."""

    with engine.begin() as connection:
        connection.execute(text("""
            CREATE EXTENSION IF NOT EXISTS vector;

            CREATE TABLE IF NOT EXISTS document_chunks (
                id SERIAL PRIMARY KEY,
                source VARCHAR(255) NOT NULL,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                embedding VECTOR(384) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))


def ingest_documents():
    """Read, chunk, embed and store knowledge documents."""

    create_table()

    # Remove previous chunks so rerunning does not duplicate them.
    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM document_chunks")
        )

    document_files = list(KNOWLEDGE_DIR.glob("*.md"))

    if not document_files:
        print("No Markdown documents found.")
        return

    total_chunks = 0

    for file_path in document_files:
        print(f"\nProcessing: {file_path.name}")

        content = file_path.read_text(encoding="utf-8")
        chunks = split_into_chunks(content)

        for index, chunk in enumerate(chunks):
            embedding = model.encode(chunk).tolist()

            with engine.begin() as connection:
                connection.execute(
                    text("""
                        INSERT INTO document_chunks
                        (source, chunk_index, content, embedding)
                        VALUES (:source, :chunk_index, :content, :embedding)
                    """).bindparams(
                        embedding=Vector(EMBEDDING_DIMENSION)
                    ),
                    {
                        "source": file_path.name,
                        "chunk_index": index,
                        "content": chunk,
                        "embedding": embedding
                    }
                )

        total_chunks += len(chunks)
        print(f"Stored {len(chunks)} chunks.")

    print(f"\nIngestion complete. Total chunks stored: {total_chunks}")


if __name__ == "__main__":
    ingest_documents()
