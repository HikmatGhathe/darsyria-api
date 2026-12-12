import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_optional_user
from app.limiter import limiter
from app.models.chat_message import ChatMessage
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm_service import generate_chat_response, LLMError
from app.services.retrieval import format_retrieval_context, retrieve_article_chunks

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


# Über diesen FastAPI-Endpunkt verarbeite ich Chat-Anfragen; das Rate Limit liegt bei 15 Anfragen pro Stunde.
@router.post("", response_model=ChatResponse)
@limiter.limit("15/hour")
async def post_chat(
    request: Request,
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """
    Send a message to the AI assistant.
    Anonymous users (no JWT) are allowed in v1.0.
    All messages are logged to the database for audit and improvement.
    """
    user_id = current_user.id if current_user else None

    # Persist the user's message
    # Ich speichere die Benutzerfrage mit ihrer Conversation-ID in der Datenbank.
    user_msg = ChatMessage(
        user_id=user_id,
        conversation_id=payload.conversation_id,
        role="user",
        content=payload.message,
        locale=payload.locale,
    )
    db.add(user_msg)
    db.commit()

    # Convert history to plain dicts for the LLM
    # Den Gesprächsverlauf übernehme ich aus der Anfrage des Frontends.
    history = [{"role": m.role, "content": m.content} for m in payload.history]

    # Retrieve relevant DarSyria article excerpts for source-grounded answers.
    try:
        # Für die aktuelle Frage suche ich die drei ähnlichsten Textabschnitte aus der Wissensdatenbank.
        retrieved_chunks = retrieve_article_chunks(
            db,
            query=payload.message,
            locale=payload.locale,
            limit=3,
        )
        retrieved_context = format_retrieval_context(retrieved_chunks)
    except Exception as e:
        logger.exception("Article retrieval failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The knowledge base is temporarily unavailable. Please try again shortly.",
        ) from e

    # Call the chat LLM (OpenAI-compatible provider, configured via env)
    try:
        # Ich übergebe Frage, Verlauf und gefundenen Kontext an das externe LLM.
        result = await generate_chat_response(
            user_message=payload.message,
            history=history,
            locale=payload.locale,
            retrieved_context=retrieved_context,
        )
    except LLMError as e:
        logger.error("Chat LLM failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The AI assistant is temporarily unavailable. Please try again shortly."
        )

    # Persist the assistant's reply
    # Ich speichere die Antwort sowie Modell, Tokenverbrauch und Antwortzeit.
    assistant_msg = ChatMessage(
        user_id=user_id,
        conversation_id=payload.conversation_id,
        role="assistant",
        content=result["content"],
        locale=payload.locale,
        model=result["model"],
        prompt_tokens=result["prompt_tokens"],
        completion_tokens=result["completion_tokens"],
        latency_ms=result["latency_ms"],
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    # Zum Schluss liefere ich die strukturierte Chat-Antwort an das Frontend zurück.
    return ChatResponse(
        conversation_id=payload.conversation_id,
        content=result["content"],
        model=result["model"],
        created_at=assistant_msg.created_at,
    )
