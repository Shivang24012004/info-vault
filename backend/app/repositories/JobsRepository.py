import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.Jobs import Jobs


class JobsRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, job: Jobs) -> Jobs:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_by_id(self, job_id: uuid.UUID) -> Jobs | None:
        statement = select(Jobs).where(
            Jobs.id == job_id,
            Jobs.deleted_at.is_(None),
        )
        return self.db.scalar(statement)

    def update(self, job: Jobs) -> Jobs:
        self.db.commit()
        self.db.refresh(job)
        return job
