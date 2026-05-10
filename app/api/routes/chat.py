import uuid
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.session import get_db, AsyncSessionLocal
from app.models.chat import ChatSession, ChatMessage
from app.models.profile import Profile
from app.core.deps import require_member
from app.schemas.chat import ChatMessageRequest, ChatMessageResponse
from app.services.azure_ai import send_message, stream_message

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/sessions")
async def list_sessions(user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    """List all chat sessions for the user with first user message as preview."""
    stmt = select(ChatSession).where(ChatSession.user_id == user["sub"]).order_by(ChatSession.started_at.desc()).limit(30)
    result = await db.execute(stmt)
    sessions = result.scalars().all()
    out = []
    for s in sessions:
        # get first user message as preview
        preview_stmt = select(ChatMessage).where(
            ChatMessage.session_id == s.id,
            ChatMessage.role == "user"
        ).order_by(ChatMessage.created_at.asc()).limit(1)
        preview_result = await db.execute(preview_stmt)
        first_msg = preview_result.scalar_one_or_none()
        # get message count
        count_stmt = select(func.count()).where(ChatMessage.session_id == s.id)
        count_result = await db.execute(count_stmt)
        count = count_result.scalar()
        out.append({
            "id": s.id,
            "started_at": s.started_at.isoformat(),
            "preview": first_msg.content[:60] if first_msg else "New conversation",
            "message_count": count,
        })
    return out


@router.get("/sessions/{session_id}/messages")
async def get_session_messages(session_id: str, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    """Load all messages for a session."""
    session = await db.get(ChatSession, session_id)
    if not session or session.user_id != user["sub"]:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Session not found")
    stmt = select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.asc())
    result = await db.execute(stmt)
    messages = result.scalars().all()
    return [{"role": m.role, "content": m.content, "created_at": m.created_at.isoformat()} for m in messages]


@router.post("/message", response_model=ChatMessageResponse)
async def chat(body: ChatMessageRequest, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    # Get or create session
    session_id = body.session_id
    if not session_id:
        session = ChatSession(id=str(uuid.uuid4()), user_id=user["sub"])
        db.add(session)
        await db.flush()
        session_id = session.id
    else:
        session = await db.get(ChatSession, session_id)
        if not session or session.user_id != user["sub"]:
            session = ChatSession(id=str(uuid.uuid4()), user_id=user["sub"])
            db.add(session)
            await db.flush()
            session_id = session.id

    # Load recent history (last 10 messages)
    stmt = select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.desc()).limit(4)
    result = await db.execute(stmt)
    history = list(reversed(result.scalars().all()))
    messages = [{"role": m.role, "content": m.content[:150]} for m in history]
    messages.append({"role": "user", "content": body.content})

    # Get user profile context
    profile = await db.get(Profile, user["sub"])
    user_ctx = {
        "weight_kg": profile.weight_kg if profile else None,
        "height_cm": profile.height_cm if profile else None,
        "goal": profile.goal if profile else None,
        "dietary_prefs": profile.dietary_prefs if profile else None,
        "allergies": profile.allergies if profile else [],
    } if profile else None

    ai_result = await send_message(messages, user_context=user_ctx)

    # Persist user message and assistant reply
    user_msg = ChatMessage(id=str(uuid.uuid4()), session_id=session_id, role="user", content=body.content)
    assistant_msg = ChatMessage(
        id=str(uuid.uuid4()), session_id=session_id, role="assistant",
        content=ai_result["content"], tokens=ai_result.get("tokens"),
    )
    db.add(user_msg)
    db.add(assistant_msg)
    await db.commit()

    return ChatMessageResponse(
        session_id=session_id,
        message_id=assistant_msg.id,
        content=ai_result["content"],
        tokens=ai_result.get("tokens"),
    )


@router.post("/stream")
async def chat_stream(body: ChatMessageRequest, user=Depends(require_member), db: AsyncSession = Depends(get_db)):
    """SSE streaming endpoint — returns AI response token by token."""
    # Get or create session
    session_id = body.session_id
    if not session_id:
        session = ChatSession(id=str(uuid.uuid4()), user_id=user["sub"])
        db.add(session)
        await db.flush()
        session_id = session.id
    else:
        session = await db.get(ChatSession, session_id)
        if not session or session.user_id != user["sub"]:
            session = ChatSession(id=str(uuid.uuid4()), user_id=user["sub"])
            db.add(session)
            await db.flush()
            session_id = session.id

    # Load recent history
    stmt = select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.desc()).limit(4)
    result = await db.execute(stmt)
    history = list(reversed(result.scalars().all()))
    messages = [{"role": m.role, "content": m.content[:150]} for m in history]
    messages.append({"role": "user", "content": body.content})

    # User profile context
    profile = await db.get(Profile, user["sub"])
    user_ctx = {
        "weight_kg": profile.weight_kg if profile else None,
        "height_cm": profile.height_cm if profile else None,
        "goal": profile.goal if profile else None,
        "dietary_prefs": profile.dietary_prefs if profile else None,
        "allergies": profile.allergies if profile else [],
    } if profile else None

    # Save user message immediately
    user_msg = ChatMessage(id=str(uuid.uuid4()), session_id=session_id, role="user", content=body.content)
    db.add(user_msg)
    await db.commit()

    async def event_generator():
        full_content = []
        yield f"data: __session__{session_id}\n\n"
        async for chunk in stream_message(messages, user_context=user_ctx):
            if chunk.startswith("data: [DONE]"):
                # Save assistant message using a fresh session
                content = "".join(full_content)
                async with AsyncSessionLocal() as new_db:
                    new_db.add(ChatMessage(
                        id=str(uuid.uuid4()), session_id=session_id,
                        role="assistant", content=content,
                    ))
                    await new_db.commit()
                yield "data: [DONE]\n\n"
            else:
                full_content.append(chunk[6:])  # strip "data: "
                yield chunk

    return StreamingResponse(event_generator(), media_type="text/event-stream")
