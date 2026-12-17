from pathlib import Path

from schemas.report import InterviewReport


class JSONReportGenerator:

    @staticmethod
    def generate(
        report: InterviewReport,
        output_path: Path
    ) -> Path:

        output_path = Path(output_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary_path = output_path.with_suffix(
            ".json.tmp"
        )

        try:

            temporary_path.write_text(

                report.model_dump_json(indent=4),

                encoding="utf-8"
            )

            temporary_path.replace(
                output_path
            )

        finally:

            temporary_path.unlink(
                missing_ok=True
            )

        return output_path