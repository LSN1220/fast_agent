import os


class EnvSecretStore:
    def resolve(self, value: str) -> str:
        if value.startswith("${") and value.endswith("}"):
            name = value[2:-1]
            return os.environ[name]
        return value
