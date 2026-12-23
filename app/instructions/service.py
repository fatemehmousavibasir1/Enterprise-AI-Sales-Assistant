
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import AgentInstruction


class InstructionServiceError(Exception):
    pass


class InstructionService:

    @staticmethod
    def list_instructions(
        db: Session,
        active_only: bool = False,
    ) -> list[AgentInstruction]:

        query = select(AgentInstruction).order_by(
            AgentInstruction.priority.asc(),
            AgentInstruction.id.asc(),
        )

        if active_only:
            query = query.where(
                AgentInstruction.is_active.is_(True)
            )

        return list(db.scalars(query).all())

    @staticmethod
    def create_instruction(
        db: Session,
        title: str,
        instruction: str,
        priority: int,
        user_id: int,
    ) -> AgentInstruction:

        title = title.strip()
        instruction = instruction.strip()

        if not title:
            raise InstructionServiceError(
                "عنوان دستورالعمل الزامی است."
            )

        if not instruction:
            raise InstructionServiceError(
                "متن دستورالعمل الزامی است."
            )

        if len(title) > 200:
            raise InstructionServiceError(
                "عنوان حداکثر می‌تواند ۲۰۰ کاراکتر باشد."
            )

        if len(instruction) > 3000:
            raise InstructionServiceError(
                "متن دستورالعمل حداکثر می‌تواند ۳۰۰۰ کاراکتر باشد."
            )

        item = AgentInstruction(
            title=title,
            instruction=instruction,
            priority=priority,
            is_active=True,
            created_by=user_id,
        )

        db.add(item)
        db.commit()
        db.refresh(item)

        return item

    @staticmethod
    def update_instruction(
        db: Session,
        instruction_id: int,
        title: str,
        instruction: str,
        priority: int,
        is_active: bool,
        user_id: int,
    ) -> AgentInstruction:

        item = db.get(AgentInstruction, instruction_id)

        if item is None:
            raise InstructionServiceError(
                "دستورالعمل موردنظر پیدا نشد."
            )

        title = title.strip()
        instruction = instruction.strip()

        if not title or not instruction:
            raise InstructionServiceError(
                "عنوان و متن دستورالعمل الزامی هستند."
            )

        if len(title) > 200 or len(instruction) > 3000:
            raise InstructionServiceError(
                "طول عنوان یا متن دستورالعمل بیش از حد مجاز است."
            )

        item.title = title
        item.instruction = instruction
        item.priority = priority
        item.is_active = is_active
        item.updated_by = user_id

        db.commit()
        db.refresh(item)

        return item

    @staticmethod
    def deactivate_instruction(
        db: Session,
        instruction_id: int,
        user_id: int,
    ) -> AgentInstruction:

        item = db.get(AgentInstruction, instruction_id)

        if item is None:
            raise InstructionServiceError(
                "دستورالعمل موردنظر پیدا نشد."
            )

        item.is_active = False
        item.updated_by = user_id

        db.commit()
        db.refresh(item)

        return item
