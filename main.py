from openai import (
    AuthenticationError,
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
    APIStatusError
)

from config import APP_NAME, APP_VERSION, LLM_MODEL

from llm import LLMService


def main():

    print("=" * 60)
    print(APP_NAME)
    print(f"Version: {APP_VERSION}")
    print(f"Model: {LLM_MODEL}")
    print("=" * 60)

    print("\nEnter 'exit' to stop the application.")
    print("Your prompts are sent to OpenAI.")
    print("API usage may incur charges.")
    print("Use fictional candidate data for now.")

    try:
        llm = LLMService()

    except ValueError as error:
        print(f"Configuration error: {error}")
        return

    try:

        while True:

            user_input = input("\nYou: ").strip()

            if user_input.lower() in ["exit", "quit"]:
                break

            if not user_input:
                continue

            try:

                result = llm.generate_response(
                    user_prompt=user_input
                )

                print("\nAI Interviewer:")
                print(result["response"])

                print("\n--- Response Metrics ---")

                print(f"Model: {result['model']}")
                print(f"Tokens: {result['total_tokens']}")
                print(f"Latency: {result['latency']} seconds")

            except AuthenticationError:
                print("Invalid OpenAI API key.")
                break

            except RateLimitError:
                print("Rate limit or API quota exceeded.")

            except APITimeoutError:
                print("API request timed out.")

            except APIConnectionError:
                print("Unable to connect to OpenAI.")

            except APIStatusError as error:
                print(f"API error: {error.status_code}")

            except (ValueError, RuntimeError) as error:
                print(f"Error: {error}")

    except (KeyboardInterrupt, EOFError):
        pass

    finally:

        llm.close()

        print("\nApplication closed.")


if __name__ == "__main__":
    main()