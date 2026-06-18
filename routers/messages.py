from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from deps import CurrentUser, DbDep

router = APIRouter(prefix="/api/messages", tags=["messages"])


class StartThreadRequest(BaseModel):
    other_user_id: str  # the other party (VA passes bo_id, BO passes va_id)


class SendMessageRequest(BaseModel):
    content: str


def _resolve_thread_parties(user_id: str, other_id: str, db):
    """Return (va_id, bo_id) regardless of which side initiated."""
    me = db.get_user_by_id(user_id)
    other = db.get_user_by_id(other_id)
    if not other:
        raise HTTPException(status_code=404, detail="User not found.")
    if me.role == "va" and other.role == "bo":
        return user_id, other_id
    if me.role == "bo" and other.role == "va":
        return other_id, user_id
    raise HTTPException(status_code=400, detail="A thread must be between a VA and a business owner.")


@router.get("/threads")
def list_threads(user: CurrentUser, db: DbDep):
    return db.get_threads_for_user(user.id)


@router.post("/threads", status_code=201)
def start_thread(body: StartThreadRequest, user: CurrentUser, db: DbDep):
    va_id, bo_id = _resolve_thread_parties(user.id, body.other_user_id, db)
    thread = db.get_or_create_thread(va_id, bo_id)
    return {
        "id": thread.id,
        "va_id": thread.va_id,
        "bo_id": thread.bo_id,
        "last_message_at": thread.last_message_at,
    }


@router.get("/threads/{thread_id}")
def get_thread_messages(thread_id: str, user: CurrentUser, db: DbDep):
    thread = db.get_thread(thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found.")
    if user.id not in (thread.va_id, thread.bo_id):
        raise HTTPException(status_code=403, detail="Access denied.")
    db.mark_messages_read(thread_id, user.id)
    messages = db.get_messages(thread_id)
    return [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "content": m.content,
            "created_at": m.created_at,
            "read": m.read,
        }
        for m in messages
    ]


@router.post("/threads/{thread_id}", status_code=201)
def send_message(thread_id: str, body: SendMessageRequest, user: CurrentUser, db: DbDep):
    if not body.content.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    thread = db.get_thread(thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found.")
    if user.id not in (thread.va_id, thread.bo_id):
        raise HTTPException(status_code=403, detail="Access denied.")
    msg = db.send_message(thread_id, user.id, body.content.strip())
    return {
        "id": msg.id,
        "sender_id": msg.sender_id,
        "content": msg.content,
        "created_at": msg.created_at,
        "read": msg.read,
    }
