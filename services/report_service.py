import shutil

from pathlib import Path

from uuid import UUID

from config import REPORTS_DIR

from llm import LLMService

from schemas.report import InterviewReport

from schemas.evaluation import InterviewEvaluation

from agents.feedback_agent import FeedbackAgent

from services.report_data_service import (
    ReportDataService
)

from reports.json_generator import (
    JSONReportGenerator
)

from reports.pdf_generator import (
    PDFReportGenerator
)

from database.report_repository import (
    ReportRepository
)


class ReportService:

    def __init__(
        self,
        llm: LLMService | None = None
    ):

        self.data_service = ReportDataService()

        self.feedback_agent = FeedbackAgent(llm)

        self.json_generator = JSONReportGenerator()

        self.pdf_generator = PDFReportGenerator()

        self.repository = ReportRepository()

    # ======================================
    # Generate Complete Report
    # ======================================

    def generate_report(
        self,
        evaluation: InterviewEvaluation
    ):

        print(
            "\n[1/5] Collecting interview data..."
        )

        data = self.data_service.collect(
            evaluation
        )

        print(
            "[2/5] Generating personalized feedback..."
        )

        feedback, feedback_source = (
            self.feedback_agent.generate_feedback(
                data
            )
        )

        report = InterviewReport(

            **data,

            personalized_feedback=feedback,

            feedback_source=feedback_source
        )

        directory = (

            REPORTS_DIR

            / str(UUID(report.session_id))

            / str(UUID(report.interview_id))

            / str(UUID(report.execution_id))

            / str(UUID(report.report_id))
        )

        directory.mkdir(
            parents=True,
            exist_ok=False
        )

        pdf_path = directory / (
            "interview_report.pdf"
        )

        json_path = directory / (
            "interview_report.json"
        )

        try:

            print(
                "[3/5] Generating JSON report..."
            )

            self.json_generator.generate(
                report,
                json_path
            )

            print(
                "[4/5] Generating PDF report..."
            )

            self.pdf_generator.generate(
                report,
                pdf_path
            )

        except Exception:

            shutil.rmtree(
                directory,
                ignore_errors=True
            )

            raise

        print(
            "[5/5] Saving report history..."
        )

        try:

            self.repository.save_report(

                report,

                pdf_path,

                json_path
            )

        except Exception:

            print(
                "Report files were generated, "
                "but database registration failed."
            )

            print("PDF:", pdf_path)

            print("JSON:", json_path)

            raise

        return {

            "report": report,

            "report_id": report.report_id,

            "pdf_path": str(pdf_path),

            "json_path": str(json_path),

            "feedback_source": feedback_source
        }

    # ======================================
    # List Report History
    # ======================================

    def list_reports(
        self,
        execution_id=None,
        session_id=None
    ):

        return self.repository.list_reports(

            execution_id=execution_id,

            session_id=session_id
        )

    # ======================================
    # Validate Stored Report Path
    # ======================================

    @staticmethod
    def validate_path(path):

        root = REPORTS_DIR.resolve()

        path = Path(path).resolve()

        if not path.is_relative_to(root):

            raise ValueError(
                "Invalid report storage path."
            )

        if not path.is_file():

            raise FileNotFoundError(
                "Report file is unavailable."
            )

        return path

    # ======================================
    # Load Existing JSON Report
    # ======================================

    def load_report(self, report_id):

        report_id = str(UUID(report_id))

        record = self.repository.get_report(
            report_id
        )

        if record is None:

            raise ValueError(
                "Report not found."
            )

        path = self.validate_path(
            record["json_path"]
        )

        report = (
            InterviewReport.model_validate_json(
                path.read_text(
                    encoding="utf-8"
                )
            )
        )

        if report.report_id != report_id:

            raise ValueError(
                "Report identity mismatch."
            )

        return report

    # ======================================
    # Retrieve Report File Paths
    # ======================================

    def get_report_paths(self, report_id):

        record = self.repository.get_report(
            str(UUID(report_id))
        )

        if record is None:

            raise ValueError(
                "Report not found."
            )

        return {

            "pdf_path": str(
                self.validate_path(
                    record["pdf_path"]
                )
            ),

            "json_path": str(
                self.validate_path(
                    record["json_path"]
                )
            )
        }

    # ======================================
    # Close Database Resources
    # ======================================

    def close(self):

        self.repository.close()