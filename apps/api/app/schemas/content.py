from datetime import date, datetime, timezone
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

from app.core.files import display_name, document_kind
from app.models.document import Document, DocumentStatus
from app.models.exam import Exam, ExamKind, ExamStatus, QuestionKind
from app.models.flashcard import Flashcard


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class DocumentCreate(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = "application/pdf"
    language: str = "auto"


class DocumentRead(ORMModel):
    id: UUID
    organization_id: UUID
    owner_user_id: UUID
    filename: str
    display_title: str | None = None
    content_type: str
    status: DocumentStatus
    language: str
    page_count: int | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
    cover_key: str | None = Field(default=None, exclude=True)

    @computed_field
    @property
    def title(self) -> str:
        return display_name(self.display_title, self.filename)

    @computed_field
    @property
    def has_cover(self) -> bool:
        return bool(self.cover_key)

    @computed_field
    @property
    def document_kind(self) -> str:
        return document_kind(self.content_type, self.filename)


class ExamGenerateRequest(BaseModel):
    document_id: UUID
    title: str | None = Field(default=None, max_length=240)
    kind: ExamKind = ExamKind.QUIZ
    question_count: int = Field(default=10, ge=1, le=50)
    allow_pdf_download: bool = False


class ExamCreate(ExamGenerateRequest):
    """Backwards-compatible alias used by older clients."""


class ExamRead(ORMModel):
    id: UUID
    organization_id: UUID
    owner_user_id: UUID
    document_id: UUID | None
    title: str
    kind: ExamKind
    status: ExamStatus
    time_limit_minutes: int | None
    question_count: int = 0
    generated_count: int = 0
    credit_cost: int = 0
    error_message: str | None = None
    created_at: datetime
    document_title: str | None = None
    document_kind: str | None = None
    has_cover: bool = False
    attempt_count: int = 0
    last_score: float | None = None
    last_attempt_at: datetime | None = None
    assigned_to_me: bool = False
    assignment_status: str | None = None
    assignment_count: int = 0
    assignment_completed_count: int = 0
    can_assign: bool = False
    allow_pdf_download: bool = False
    can_download_pdf: bool = False
    has_been_shared: bool = False
    can_edit_questions: bool = False

    @field_validator("has_been_shared", "can_edit_questions", mode="before")
    @classmethod
    def _bool_flags(cls, value: object) -> bool:
        return bool(value)


def exam_read(
    exam: Exam,
    document: Document | None = None,
    *,
    attempt_count: int = 0,
    last_score: float | None = None,
    last_attempt_at: datetime | None = None,
    assigned_to_me: bool = False,
    assignment_status: str | None = None,
    assignment_count: int = 0,
    assignment_completed_count: int = 0,
    can_assign: bool = False,
    can_download_pdf: bool = False,
    can_edit_questions: bool = False,
) -> ExamRead:
    payload = ExamRead.model_validate(exam)
    updates: dict = {
        "attempt_count": attempt_count,
        "last_score": last_score,
        "last_attempt_at": last_attempt_at,
        "assigned_to_me": assigned_to_me,
        "assignment_status": assignment_status,
        "assignment_count": assignment_count,
        "assignment_completed_count": assignment_completed_count,
        "can_assign": can_assign,
        "can_download_pdf": can_download_pdf,
        "has_been_shared": bool(getattr(exam, "has_been_shared", False)),
        "can_edit_questions": can_edit_questions,
    }
    if document is not None:
        updates.update(
            {
                "document_title": display_name(document.display_title, document.filename),
                "document_kind": document_kind(document.content_type, document.filename),
                "has_cover": bool(document.cover_key),
            }
        )
    return payload.model_copy(update=updates)


class QuestionPublic(ORMModel):
    id: UUID
    prompt: str
    kind: QuestionKind = QuestionKind.SINGLE_CHOICE
    options: list[str]
    difficulty: str
    position: int = 0

    @field_validator("kind", mode="before")
    @classmethod
    def _parse_kind(cls, value: object) -> QuestionKind:
        return QuestionKind.parse(value)


class AttemptSummary(BaseModel):
    id: UUID
    exam_id: UUID
    score: float
    completed_at: datetime


class AssignmentRead(BaseModel):
    id: UUID
    user_id: UUID
    email: str
    full_name: str
    status: str
    completed_at: datetime | None = None
    last_score: float | None = None
    last_attempt_id: UUID | None = None


class ExamDetail(ExamRead):
    questions: list[QuestionPublic] = []
    attempts: list[AttemptSummary] = []
    assignments: list[AssignmentRead] = []
    assigned_group_ids: list[UUID] = []


class ExamAssignRequest(BaseModel):
    user_ids: list[UUID] = Field(default_factory=list)
    group_ids: list[UUID] = Field(default_factory=list)
    all_members: bool = False


class ExamSettingsUpdate(BaseModel):
    allow_pdf_download: bool


class QuestionPromptUpdate(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)


class AttemptSubmit(BaseModel):
    answers: dict[str, int | list[int]] = Field(default_factory=dict)


class EvidenceRead(BaseModel):
    quote: str
    document_id: UUID | None = None
    document_title: str | None = None
    page_start: int | None = None
    page_end: int | None = None
    chapter: str | None = None
    section: str | None = None
    confidence: float = 0.0
    relevance: float | None = None
    model: str | None = None
    generated_at: datetime | None = None
    verified: bool = True
    source: str | None = None


class QuestionResult(BaseModel):
    question_id: UUID
    prompt: str
    kind: QuestionKind = QuestionKind.SINGLE_CHOICE
    options: list[str]
    selected_index: int | None = None
    selected_indices: list[int] = Field(default_factory=list)
    correct_index: int
    correct_indices: list[int] = Field(default_factory=list)
    explanation: str | None
    is_correct: bool
    evidence: EvidenceRead | None = None


class AttemptRead(BaseModel):
    id: UUID
    exam_id: UUID
    user_id: UUID
    full_name: str = ""
    email: str = ""
    is_own: bool = True
    score: float
    completed_at: datetime
    results: list[QuestionResult] = []


class ProgressAttempt(BaseModel):
    id: UUID
    exam_id: UUID
    exam_title: str
    score: float
    completed_at: datetime


class WeakExamRead(BaseModel):
    exam_id: UUID
    exam_title: str
    average_score: float
    attempt_count: int


class KindAccuracyRead(BaseModel):
    kind: QuestionKind
    correct: int
    total: int
    accuracy: float | None = None


class ProgressRead(BaseModel):
    attempt_count: int
    exams_taken: int
    average_score: float | None
    best_score: float | None
    last_score: float | None
    recent: list[ProgressAttempt] = []
    trend: list[ProgressAttempt] = []
    weak_exams: list[WeakExamRead] = []
    kind_accuracy: list[KindAccuracyRead] = []
    study_streak_days: int = 0
    flashcard_count: int = 0
    flashcard_due: int = 0
    flashcard_reviewed: int = 0
    flashcard_mastered: int = 0
    flashcard_last_reviewed_at: datetime | None = None
    study_dates: list[date] = Field(default_factory=list, exclude=True)


class MemberAssignmentProgress(BaseModel):
    exam_id: UUID
    exam_title: str
    status: str
    last_score: float | None = None
    last_attempt_id: UUID | None = None
    completed_at: datetime | None = None


class MemberProgressRead(BaseModel):
    user_id: UUID
    full_name: str
    email: str
    role: str
    attempt_count: int
    exams_taken: int
    average_score: float | None
    best_score: float | None
    last_score: float | None
    assigned_count: int = 0
    assigned_pending_count: int = 0
    recent: list[ProgressAttempt] = []
    assignments: list[MemberAssignmentProgress] = []


class TeamMemberAnalytics(BaseModel):
    user_id: UUID
    full_name: str
    email: str
    role: str
    attempt_count: int
    exams_taken: int
    average_score: float | None
    assigned_count: int
    assigned_pending_count: int


class TeamExamAnalytics(BaseModel):
    exam_id: UUID
    title: str
    assigned_count: int
    completed_count: int
    average_score: float | None


class TeamRecentAttempt(BaseModel):
    id: UUID
    exam_id: UUID
    exam_title: str
    user_id: UUID
    full_name: str
    score: float
    completed_at: datetime


class TeamAnalyticsRead(BaseModel):
    member_count: int
    attempt_count: int
    exams_taken: int
    assigned_count: int
    completed_count: int
    pending_count: int
    completion_rate: float | None
    average_score: float | None
    best_score: float | None
    members: list[TeamMemberAnalytics] = []
    exams: list[TeamExamAnalytics] = []
    recent: list[TeamRecentAttempt] = []


class FlashcardCreate(BaseModel):
    front: str
    back: str
    document_id: UUID | None = None


class FlashcardGenerateRequest(BaseModel):
    document_id: UUID
    card_count: int = Field(default=20, ge=20, le=40)


class FlashcardRead(ORMModel):
    id: UUID
    organization_id: UUID
    owner_user_id: UUID
    document_id: UUID | None
    front: str
    back: str
    interval_days: int
    ease_factor: float
    repetitions: int
    next_review_at: datetime | None
    last_reviewed_at: datetime | None = None
    created_at: datetime
    document_title: str | None = None
    document_kind: str | None = None
    has_cover: bool = False
    is_due: bool = False


def flashcard_read(card: Flashcard, document: Document | None = None) -> FlashcardRead:
    now = datetime.now(timezone.utc)
    payload = FlashcardRead.model_validate(card)
    updates: dict = {
        "is_due": card.next_review_at is None or card.next_review_at <= now,
        "last_reviewed_at": card.last_reviewed_at,
    }
    if document is not None:
        updates.update(
            {
                "document_title": display_name(document.display_title, document.filename),
                "document_kind": document_kind(document.content_type, document.filename),
                "has_cover": bool(document.cover_key),
            }
        )
    return payload.model_copy(update=updates)


class FlashcardDeckRead(BaseModel):
    document_id: UUID | None
    document_title: str
    document_kind: str | None = None
    has_cover: bool = False
    card_count: int
    due_count: int
    last_reviewed_at: datetime | None = None


class FlashcardProgress(BaseModel):
    flashcard_count: int
    flashcard_due: int
    flashcard_reviewed: int
    flashcard_mastered: int = 0
    flashcard_last_reviewed_at: datetime | None = None
    study_dates: list[date] = Field(default_factory=list, exclude=True)


class FlashcardReviewRequest(BaseModel):
    quality: int = Field(ge=0, le=5)


class GenerationJobRead(ORMModel):
    id: UUID
    organization_id: UUID
    document_id: UUID
    kind: str
    status: str
    credit_cost: int
    item_count: int
    result_id: UUID | None
    error_message: str | None
    created_at: datetime


class CreditBalanceRead(BaseModel):
    organization_id: UUID
    balance: int
    plan: str
    plan_sku: str | None = None
    plan_renews_at: datetime | None = None
    monthly_credits: int | None = None


class PackPriceRead(BaseModel):
    provider: str
    amount: int
    currency: str


class CreditPackRead(BaseModel):
    id: str
    credits: int
    prices: list[PackPriceRead]


class SubscriptionPlanRead(BaseModel):
    id: str
    tier: str
    monthly_credits: int
    seats: int | None = None
    personal_only: bool
    available: bool
    prices: list[PackPriceRead]


class SubscriptionRead(BaseModel):
    plan: str
    sku: str | None = None
    renews_at: datetime | None = None
    monthly_credits: int | None = None
    cancelable: bool = False


class PaymentProviderRead(BaseModel):
    id: str
    label: str
    recommended: bool
    currencies: list[str]


class BillingCatalogRead(BaseModel):
    billing_country: str
    default_provider: str | None
    can_purchase: bool
    is_personal: bool = True
    subscription: SubscriptionRead | None = None
    providers: list[PaymentProviderRead]
    plans: list[SubscriptionPlanRead] = []
    packs: list[CreditPackRead]


class CheckoutStartRequest(BaseModel):
    pack_id: str | None = Field(default=None, max_length=32)
    plan_id: str | None = Field(default=None, max_length=32)
    provider: str | None = Field(default=None, max_length=32)

    @model_validator(mode="after")
    def require_sku(self):
        if bool(self.pack_id) == bool(self.plan_id):
            raise ValueError("Provide pack_id or plan_id")
        return self


class CheckoutRead(ORMModel):
    id: UUID
    provider: str
    kind: str = "pack"
    pack_id: str
    credits: int
    amount: int
    currency: str
    status: str
    checkout_url: str | None
    created_at: datetime
    completed_at: datetime | None = None


class BillingCountryUpdate(BaseModel):
    billing_country: str = Field(min_length=2, max_length=2)


class CreditTransactionRead(ORMModel):
    id: UUID
    amount: int
    reason: str
    balance_after: int
    created_at: datetime
