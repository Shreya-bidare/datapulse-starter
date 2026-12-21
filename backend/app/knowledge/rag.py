
import json
import os
import urllib.request
import urllib.error

from app.knowledge.retrieval import search_documents


# Configuration
OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://host.docker.internal:11434/api/generate"
)

LLM_MODEL = "llama3.2:3b"
TOP_K = 5

ABSTENTION_MESSAGE = (
    "I cannot answer this question based on "
    "the available documentation."
)


def generate_answer(question: str, documents: list):
    """Generate an answer using retrieved knowledge and local Llama."""

    context_parts = []
    citations = []

    for index, document in enumerate(documents, start=1):
        citation = {
            "id": index,
            "source": document["source"],
            "chunk_index": document["chunk_index"]
        }

        citations.append(citation)

        context_parts.append(
            f"""
SOURCE [{index}]
Document: {document['source']}
Chunk: {document['chunk_index']}

Content:
{document['content']}
"""
        )

    context = "\n".join(context_parts)

    prompt = f"""
You are the DataPulse Knowledge Assistant.

Use the retrieved documents below to answer the question.

Instructions:
- Read all retrieved documents before answering.
- Combine information from different documents when relevant.
- Answer directly when the documents provide sufficient evidence.
- Do not require the exact wording of the question to appear in a document.
- Do not add information that is not supported by the documents.
- Include citations such as [1] and [2] for supporting documents.
- Only cite source numbers that exist in the retrieved context.

For questions about a specific quality rule:
- State what the rule checks.
- State its validation condition.
- Explicitly include its severity level (Critical, High, Medium or Low).
- Explain its documented business impact.
- Do not omit severity even if the question asks why the rule is important.

If the documents genuinely contain insufficient information, respond exactly:
  "{ABSTENTION_MESSAGE}"

RETRIEVED DOCUMENTS:
{context}

QUESTION:
{question}

ANSWER:
"""

    payload = {
        "model": LLM_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 400
        }
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))

        answer = result.get("response", "").strip()

        if not answer:
            raise ValueError("Llama returned an empty response.")

        return {
            "answer": answer,
            "citations": citations,
            "model": LLM_MODEL
        }

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Could not connect to Ollama: {error}"
        ) from error


def answer_question(question: str):
    """Retrieve relevant documents and generate a grounded answer."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    documents = search_documents(
        question.strip(),
        top_k=TOP_K
    )

    if not documents:
        return {
            "answer": ABSTENTION_MESSAGE,
            "citations": [],
            "model": LLM_MODEL
        }

    result = generate_answer(question.strip(), documents)

    return {
        "question": question,
        **result
    }


if __name__ == "__main__":
    question = (
        "What does the null_dropoff quality rule check, "
        "what is its severity, and why is it important?"
    )

    result = answer_question(question)

    print("\nQUESTION:")
    print(result["question"])

    print("\nANSWER:")
    print(result["answer"])

    print("\nCITATIONS:")

    for citation in result["citations"]:
        print(
            f"[{citation['id']}] "
            f"{citation['source']} "
            f"(chunk {citation['chunk_index']})"
        )
