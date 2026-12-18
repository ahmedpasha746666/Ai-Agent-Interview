import json

from sqlalchemy import (
    create_engine,
    String,
    Text,
    Float,
    Integer,
    select
)

from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    sessionmaker
)

from config import DATABASE_URL

from schemas.voice_pipeline import VoiceTurnRecord


class VoiceBase(DeclarativeBase):

    pass


class VoiceTurn(VoiceBase):

    __tablename__ = "voice_turns"

    turn_id: Mapped[str] = mapped_column(

        String(36),

        primary_key=True
    )

    execution_id: Mapped[str] = mapped_column(

        String(36),

        index=True
    )

    question_id: Mapped[str] = mapped_column(

        String(36),

        index=True
    )

    question_kind: Mapped[str] = mapped_column(
        String(30)
    )

    input_mode: Mapped[str] = mapped_column(
        String(20)
    )

    status: Mapped[str] = mapped_column(
        String(40)
    )

    audio_path: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    audio_duration: Mapped[float] = mapped_column(
        Float,
        default=0.0
    )

    detected_speech_seconds: Mapped[float] = (
        mapped_column(
            Float,
            default=0.0
        )
    )

    stop_reason: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    original_transcript: Mapped[str | None] = (
        mapped_column(
            Text,
            nullable=True
        )
    )

    confirmed_transcript: Mapped[str | None] = (
        mapped_column(
            Text,
            nullable=True
        )
    )

    retry_count: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    latency_json: Mapped[str] = mapped_column(
        Text
    )

    created_at: Mapped[str] = mapped_column(
        String(50)
    )


class VoiceRepository:

    def __init__(self):

        self.engine = create_engine(
            DATABASE_URL
        )

        self.SessionLocal = sessionmaker(

            bind=self.engine,

            expire_on_commit=False
        )

        VoiceBase.metadata.create_all(
            self.engine
        )

    # ======================================
    # Save or Update Voice Turn
    # ======================================

    def save_turn(
        self,
        record: VoiceTurnRecord
    ):

        data = record.model_dump(

            mode="json",

            exclude={"latency"}
        )

        data["latency_json"] = (
            record.latency.model_dump_json()
        )

        with self.SessionLocal.begin() as session:

            session.merge(
                VoiceTurn(**data)
            )

    # ======================================
    # Get Interview Voice History
    # ======================================

    def get_history(
        self,
        execution_id: str
    ) -> list[dict]:

        with self.SessionLocal() as session:

            statement = (

                select(VoiceTurn)

                .where(

                    VoiceTurn.execution_id

                    == execution_id
                )

                .order_by(
                    VoiceTurn.created_at
                )
            )

            records = session.scalars(
                statement
            ).all()

            results = []

            for record in records:

                results.append({

                    "turn_id": record.turn_id,

                    "execution_id": record.execution_id,

                    "question_id": record.question_id,

                    "question_kind": record.question_kind,

                    "input_mode": record.input_mode,

                    "status": record.status,

                    "audio_path": record.audio_path,

                    "audio_duration": record.audio_duration,

                    "stop_reason": record.stop_reason,

                    "retry_count": record.retry_count,
                    "original_transcript": record.original_transcript,

                    "latency": json.loads(
                        record.latency_json
                    ),

                    "created_at": record.created_at
                })

            return results

    # ======================================
    # Voice Performance Statistics
    # ======================================

    def get_statistics(
        self,
        execution_id: str
    ) -> dict:

        history = self.get_history(
            execution_id
        )

        completed = [

            item

            for item in history

            if item["status"] == "submitted"
        ]

        voice_turns = [

            item

            for item in completed

            if item["input_mode"] == "voice"
        ]

        def average(records, key):

            if not records:

                return 0.0

            return round(

                sum(

                    item["latency"].get(
                        key, 0
                    )

                    for item in records
                )

                / len(records),

                3
            )

        return {

            "total_turn_records": len(history),

            "submitted_turns": len(completed),

            "voice_answers": len(voice_turns),

            "text_answers": sum(

                item["input_mode"] == "text"

                for item in completed
            ),

            "total_audio_seconds": round(

                sum(

                    item["audio_duration"]

                    for item in voice_turns
                ),

                2
            ),

            "average_tts_seconds": average(

                completed,

                "tts_seconds"
            ),

            "average_stt_seconds": average(

                voice_turns,

                "stt_seconds"
            ),

            "average_agent_seconds": average(

                completed,

                "agent_seconds"
            ),

            "average_turn_seconds": average(

                completed,

                "total_seconds"
            ),

            "unconfirmed_submissions": sum(

                item["status"] in {

                    "submitting",

                    "submission_unknown"
                }

                for item in history
            )
        }

    # ======================================
    # Close Database Resources
    # ======================================

    def close(self):

        self.engine.dispose()