from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..dependencies import get_current_user
from ..knowledge.rag import answer_question

router = APIRouter(
    prefix="/api/knowledge",
    tags=["Knowledge Assistant"]
)


class QuestionRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=1000
    )


class CitationResponse(BaseModel):
    id: int
    source: str
    chunk_index: int


class AnswerResponse(BaseModel):
    question: str
    answer: str
    citations: list[CitationResponse]
    model: str


@router.post("/ask", response_model=AnswerResponse)
def ask_question(
    request: QuestionRequest,
    current_user=Depends(get_current_user)
):
    try:
        return answer_question(request.question)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )