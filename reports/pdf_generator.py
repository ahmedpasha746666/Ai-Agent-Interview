from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors

from reportlab.lib.pagesizes import A4

from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)

from reportlab.lib.units import mm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    LongTable,
    PageBreak
)

from config import REPORT_ORGANIZATION_NAME

from schemas.report import InterviewReport


class PDFReportGenerator:

    def __init__(self):

        self.navy = colors.HexColor("#142B46")

        self.blue = colors.HexColor("#2563EB")

        self.green = colors.HexColor("#15803D")

        self.light = colors.HexColor("#F1F5F9")

        self.gray = colors.HexColor("#475569")

        self.styles = getSampleStyleSheet()

        self.styles.add(
            ParagraphStyle(
                name="ReportTitle",
                fontName="Helvetica-Bold",
                fontSize=24,
                leading=29,
                textColor=self.navy,
                spaceAfter=14
            )
        )

        self.styles.add(
            ParagraphStyle(
                name="ReportHeading",
                fontName="Helvetica-Bold",
                fontSize=15,
                leading=19,
                textColor=self.navy,
                spaceBefore=14,
                spaceAfter=8,
                keepWithNext=True
            )
        )

        self.styles.add(
            ParagraphStyle(
                name="ReportSubheading",
                fontName="Helvetica-Bold",
                fontSize=11,
                leading=15,
                textColor=self.blue,
                spaceBefore=8,
                spaceAfter=5,
                keepWithNext=True
            )
        )

        self.styles.add(
            ParagraphStyle(
                name="ReportBody",
                fontName="Helvetica",
                fontSize=10,
                leading=15,
                textColor=self.gray,
                spaceAfter=6,
                splitLongWords=True
            )
        )

        self.styles.add(
            ParagraphStyle(
                name="ReportSmall",
                fontName="Helvetica",
                fontSize=8,
                leading=11,
                textColor=self.gray,
                splitLongWords=True
            )
        )

        self.styles.add(
            ParagraphStyle(
                name="ReportTableHeader",
                fontName="Helvetica-Bold",
                fontSize=9,
                leading=12,
                textColor=colors.white
            )
        )

        self.styles.add(
            ParagraphStyle(
                name="ReportScore",
                fontName="Helvetica-Bold",
                fontSize=28,
                leading=34,
                textColor=self.navy
            )
        )

    # ======================================
    # Safe Paragraph Formatting
    # ======================================

    def paragraph(
        self,
        value,
        style="ReportBody"
    ):

        text = (
            "Not available"
            if value is None
            else str(value)
        )

        text = "".join(
            character
            for character in text
            if ord(character) >= 32
            or character in "\n\t"
        )

        text = escape(text).replace(
            "\n",
            "<br/>"
        )

        return Paragraph(
            text,
            self.styles[style]
        )

    @staticmethod
    def format_score(score):

        if score is None:

            return "N/A"

        return f"{score:.2f}/100"

    # ======================================
    # Section Helpers
    # ======================================

    def heading(self, story, title):

        story.append(
            self.paragraph(
                title,
                "ReportHeading"
            )
        )

    def subheading(self, story, title):

        story.append(
            self.paragraph(
                title,
                "ReportSubheading"
            )
        )

    def bullet_list(self, story, values):

        if not values:

            story.append(
                self.paragraph(
                    "No recorded items."
                )
            )

            return

        for value in values:

            story.append(
                self.paragraph(
                    f"- {value}"
                )
            )

    # ======================================
    # Professional Table
    # ======================================

    def table(
        self,
        headers,
        rows,
        widths
    ):

        data = [[

            self.paragraph(
                header,
                "ReportTableHeader"
            )

            for header in headers
        ]]

        for row in rows:

            data.append([

                self.paragraph(
                    value,
                    "ReportSmall"
                )

                for value in row
            ])

        table = LongTable(
            data,
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT"
        )

        table.setStyle(
            TableStyle([

                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    self.navy
                ),

                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [
                        colors.white,
                        self.light
                    ]
                ),

                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP"
                ),

                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    8
                ),

                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    8
                ),

                (
                    "LINEBELOW",
                    (0, 0),
                    (-1, 0),
                    1,
                    self.navy
                )
            ])
        )

        return table

    # ======================================
    # Page Header and Footer
    # ======================================

    def draw_page(self, canvas, doc):

        width, height = A4

        canvas.saveState()

        canvas.setStrokeColor(self.blue)

        canvas.setLineWidth(1.5)

        canvas.line(
            18 * mm,
            height - 15 * mm,
            width - 18 * mm,
            height - 15 * mm
        )

        canvas.setFont("Helvetica", 8)

        canvas.setFillColor(self.gray)

        canvas.drawString(
            18 * mm,
            height - 12 * mm,
            "AI Technical Interview Report"
        )

        canvas.drawString(
            18 * mm,
            12 * mm,
            "Confidential | Technical coaching assessment"
        )

        canvas.drawRightString(
            width - 18 * mm,
            12 * mm,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    # ======================================
    # Candidate Overview
    # ======================================

    def add_overview(self, story, report):

        story.append(
            self.paragraph(
                REPORT_ORGANIZATION_NAME,
                "ReportSmall"
            )
        )

        story.append(
            self.paragraph(
                "Technical Interview Report",
                "ReportTitle"
            )
        )

        story.append(
            self.paragraph(
                f"{report.candidate_name} | "
                f"{report.job_title}"
            )
        )

        story.append(
            self.paragraph(
                f"Generated: "
                f"{report.created_at:%d %B %Y}"
            )
        )

        story.append(Spacer(1, 5 * mm))

        score_table = Table([

            [
                self.paragraph("Overall score"),
                self.paragraph("Scored main questions")
            ],

            [
                self.paragraph(
                    self.format_score(
                        report.overall_score
                    ),
                    "ReportScore"
                ),

                self.paragraph(
                    f"{report.scored_main_questions}/"
                    f"{report.total_main_questions}",
                    "ReportScore"
                )
            ]

        ], colWidths=[87 * mm, 87 * mm])

        score_table.setStyle(
            TableStyle([

                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, -1),
                    self.light
                ),

                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    10
                ),

                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    10
                )
            ])
        )

        story.append(score_table)

        self.heading(
            story,
            "1. Interview Overview"
        )

        rows = [

            [
                "Candidate",
                report.candidate_name
            ],

            [
                "Target role",
                report.job_title
            ],

            [
                "Reported experience",
                (
                    f"{report.experience_years} years"
                    if report.experience_years
                    is not None
                    else "Not specified"
                )
            ],

            [
                "Difficulty",
                report.difficulty.title()
            ],

            [
                "Evaluation status",
                report.evaluation_status
            ],

            [
                "Evaluated answers",
                report.evaluated_answers
            ],

            [
                "Skipped answers",
                report.skipped_answers
            ],

            [
                "Failed evaluations",
                report.failed_answers
            ],

            [
                "Answered follow-ups",
                report.answered_followups
            ],

            [
                "Feedback source",
                report.feedback_source
            ]
        ]

        story.append(
            self.table(
                ["Field", "Details"],
                rows,
                [65 * mm, 109 * mm]
            )
        )

        self.heading(
            story,
            "2. Executive Summary"
        )

        story.append(
            self.paragraph(
                report.personalized_feedback
                .executive_summary
            )
        )

        story.append(
            self.paragraph(
                report.disclaimer,
                "ReportSmall"
            )
        )

    # ======================================
    # Skill Analysis
    # ======================================

    def add_skill_analysis(self, story, report):

        self.heading(
            story,
            "3. Technical Skill Assessment"
        )

        rows = []

        for skill in report.skill_scores:

            rows.append([

                skill.get("skill", ""),

                self.format_score(
                    skill.get("average_score")
                ),

                (
                    f"{skill.get('scored_questions', 0)}/"
                    f"{skill.get('total_questions', 0)}"
                )
            ])

        story.append(
            self.table(

                [
                    "Technical skill",
                    "Score",
                    "Scored groups"
                ],

                rows,

                [94 * mm, 40 * mm, 40 * mm]
            )
        )

        self.subheading(
            story,
            "Main Question Group Scores"
        )

        group_rows = []

        for group in report.question_groups:

            group_rows.append([

                group["sequence"],

                group["topic"],

                self.format_score(
                    group.get("main_score")
                ),

                self.format_score(
                    group.get("followup_average")
                ),

                self.format_score(
                    group.get("group_score")
                )
            ])

        story.append(
            self.table(
                [
                    "No.",
                    "Topic",
                    "Main",
                    "Follow-up",
                    "Group"
                ],
                group_rows,
                [
                    12 * mm,
                    57 * mm,
                    35 * mm,
                    35 * mm,
                    35 * mm
                ]
            )
        )

        self.subheading(
            story,
            "Scoring Method"
        )

        for metric, weight in (
            report.scoring_weights.items()
        ):

            story.append(
                self.paragraph(
                    f"{metric.replace('_', ' ').title()}: "
                    f"{weight * 100:.0f}%"
                )
            )

        story.append(
            self.paragraph(
                f"Main answer weight: "
                f"{report.main_weight * 100:.0f}%. "
                f"Follow-up weight: "
                f"{report.followup_weight * 100:.0f}%."
            )
        )

        story.append(
            self.paragraph(
                "Weights apply according to the existing "
                "scoring service. Unscored answers are not "
                "automatically assigned zero."
            )
        )

    # ======================================
    # Strengths and Improvements
    # ======================================

    def add_feedback(self, story, report):

        self.heading(
            story,
            "4. Demonstrated Strengths"
        )

        strengths = (
            report.personalized_feedback.strengths
        )

        if not strengths:

            self.bullet_list(story, [])

        for item in strengths:

            self.subheading(
                story,
                item.title
            )

            story.append(
                self.paragraph(
                    item.description
                )
            )

            story.append(
                self.paragraph(
                    "Evidence: "
                    + ", ".join(
                        item.evidence_answer_ids
                    ),
                    "ReportSmall"
                )
            )

        self.heading(
            story,
            "5. Improvement Areas"
        )

        improvements = (
            report.personalized_feedback
            .improvement_areas
        )

        if not improvements:

            self.bullet_list(story, [])

        for item in improvements:

            self.subheading(
                story,
                item.title
            )

            story.append(
                self.paragraph(
                    item.description
                )
            )

            story.append(
                self.paragraph(
                    "Evidence: "
                    + ", ".join(
                        item.evidence_answer_ids
                    ),
                    "ReportSmall"
                )
            )

        self.heading(
            story,
            "6. Technical Knowledge Gaps"
        )

        self.subheading(
            story,
            "Missing Concepts"
        )

        self.bullet_list(
            story,
            report.missing_concepts
        )

        self.subheading(
            story,
            "Incorrect Concepts"
        )

        self.bullet_list(
            story,
            report.incorrect_concepts
        )

        self.heading(
            story,
            "7. Job Requirement Context"
        )

        self.subheading(
            story,
            "Required Skills"
        )

        self.bullet_list(
            story,
            report.required_skills
        )

        self.subheading(
            story,
            "Skills Listed in Candidate Profile"
        )

        self.bullet_list(
            story,
            report.listed_candidate_skills
        )

        story.append(
            self.paragraph(
                "Listed skills are resume claims, "
                "not verified proficiency."
            )
        )

    # ======================================
    # Personalized Learning Roadmap
    # ======================================

    def add_roadmap(self, story, report):

        self.heading(
            story,
            "8. Personalized Learning Roadmap"
        )

        for week in (
            report.personalized_feedback
            .learning_roadmap
        ):

            self.subheading(
                story,
                f"Week {week.week}: "
                f"{week.focus_area}"
            )

            story.append(
                self.paragraph(
                    "Topics: "
                    + ", ".join(week.topics)
                )
            )

            self.bullet_list(
                story,
                week.practical_tasks
            )

            story.append(
                self.paragraph(
                    "Expected outcome: "
                    + week.expected_outcome
                )
            )

        self.subheading(
            story,
            "Final Recommendations"
        )

        self.bullet_list(
            story,
            report.personalized_feedback
            .final_recommendations
        )

    # ======================================
    # Voice Performance Summary
    # ======================================

    def add_voice_statistics(
        self,
        story,
        report
    ):

        self.heading(
            story,
            "9. Voice Performance Summary"
        )

        if report.voice_statistics is None:

            story.append(
                self.paragraph(
                    "No voice statistics available."
                )
            )

            return

        rows = []

        for key, value in (
            report.voice_statistics.items()
        ):

            label = key.replace(
                "_",
                " "
            ).title()

            rows.append([
                label,
                value
            ])

        story.append(
            self.table(
                ["Performance metric", "Value"],
                rows,
                [120 * mm, 54 * mm]
            )
        )

        story.append(
            self.paragraph(
                "Voice statistics measure application "
                "performance. They do not contribute "
                "to technical competency scores."
            )
        )

    # ======================================
    # Question-Level Evaluation
    # ======================================

    def add_question_feedback(
        self,
        story,
        report
    ):

        story.append(PageBreak())

        self.heading(
            story,
            "10. Detailed Question Evaluation"
        )

        for item in report.question_feedback:

            self.subheading(
                story,
                f"Question {item.sequence} | "
                f"{item.question_kind.title()} | "
                f"{item.topic}"
            )

            story.append(
                self.paragraph(
                    item.question
                )
            )

            story.append(
                self.paragraph(
                    f"Status: {item.status} | "
                    f"Score: "
                    f"{self.format_score(item.score)}"
                )
            )

            story.append(
                self.paragraph(
                    f"Answer ID: {item.answer_id}",
                    "ReportSmall"
                )
            )

            if item.candidate_answer is not None:

                self.subheading(
                    story,
                    "Candidate Answer"
                )

                story.append(
                    self.paragraph(
                        item.candidate_answer
                        or "No answer recorded."
                    )
                )

            if item.metrics:

                rows = [

                    [
                        key.replace(
                            "_",
                            " "
                        ).title(),

                        self.format_score(value)
                    ]

                    for key, value
                    in item.metrics.items()
                ]

                story.append(
                    self.table(
                        ["Evaluation metric", "Score"],
                        rows,
                        [120 * mm, 54 * mm]
                    )
                )

            if item.feedback:

                self.subheading(
                    story,
                    "Evaluation Feedback"
                )

                story.append(
                    self.paragraph(
                        item.feedback
                    )
                )

            if item.strengths:

                self.subheading(
                    story,
                    "Strengths"
                )

                self.bullet_list(
                    story,
                    item.strengths
                )

            if item.missing_concepts:

                self.subheading(
                    story,
                    "Missing Concepts"
                )

                self.bullet_list(
                    story,
                    item.missing_concepts
                )

            if item.incorrect_concepts:

                self.subheading(
                    story,
                    "Incorrect Concepts"
                )

                self.bullet_list(
                    story,
                    item.incorrect_concepts
                )

            if item.improvement_suggestions:

                self.subheading(
                    story,
                    "Suggested Improvements"
                )

                self.bullet_list(
                    story,
                    item.improvement_suggestions
                )

            story.append(
                self.paragraph(
                    "Verified reference used: "
                    + (
                        "Yes"
                        if item.reference_used
                        else "No"
                    ),
                    "ReportSmall"
                )
            )

            story.append(Spacer(1, 5 * mm))

    # ======================================
    # Generate Complete PDF
    # ======================================

    def generate(
        self,
        report: InterviewReport,
        output_path: Path
    ) -> Path:

        output_path = Path(output_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary_path = output_path.with_suffix(
            ".pdf.tmp"
        )

        document = SimpleDocTemplate(

            str(temporary_path),

            pagesize=A4,

            rightMargin=18 * mm,

            leftMargin=18 * mm,

            topMargin=22 * mm,

            bottomMargin=22 * mm,

            title="Technical Interview Report",

            author=REPORT_ORGANIZATION_NAME
        )

        story = []

        self.add_overview(story, report)

        self.add_skill_analysis(story, report)

        self.add_feedback(story, report)

        self.add_roadmap(story, report)

        self.add_voice_statistics(story, report)

        self.add_question_feedback(story, report)

        self.heading(
            story,
            "11. Report Identification"
        )

        for key in [

            "report_id",

            "evaluation_id",

            "execution_id",

            "interview_id",

            "session_id"
        ]:

            story.append(
                self.paragraph(
                    f"{key}: {getattr(report, key)}",
                    "ReportSmall"
                )
            )

        story.append(
            self.paragraph(
                report.disclaimer,
                "ReportSmall"
            )
        )

        try:

            document.build(

                story,

                onFirstPage=self.draw_page,

                onLaterPages=self.draw_page
            )

            temporary_path.replace(
                output_path
            )

        finally:

            temporary_path.unlink(
                missing_ok=True
            )

        return output_path