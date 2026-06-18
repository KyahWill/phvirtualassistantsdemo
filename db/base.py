from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class User:
    id: str
    email: str
    password_hash: Optional[str]
    full_name: Optional[str]
    role: Optional[str]        # 'va' | 'bo', set during onboarding
    first_name: Optional[str]
    last_name: Optional[str]
    company: Optional[str]
    timezone: str
    created_at: str
    google_id: Optional[str] = None


@dataclass
class VAProfile:
    id: str
    user_id: str
    title: Optional[str]
    rate_per_hour: Optional[float]
    skills: list[str]
    availability: str          # 'available' | 'busy'
    bio: Optional[str]
    portfolio: list            # list of {title, url, description}
    profile_views: int
    updated_at: str


@dataclass
class Resume:
    id: str
    user_id: str
    basics: dict               # {name, title, bio, location, email, phone}
    experience: list           # [{company, role, start, end, bullets}]
    education: list            # [{school, degree, year}]
    skills: list[str]
    certifications: list       # [{name, issuer, year}]
    updated_at: str


@dataclass
class Match:
    id: str
    va_id: str
    bo_id: str
    role_title: Optional[str]
    note: Optional[str]        # message from BO when requesting
    status: str                # 'pending' | 'accepted' | 'declined'
    created_at: str
    updated_at: str


@dataclass
class MessageThread:
    id: str
    va_id: str
    bo_id: str
    last_message_at: Optional[str]


@dataclass
class Message:
    id: str
    thread_id: str
    sender_id: str
    content: str
    created_at: str
    read: bool


@dataclass
class NotificationPrefs:
    user_id: str
    new_matches: bool
    new_messages: bool
    profile_views: bool
    weekly_digest: bool


class Database(ABC):
    # ── Users ────────────────────────────────────────────────────────────────

    @abstractmethod
    def create_user(self, email: str, password_hash: str, full_name: Optional[str]) -> User: ...

    @abstractmethod
    def get_user_by_email(self, email: str) -> Optional[User]: ...

    @abstractmethod
    def get_user_by_id(self, user_id: str) -> Optional[User]: ...

    @abstractmethod
    def get_user_by_google_id(self, google_id: str) -> Optional[User]: ...

    @abstractmethod
    def create_google_user(self, email: str, full_name: str, google_id: str) -> User: ...

    @abstractmethod
    def update_user(self, user_id: str, **fields) -> User: ...

    @abstractmethod
    def delete_user(self, user_id: str) -> None: ...

    # ── Sessions ─────────────────────────────────────────────────────────────

    @abstractmethod
    def create_session(self, user_id: str) -> str: ...   # returns opaque token

    @abstractmethod
    def get_session_user_id(self, token: str) -> Optional[str]: ...

    @abstractmethod
    def delete_session(self, token: str) -> None: ...

    @abstractmethod
    def delete_all_sessions(self, user_id: str) -> None: ...

    # ── VA Profiles ──────────────────────────────────────────────────────────

    @abstractmethod
    def get_va_profile(self, user_id: str) -> Optional[VAProfile]: ...

    @abstractmethod
    def upsert_va_profile(self, user_id: str, **fields) -> VAProfile: ...

    @abstractmethod
    def list_va_profiles(
        self,
        search: Optional[str] = None,
        category: Optional[str] = None,
        available_only: bool = False,
    ) -> list[dict]: ...   # enriched with user.first_name / user.last_name

    @abstractmethod
    def increment_profile_views(self, va_user_id: str) -> None: ...

    # ── Resumes ──────────────────────────────────────────────────────────────

    @abstractmethod
    def get_resume(self, user_id: str) -> Optional[Resume]: ...

    @abstractmethod
    def upsert_resume(self, user_id: str, **fields) -> Resume: ...

    # ── Matches ──────────────────────────────────────────────────────────────

    @abstractmethod
    def create_match(self, va_id: str, bo_id: str, role_title: Optional[str], note: Optional[str]) -> Match: ...

    @abstractmethod
    def get_matches_for_user(self, user_id: str, status: Optional[str] = None) -> list[dict]: ...

    @abstractmethod
    def get_match(self, match_id: str) -> Optional[Match]: ...

    @abstractmethod
    def update_match_status(self, match_id: str, status: str) -> Match: ...

    # ── Message Threads ──────────────────────────────────────────────────────

    @abstractmethod
    def get_or_create_thread(self, va_id: str, bo_id: str) -> MessageThread: ...

    @abstractmethod
    def get_threads_for_user(self, user_id: str) -> list[dict]: ...   # enriched

    @abstractmethod
    def get_thread(self, thread_id: str) -> Optional[MessageThread]: ...

    # ── Messages ─────────────────────────────────────────────────────────────

    @abstractmethod
    def send_message(self, thread_id: str, sender_id: str, content: str) -> Message: ...

    @abstractmethod
    def get_messages(self, thread_id: str) -> list[Message]: ...

    @abstractmethod
    def mark_messages_read(self, thread_id: str, reader_id: str) -> None: ...

    # ── Notification Prefs ───────────────────────────────────────────────────

    @abstractmethod
    def get_notification_prefs(self, user_id: str) -> NotificationPrefs: ...

    @abstractmethod
    def update_notification_prefs(self, user_id: str, **fields) -> NotificationPrefs: ...

    # ── Dashboard Stats ──────────────────────────────────────────────────────

    @abstractmethod
    def get_va_stats(self, user_id: str) -> dict: ...
    """
    Returns:
      profile_views, match_requests (total), active_clients (accepted matches),
      pending_requests, profile_strength (0-100)
    """
