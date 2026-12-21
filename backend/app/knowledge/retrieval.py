
from sentence_transformers import SentenceTransformer
from sqlalchemy import create_engine, text, bindparam
from pgvector.sqlalchemy import Vector


DATABASE_URL = "postgresql+psycopg://datapulse:datapulse_dev@db:5432/datapulse"

MODEL_NAME = "all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384

TOP_K = 5

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

engine = create_engine(DATABASE_URL)


def search_documents(question: str, top_k: int = TOP_K):
    """Find the most relevant knowledge chunks for a question."""

    question_embedding = model.encode(question).tolist()

    query = text("""
        SELECT
            source,
            chunk_index,
            content,
            embedding <=> :embedding AS distance
        FROM document_chunks
        ORDER BY embedding <=> :embedding
        LIMIT :top_k
    """).bindparams(
        bindparam(
            "embedding",
            type_=Vector(EMBEDDING_DIMENSION)
        )
    )

    with engine.connect() as connection:
        results = connection.execute(
            query,
            {
                "embedding": question_embedding,
                "top_k": top_k
            }
        ).fetchall()

    return [
        {
            "source": result.source,
            "chunk_index": result.chunk_index,
            "content": result.content,
            "distance": float(result.distance)
        }
        for result in results
    ]


if __name__ == "__main__":
    question = "What happens when a dataset fails a critical quality rule?"

    print("\nQuestion:", question)
    print("\nRetrieved documents:")

    results = search_documents(question)

    for index, result in enumerate(results, start=1):
        print(f"\n--- Result {index} ---")
        print("Source:", result["source"])
        print("Distance:", round(result["distance"], 4))
        print("Content:", result["content"][:500])
