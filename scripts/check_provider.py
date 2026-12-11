from pydantic import BaseModel

from backend.config import Settings
from backend.engine import system, user
from backend.provider import Provider, ProviderError, parse_json


class Probe(BaseModel):
    ok: bool


def main() -> None:
    settings = Settings()
    provider = Provider(settings)
    try:
        provider.complete([user("Reply with OK.")])
    except ProviderError as exc:
        raise SystemExit(f"Chat Completions probe failed: {exc}") from None
    print("Configured model returned a compatible plain-text Chat Completion.")
    try:
        raw = provider.complete([system('Return JSON only. Use the schema {"ok":true}.'), user("Confirm readiness.")],
                                json_mode=True)
    except ProviderError as exc:
        print(f"JSON-mode probe did not succeed: {exc}")
        print("Use OPENAI_JSON_MODE=text if the provider only supports plain output.")
        return
    if parse_json(raw, Probe):
        print("The configured model returned validated JSON using response_format=json_object.")
    else:
        print("The configured model did not produce valid JSON for the probe.")


if __name__ == "__main__":
    main()
