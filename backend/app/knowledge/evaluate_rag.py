import json
from pathlib import Path

from app.knowledge.retrieval import search_documents
from app.knowledge.rag import (
    generate_answer,
    ABSTENTION_MESSAGE,
    TOP_K
)

BASE_DIR = Path(__file__).resolve().parent
QUESTIONS_FILE = BASE_DIR / "rag_evaluation.json"
RESULTS_FILE = BASE_DIR / "rag_evaluation_results.json"


def evaluate():
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as file:
        questions = json.load(file)

    results = []

    for item in questions:
        question_id = item["id"]
        question = item["question"]

        print(f"\nEvaluating question {question_id}/15...")
        print(question)

        try:
            documents = search_documents(question, top_k=TOP_K)

            retrieved_sources = list(dict.fromkeys(
                document["source"] for document in documents
            ))

            if item["answerable"]:
                retrieval_hit = any(
                    source in retrieved_sources
                    for source in item["expected_sources"]
                )
            else:
                retrieval_hit = None

            if documents:
                generated = generate_answer(question, documents)
                answer = generated["answer"]
                citations = generated["citations"]
            else:
                answer = ABSTENTION_MESSAGE
                citations = []

            # Recognise refusals with or without an explanation.
            abstained = answer.strip().startswith(ABSTENTION_MESSAGE)

            if item["answerable"]:
                abstention_correct = None
            else:
                abstention_correct = abstained

            result = {
                "id": question_id,
                "question": question,
                "answerable": item["answerable"],
                "expected_sources": item["expected_sources"],
                "retrieved_sources": retrieved_sources,
                "retrieval_hit": retrieval_hit,
                "expected_points": item["expected_points"],
                "answer": answer,
                "citations": citations,
                "abstained": abstained,
                "abstention_correct": abstention_correct,
                "answer_correct": None
            }

            results.append(result)

            print("Answer:", answer)
            print("Retrieved sources:", retrieved_sources)
            print("Retrieval hit:", retrieval_hit)
            print("Abstained:", abstained)

        except Exception as error:
            print(f"ERROR on question {question_id}: {error}")

            results.append({
                "id": question_id,
                "question": question,
                "answerable": item["answerable"],
                "error": str(error),
                "retrieval_hit": False if item["answerable"] else None,
                "answer_correct": None
            })

    answerable_results = [
        result for result in results
        if result["answerable"]
    ]

    unanswerable_results = [
        result for result in results
        if not result["answerable"]
    ]

    successful_retrievals = sum(
        result.get("retrieval_hit") is True
        for result in answerable_results
    )

    correct_abstentions = sum(
        result.get("abstention_correct") is True
        for result in unanswerable_results
    )

    retrieval_rate = (
        successful_retrievals / len(answerable_results) * 100
        if answerable_results else 0
    )

    abstention_rate = (
        correct_abstentions / len(unanswerable_results) * 100
        if unanswerable_results else 0
    )

    report = {
        "total_questions": len(questions),
        "completed_questions": len(results),
        "answerable_questions": len(answerable_results),
        "unanswerable_questions": len(unanswerable_results),
        "retrieval_hits": successful_retrievals,
        "retrieval_hit_rate_percent": round(retrieval_rate, 2),
        "correct_abstentions": correct_abstentions,
        "abstention_accuracy_percent": round(abstention_rate, 2),
        "answer_correctness": "Requires manual review",
        "results": results
    }

    with open(RESULTS_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\n========== RAG EVALUATION SUMMARY ==========")
    print(f"Total questions: {len(questions)}")
    print(f"Completed: {len(results)}")

    print(
        f"Retrieval hit rate: {successful_retrievals}/"
        f"{len(answerable_results)} ({retrieval_rate:.2f}%)"
    )

    print(
        f"Correct abstentions: {correct_abstentions}/"
        f"{len(unanswerable_results)} ({abstention_rate:.2f}%)"
    )

    print("Answer correctness: Requires manual review")
    print(f"\nDetailed results saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    evaluate()