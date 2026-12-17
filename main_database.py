from sqlalchemy import inspect

from config import DATABASE_URL, CHECKPOINT_DB_PATH

from database.connection import (
    engine,
    initialize_database
)

from database.repository import InterviewRepository

from services.database_sync_service import (
    DatabaseSyncService
)


def main():

    print("=" * 60)

    print("INTERVIEW DATABASE MANAGEMENT")

    print("=" * 60)

    initialize_database()

    repository = InterviewRepository()

    sync_service = DatabaseSyncService()

    print("\nDatabase:", DATABASE_URL)

    print("Checkpoint database:", CHECKPOINT_DB_PATH)

    while True:

        print("\n1. Import existing JSON data")

        print("2. View database statistics")

        print("3. View database tables")

        print("4. View interview history")

        print("0. Exit")

        choice = input(
            "\nSelect option: "
        ).strip()

        try:

            if choice == "1":

                result = sync_service.sync_all()

                print("\nImport results:")

                for key, value in result.items():

                    print(f"{key}: {value}")

            elif choice == "2":

                result = repository.get_statistics()

                print("\nDatabase statistics:")

                for key, value in result.items():

                    print(f"{key}: {value}")

            elif choice == "3":

                tables = inspect(engine).get_table_names()

                print("\nDatabase tables:")

                for table in tables:

                    print("-", table)

            elif choice == "4":

                records = repository.list_executions()

                for item in records:

                    print(

                        item["candidate_name"],

                        item["status"],

                        f'{item["progress"]}%',

                        item["execution_id"]
                    )

            elif choice == "0":

                break

            else:

                print("Invalid option.")

        except Exception as error:

            print(
                type(error).__name__,
                str(error)
            )

    engine.dispose()


if __name__ == "__main__":

    main()