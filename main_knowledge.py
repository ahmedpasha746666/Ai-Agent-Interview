import json

from services.knowledge_service import (
    KnowledgeService
)


def display_question(record):

    print("\n" + "=" * 60)

    print("Question ID:", record.question_id)

    print("Category:", record.category)

    print("Topic:", record.topic)

    print("Difficulty:", record.difficulty)

    print("Question Type:", record.question_type)

    print("\nQuestion:")

    print(record.question)

    print("\nReference Answer:")

    print(record.reference_answer)

    print("\nExpected Keywords:")

    print(", ".join(record.expected_keywords))

    print("\nFollow-up Questions:")

    for index, question in enumerate(
        record.follow_up_questions,
        start=1
    ):

        print(f"{index}. {question}")

    print("\nEvaluation Criteria:")

    for index, criterion in enumerate(
        record.evaluation_criteria,
        start=1
    ):

        print(f"{index}. {criterion}")


def main():

    try:

        service = KnowledgeService()

    except Exception as error:

        print(f"Unable to load knowledge base: {error}")

        return

    while True:

        print("\n" + "=" * 60)

        print("TECHNICAL INTERVIEW KNOWLEDGE BASE")

        print("=" * 60)

        print("1. Dataset statistics")
        print("2. Available categories")
        print("3. Filter interview questions")
        print("4. View question by ID")
        print("0. Exit")

        choice = input("\nSelect option: ").strip()

        if choice == "1":

            statistics = service.get_statistics()

            print(
                json.dumps(
                    statistics,
                    indent=4
                )
            )

        elif choice == "2":

            for category in service.get_categories():

                print(category)

        elif choice == "3":

            category = input(
                "Category (Enter for all): "
            ).strip().lower()

            difficulty = input(
                "Difficulty (Enter for all): "
            ).strip().lower()

            question_type = input(
                "Question type (Enter for all): "
            ).strip().lower()

            questions = service.filter_questions(
                category=category or None,
                difficulty=difficulty or None,
                question_type=question_type or None
            )

            print(
                f"\nFound {len(questions)} questions."
            )

            for record in questions:

                print(
                    f"\n{record.question_id} "
                    f"[{record.difficulty}]"
                )

                print(record.question)

        elif choice == "4":

            question_id = input(
                "Enter question ID: "
            ).strip().upper()

            record = service.get_question(
                question_id
            )

            if record:

                display_question(record)

            else:

                print("Question not found.")

        elif choice == "0":

            print("Application closed.")

            break

        else:

            print("Invalid option.")


if __name__ == "__main__":

    try:

        main()

    except (KeyboardInterrupt, EOFError):

        print("\nApplication closed.")