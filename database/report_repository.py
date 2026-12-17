from sqlalchemy import (
    create_engine,
    String,
    Text,
    Float,
    select
)

from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    sessionmaker
)

from config import DATABASE_URL

from schemas.report import InterviewReport


class ReportBase(DeclarativeBase):

    pass


class ReportRecord(ReportBase):

    __tablename__ = "interview_reports"

    report_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True
    )

    evaluation_id: Mapped[str] = mapped_column(
        String(36),
        index=True
    )

    execution_id: Mapped[str] = mapped_column(
        String(36),
        index=True
    )

    interview_id: Mapped[str] = mapped_column(
        String(36),
        index=True
    )

    session_id: Mapped[str] = mapped_column(
        String(36),
        index=True
    )

    candidate_name: Mapped[str] = mapped_column(
        Text
    )

    job_title: Mapped[str] = mapped_column(
        Text
    )

    overall_score: Mapped[float | None] = (
        mapped_column(
            Float,
            nullable=True
        )
    )

    feedback_source: Mapped[str] = mapped_column(
        String(30)
    )

    evaluation_status: Mapped[str] = mapped_column(
        String(30)
    )

    pdf_path: Mapped[str] = mapped_column(
        Text
    )

    json_path: Mapped[str] = mapped_column(
        Text
    )

    created_at: Mapped[str] = mapped_column(
        String(50)
    )


class ReportRepository:

    def __init__(self):

        self.engine = create_engine(
            DATABASE_URL
        )

        self.SessionLocal = sessionmaker(

            bind=self.engine,

            expire_on_commit=False
        )

        ReportBase.metadata.create_all(
            self.engine
        )

    # ======================================
    # Save Generated Report
    # ======================================

    def save_report(
        self,
        report: InterviewReport,
        pdf_path,
        json_path
    ):

        record = ReportRecord(

            report_id=report.report_id,

            evaluation_id=report.evaluation_id,

            execution_id=report.execution_id,

            interview_id=report.interview_id,

            session_id=report.session_id,

            candidate_name=report.candidate_name,

            job_title=report.job_title,

            overall_score=report.overall_score,

            feedback_source=report.feedback_source,

            evaluation_status=report.evaluation_status,

            pdf_path=str(pdf_path),

            json_path=str(json_path),

            created_at=report.created_at.isoformat()
        )

        with self.SessionLocal.begin() as session:

            session.add(record)

    # ======================================
    # Convert Database Record
    # ======================================

    @staticmethod
    def serialize(record):

        return {

            column.name: getattr(
                record,
                column.name
            )

            for column
            in ReportRecord.__table__.columns
        }

    # ======================================
    # List Report History
    # ======================================

    def list_reports(
        self,
        execution_id=None,
        session_id=None
    ):

        with self.SessionLocal() as session:

            statement = select(
                ReportRecord
            )

            if execution_id:

                statement = statement.where(
                    ReportRecord.execution_id
                    == execution_id
                )

            if session_id:

                statement = statement.where(
                    ReportRecord.session_id
                    == session_id
                )

            statement = statement.order_by(
                ReportRecord.created_at.desc()
            )

            records = session.scalars(
                statement
            ).all()

            return [
                self.serialize(record)
                for record in records
            ]

    # ======================================
    # Retrieve Individual Report
    # ======================================

    def get_report(self, report_id):

        with self.SessionLocal() as session:

            record = session.get(
                ReportRecord,
                report_id
            )

            if record is None:

                return None

            return self.serialize(record)

    # ======================================
    # Close Database Resources
    # ======================================

    def close(self):

        self.engine.dispose()