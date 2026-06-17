import os


class EnvSecretStore:
    def resolve(self, value: str) -> str:
        if value.startswith("${") and value.endswith("}"):
            name = value[2:-1]
            try:
                return os.environ[name]
            except KeyError as exc:
                raise KeyError(f"Missing environment variable: {name}") from exc
        return value
