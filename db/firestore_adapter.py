"""
Firestore (Firebase Cloud Firestore) adapter stub.

To activate, install the Firebase Admin SDK:
    pip install firebase-admin

Then initialize in your startup code:
    import firebase_admin
    from firebase_admin import credentials, firestore

    cred = credentials.Certificate("path/to/serviceAccountKey.json")
    firebase_admin.initialize_app(cred)

And set DB_BACKEND=firestore in your environment.

Collection layout mirrors the SQLite schema:
  users/{user_id}
  sessions/{token}
  va_profiles/{user_id}
  resumes/{user_id}
  matches/{match_id}
  message_threads/{thread_id}
  messages/{message_id}          (sub-collection or flat with thread_id field)
  notification_prefs/{user_id}
"""
from __future__ import annotations
from typing import TYPE_CHECKING, Optional

from .base import (
    Database, Match, Message, MessageThread, NotificationPrefs,
    Resume, User, VAProfile,
)

if TYPE_CHECKING:
    pass  # import google.cloud.firestore types here when implementing


class FirestoreDatabase(Database):
    """
    Firestore implementation of the Database interface.

    All methods are stubs — implement by replacing `raise NotImplementedError`
    with the corresponding firebase_admin.firestore calls.  The docstrings
    show the idiomatic Firestore pattern for each operation.
    """

    def __init__(self) -> None:
        # from firebase_admin import firestore
        # self._db = firestore.client()
        raise RuntimeError(
            "FirestoreDatabase requires firebase-admin to be installed and "
            "initialized.  See the module docstring for setup instructions."
        )

    # ── Users ────────────────────────────────────────────────────────────────

    def create_user(self, email: str, password_hash: str, full_name: Optional[str]) -> User:
        """
        doc_ref = self._db.collection("users").document()
        data = {
            "email": email.lower(),
            "password_hash": password_hash,
            "full_name": full_name,
            "role": None,
            "first_name": None,
            "last_name": None,
            "company": None,
            "timezone": "UTC",
            "created_at": firestore.SERVER_TIMESTAMP,
        }
        doc_ref.set(data)
        snap = doc_ref.get()
        return _snap_to_user(snap)
        """
        raise NotImplementedError

    def get_user_by_email(self, email: str) -> Optional[User]:
        """
        docs = self._db.collection("users").where("email", "==", email.lower()).limit(1).get()
        return _snap_to_user(docs[0]) if docs else None
        """
        raise NotImplementedError

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """
        snap = self._db.collection("users").document(user_id).get()
        return _snap_to_user(snap) if snap.exists else None
        """
        raise NotImplementedError

    def update_user(self, user_id: str, **fields) -> User:
        """
        self._db.collection("users").document(user_id).update(fields)
        return self.get_user_by_id(user_id)
        """
        raise NotImplementedError

    def delete_user(self, user_id: str) -> None:
        """
        # Delete all sub-collections first, then the user document.
        self._db.collection("users").document(user_id).delete()
        """
        raise NotImplementedError

    # ── Sessions ─────────────────────────────────────────────────────────────

    def create_session(self, user_id: str) -> str:
        """
        import uuid
        token = str(uuid.uuid4())
        self._db.collection("sessions").document(token).set({
            "user_id": user_id,
            "created_at": firestore.SERVER_TIMESTAMP,
        })
        return token
        """
        raise NotImplementedError

    def get_session_user_id(self, token: str) -> Optional[str]:
        """
        snap = self._db.collection("sessions").document(token).get()
        if snap.exists:
            return snap.to_dict()["user_id"]
        return None
        """
        raise NotImplementedError

    def delete_session(self, token: str) -> None:
        """
        self._db.collection("sessions").document(token).delete()
        """
        raise NotImplementedError

    def delete_all_sessions(self, user_id: str) -> None:
        """
        docs = self._db.collection("sessions").where("user_id", "==", user_id).get()
        for doc in docs:
            doc.reference.delete()
        """
        raise NotImplementedError

    # ── VA Profiles ──────────────────────────────────────────────────────────

    def get_va_profile(self, user_id: str) -> Optional[VAProfile]:
        """
        snap = self._db.collection("va_profiles").document(user_id).get()
        return _snap_to_va_profile(snap) if snap.exists else None
        """
        raise NotImplementedError

    def upsert_va_profile(self, user_id: str, **fields) -> VAProfile:
        """
        self._db.collection("va_profiles").document(user_id).set(
            {**fields, "updated_at": firestore.SERVER_TIMESTAMP},
            merge=True,
        )
        return self.get_va_profile(user_id)
        """
        raise NotImplementedError

    def list_va_profiles(
        self,
        search: Optional[str] = None,
        category: Optional[str] = None,
        available_only: bool = False,
    ) -> list[dict]:
        """
        # Firestore doesn't support LIKE queries; use search index (Algolia/Typesense)
        # or client-side filter for small datasets.
        query = self._db.collection("va_profiles")
        if available_only:
            query = query.where("availability", "==", "available")
        docs = query.get()
        # join with users collection manually or use a denormalized "display_name" field
        raise NotImplementedError
        """
        raise NotImplementedError

    def increment_profile_views(self, va_user_id: str) -> None:
        """
        from google.cloud.firestore import Increment
        self._db.collection("va_profiles").document(va_user_id).update({
            "profile_views": Increment(1),
        })
        """
        raise NotImplementedError

    # ── Resumes ──────────────────────────────────────────────────────────────

    def get_resume(self, user_id: str) -> Optional[Resume]:
        """
        snap = self._db.collection("resumes").document(user_id).get()
        return _snap_to_resume(snap) if snap.exists else None
        """
        raise NotImplementedError

    def upsert_resume(self, user_id: str, **fields) -> Resume:
        """
        self._db.collection("resumes").document(user_id).set(
            {**fields, "updated_at": firestore.SERVER_TIMESTAMP},
            merge=True,
        )
        return self.get_resume(user_id)
        """
        raise NotImplementedError

    # ── Matches ──────────────────────────────────────────────────────────────

    def create_match(self, va_id: str, bo_id: str, role_title: Optional[str], note: Optional[str]) -> Match:
        """
        doc_ref = self._db.collection("matches").document()
        doc_ref.set({
            "va_id": va_id, "bo_id": bo_id,
            "role_title": role_title, "note": note,
            "status": "pending",
            "created_at": firestore.SERVER_TIMESTAMP,
            "updated_at": firestore.SERVER_TIMESTAMP,
        })
        return _snap_to_match(doc_ref.get())
        """
        raise NotImplementedError

    def get_matches_for_user(self, user_id: str, status: Optional[str] = None) -> list[dict]:
        """
        # Firestore can't OR across fields in one query; run two queries and merge.
        va_q = self._db.collection("matches").where("va_id", "==", user_id)
        bo_q = self._db.collection("matches").where("bo_id", "==", user_id)
        if status:
            va_q = va_q.where("status", "==", status)
            bo_q = bo_q.where("status", "==", status)
        docs = [*va_q.get(), *bo_q.get()]
        # then join with users collection for names
        raise NotImplementedError
        """
        raise NotImplementedError

    def get_match(self, match_id: str) -> Optional[Match]:
        """
        snap = self._db.collection("matches").document(match_id).get()
        return _snap_to_match(snap) if snap.exists else None
        """
        raise NotImplementedError

    def update_match_status(self, match_id: str, status: str) -> Match:
        """
        self._db.collection("matches").document(match_id).update({
            "status": status,
            "updated_at": firestore.SERVER_TIMESTAMP,
        })
        return self.get_match(match_id)
        """
        raise NotImplementedError

    # ── Message Threads ──────────────────────────────────────────────────────

    def get_or_create_thread(self, va_id: str, bo_id: str) -> MessageThread:
        """
        docs = (
            self._db.collection("message_threads")
            .where("va_id", "==", va_id)
            .where("bo_id", "==", bo_id)
            .limit(1)
            .get()
        )
        if docs:
            return _snap_to_thread(docs[0])
        doc_ref = self._db.collection("message_threads").document()
        doc_ref.set({"va_id": va_id, "bo_id": bo_id, "last_message_at": None})
        return _snap_to_thread(doc_ref.get())
        """
        raise NotImplementedError

    def get_threads_for_user(self, user_id: str) -> list[dict]:
        """
        # Same OR-query limitation as matches — run two queries and merge.
        raise NotImplementedError
        """
        raise NotImplementedError

    def get_thread(self, thread_id: str) -> Optional[MessageThread]:
        """
        snap = self._db.collection("message_threads").document(thread_id).get()
        return _snap_to_thread(snap) if snap.exists else None
        """
        raise NotImplementedError

    # ── Messages ─────────────────────────────────────────────────────────────

    def send_message(self, thread_id: str, sender_id: str, content: str) -> Message:
        """
        doc_ref = self._db.collection("messages").document()
        now = firestore.SERVER_TIMESTAMP
        doc_ref.set({
            "thread_id": thread_id, "sender_id": sender_id,
            "content": content, "created_at": now, "read": False,
        })
        self._db.collection("message_threads").document(thread_id).update({
            "last_message_at": now,
        })
        return _snap_to_message(doc_ref.get())
        """
        raise NotImplementedError

    def get_messages(self, thread_id: str) -> list[Message]:
        """
        docs = (
            self._db.collection("messages")
            .where("thread_id", "==", thread_id)
            .order_by("created_at")
            .get()
        )
        return [_snap_to_message(d) for d in docs]
        """
        raise NotImplementedError

    def mark_messages_read(self, thread_id: str, reader_id: str) -> None:
        """
        docs = (
            self._db.collection("messages")
            .where("thread_id", "==", thread_id)
            .where("read", "==", False)
            .get()
        )
        batch = self._db.batch()
        for doc in docs:
            if doc.to_dict()["sender_id"] != reader_id:
                batch.update(doc.reference, {"read": True})
        batch.commit()
        """
        raise NotImplementedError

    # ── Notification Prefs ───────────────────────────────────────────────────

    def get_notification_prefs(self, user_id: str) -> NotificationPrefs:
        """
        snap = self._db.collection("notification_prefs").document(user_id).get()
        if snap.exists:
            return _snap_to_notif_prefs(snap)
        defaults = {"new_matches": True, "new_messages": True,
                    "profile_views": False, "weekly_digest": True}
        self._db.collection("notification_prefs").document(user_id).set(defaults)
        return _snap_to_notif_prefs(
            self._db.collection("notification_prefs").document(user_id).get()
        )
        """
        raise NotImplementedError

    def update_notification_prefs(self, user_id: str, **fields) -> NotificationPrefs:
        """
        self._db.collection("notification_prefs").document(user_id).set(fields, merge=True)
        return self.get_notification_prefs(user_id)
        """
        raise NotImplementedError

    # ── Dashboard Stats ──────────────────────────────────────────────────────

    def get_va_stats(self, user_id: str) -> dict:
        """
        # Aggregate from va_profiles (profile_views) and matches (counts).
        # Firestore doesn't do COUNT natively — keep a denormalized stats doc
        # or use a Cloud Function to maintain counters.
        raise NotImplementedError
        """
        raise NotImplementedError
