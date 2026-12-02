from uuid import UUID

from app.models import MembershipRole
from app.models.exam import ExamStatus
from app.services.errors import ForbiddenError

AUTHOR_ROLES = {MembershipRole.OWNER, MembershipRole.ADMIN}
ATTEMPT_ROLES = {MembershipRole.OWNER, MembershipRole.ADMIN, MembershipRole.MEMBER}

AUTHOR_DENIED = "Solo el propietario o un administrador puede subir documentos o crear evaluaciones."
QUESTIONS_EDIT_DENIED = (
    "Questions cannot be edited because the exam has already been shared "
    "or the current user lacks the required permissions."
)


def can_author_content(role: MembershipRole) -> bool:
    return role in AUTHOR_ROLES


def require_author(role: MembershipRole) -> None:
    if not can_author_content(role):
        raise ForbiddenError(AUTHOR_DENIED)


def can_edit_exam_questions(
    *,
    exam_owner_user_id: UUID,
    has_been_shared: bool,
    actor_id: UUID,
    role: MembershipRole,
    exam_status: ExamStatus | None = None,
) -> bool:
    """Owner-created, unshared exams only; prompt text edits by the workspace owner."""
    if exam_status is not None and exam_status != ExamStatus.READY:
        return False
    return (
        role == MembershipRole.OWNER
        and exam_owner_user_id == actor_id
        and not has_been_shared
    )


def require_edit_exam_questions(
    *,
    exam_owner_user_id: UUID,
    has_been_shared: bool,
    actor_id: UUID,
    role: MembershipRole,
    exam_status: ExamStatus | None = None,
) -> None:
    if not can_edit_exam_questions(
        exam_owner_user_id=exam_owner_user_id,
        has_been_shared=has_been_shared,
        actor_id=actor_id,
        role=role,
        exam_status=exam_status,
    ):
        raise ForbiddenError(QUESTIONS_EDIT_DENIED)
