"""Optional live check. Sends one fixed test prompt to the selected provider."""
from src.chat import reply
from src.generative import assist, configured_model


def main():
    model = configured_model()
    print("Selected provider:", model.label)
    if model.provider == "off":
        print("Analytics only. Start Ollama with qwen3:8b installed, or check OpenRouter or Gemini settings.")
        return 1
    result = assist("Q6", None, model, reply)
    if "ai" not in result:
        print("No valid model explanation. Analytics fallback:", result.get("value"))
        print("Check model availability, API quota and network. First local load may take longer.")
        return 1
    print("Q6:",result["value"])
    print("AI interpretation:",result["ai"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
