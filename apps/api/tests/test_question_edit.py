from uuid import uuid4

import pytest

from app.models import MembershipRole
from app.models.exam import ExamStatus
from app.schemas.content import ExamAssignRequest, QuestionPromptUpdate
from app.services.errors import ForbiddenError, NotFoundError
from app.services.permissions import QUESTIONS_EDIT_DENIED, can_edit_exam_questions
from tests.fakes import make_exam, make_membership, make_org, make_question, make_user
from tests.test_generation_flow import _exam_service


def test_can_edit_exam_questions_requires_owner_creator_and_unshared():
    owner_id = uuid4()
    assert (
        can_edit_exam_questions(
            exam_owner_user_id=owner_id,
            has_been_shared=False,
            actor_id=owner_id,
            role=MembershipRole.OWNER,
            exam_status=ExamStatus.READY,
        )
        is True
    )
    assert (
        can_edit_exam_questions(
            exam_owner_user_id=owner_id,
            has_been_shared=True,
            actor_id=owner_id,
            role=MembershipRole.OWNER,
            exam_status=ExamStatus.READY,
        )
        is False
    )
    assert (
        can_edit_exam_questions(
            exam_owner_user_id=owner_id,
            has_been_shared=False,
            actor_id=owner_id,
            role=MembershipRole.ADMIN,
            exam_status=ExamStatus.READY,
        )
        is False
    )
    assert (
        can_edit_exam_questions(
            exam_owner_user_id=uuid4(),
            has_been_shared=False,
            actor_id=owner_id,
            role=MembershipRole.OWNER,
            exam_status=ExamStatus.READY,
        )
        is False
    )
    assert (
        can_edit_exam_questions(
            exam_owner_user_id=owner_id,
            has_been_shared=False,
            actor_id=owner_id,
            role=MembershipRole.OWNER,
            exam_status=ExamStatus.GENERATING,
        )
        is False
    )


@pytest.mark.asyncio
async def test_owner_can_edit_question_prompt_before_share():
    org = make_org(is_personal=False, slug="edit-before-share")
    owner = make_user()
    exam = make_exam(org.id, owner.id, uuid4(), status=ExamStatus.READY)
    question = make_question(exam.id, prompt="Enunciado original")
    exam.questions = [question]
    service = _exam_service(org, exam=exam)
    service.repo.questions.append(question)

    detail = await service.update_question_prompt(
        exam.id,
        question.id,
        org.id,
        owner.id,
        MembershipRole.OWNER,
        QuestionPromptUpdate(prompt="  Enunciado corregido  "),
    )

    assert question.prompt == "Enunciado corregido"
    assert detail.can_edit_questions is True
    assert detail.has_been_shared is False
    assert detail.questions[0].prompt == "Enunciado corregido"


@pytest.mark.asyncio
async def test_owner_cannot_edit_question_prompt_after_share():
    org = make_org(is_personal=False, slug="edit-after-share")
    owner = make_user()
    exam = make_exam(
        org.id, owner.id, uuid4(), status=ExamStatus.READY, has_been_shared=True
    )
    question = make_question(exam.id, prompt="Congelado")
    exam.questions = [question]
    service = _exam_service(org, exam=exam)

    with pytest.raises(ForbiddenError, match="already been shared"):
        await service.update_question_prompt(
            exam.id,
            question.id,
            org.id,
            owner.id,
            MembershipRole.OWNER,
            QuestionPromptUpdate(prompt="No debería guardar"),
        )

    assert question.prompt == "Congelado"


@pytest.mark.asyncio
async def test_member_cannot_edit_question_prompt():
    org = make_org(is_personal=False, slug="member-edit")
    owner = make_user()
    member = make_user(email="member@example.com")
    exam = make_exam(org.id, owner.id, uuid4(), status=ExamStatus.READY)
    question = make_question(exam.id)
    exam.questions = [question]
    service = _exam_service(org, exam=exam)

    with pytest.raises(ForbiddenError) as exc:
        await service.update_question_prompt(
            exam.id,
            question.id,
            org.id,
            member.id,
            MembershipRole.MEMBER,
            QuestionPromptUpdate(prompt="Hack"),
        )

    assert str(exc.value) == QUESTIONS_EDIT_DENIED
    assert question.prompt == "¿Correcto?"


@pytest.mark.asyncio
async def test_admin_created_exam_is_not_editable_by_owner():
    org = make_org(is_personal=False, slug="admin-created")
    owner = make_user()
    admin = make_user(email="admin@example.com")
    exam = make_exam(org.id, admin.id, uuid4(), status=ExamStatus.READY)
    question = make_question(exam.id, prompt="Creada por admin")
    exam.questions = [question]
    service = _exam_service(org, exam=exam)

    with pytest.raises(ForbiddenError):
        await service.update_question_prompt(
            exam.id,
            question.id,
            org.id,
            owner.id,
            MembershipRole.OWNER,
            QuestionPromptUpdate(prompt="Owner override"),
        )

    assert question.prompt == "Creada por admin"


@pytest.mark.asyncio
async def test_assign_marks_exam_as_shared_and_blocks_further_edits():
    org = make_org(is_personal=False, slug="assign-freeze")
    owner = make_user()
    member = make_user(email="carlos@example.com", full_name="Carlos")
    exam = make_exam(org.id, owner.id, uuid4(), status=ExamStatus.READY)
    question = make_question(exam.id, prompt="Antes de asignar")
    exam.questions = [question]
    service = _exam_service(org, exam=exam)
    service.memberships.items = [
        make_membership(owner, org.id, MembershipRole.OWNER),
        make_membership(member, org.id, MembershipRole.MEMBER),
    ]
    service.repo.people = {owner.id: owner, member.id: member}

    await service.assign(
        exam.id,
        org.id,
        owner.id,
        MembershipRole.OWNER,
        ExamAssignRequest(user_ids=[member.id]),
    )

    assert exam.has_been_shared is True
    with pytest.raises(ForbiddenError, match="already been shared"):
        await service.update_question_prompt(
            exam.id,
            question.id,
            org.id,
            owner.id,
            MembershipRole.OWNER,
            QuestionPromptUpdate(prompt="Después de asignar"),
        )


@pytest.mark.asyncio
async def test_update_question_prompt_unknown_question():
    org = make_org(is_personal=False, slug="missing-question")
    owner = make_user()
    exam = make_exam(org.id, owner.id, uuid4(), status=ExamStatus.READY)
    exam.questions = [make_question(exam.id)]
    service = _exam_service(org, exam=exam)

    with pytest.raises(NotFoundError, match="Question not found"):
        await service.update_question_prompt(
            exam.id,
            uuid4(),
            org.id,
            owner.id,
            MembershipRole.OWNER,
            QuestionPromptUpdate(prompt="Missing"),
        )


@pytest.mark.asyncio
async def test_get_detail_exposes_can_edit_questions_flag():
    org = make_org(is_personal=False, slug="detail-flag")
    owner = make_user()
    exam = make_exam(org.id, owner.id, uuid4(), status=ExamStatus.READY)
    exam.questions = [make_question(exam.id)]
    service = _exam_service(org, exam=exam)

    detail = await service.get_detail(exam.id, org.id, owner.id, MembershipRole.OWNER)
    assert detail.can_edit_questions is True
    assert detail.has_been_shared is False

    exam.has_been_shared = True
    locked = await service.get_detail(exam.id, org.id, owner.id, MembershipRole.OWNER)
    assert locked.can_edit_questions is False
    assert locked.has_been_shared is True
