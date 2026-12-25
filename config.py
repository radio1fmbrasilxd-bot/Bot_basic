import os


def required_env(name):
    value = os.getenv(name, "").strip()

    if not value:
        raise RuntimeError(
            f"Variável de ambiente ausente: {name}"
        )

    return value


ROOM_ID = required_env("ROOM_ID")
BOT_TOKEN = required_env("BOT_TOKEN")
ADMIN_ID = required_env("ADMIN_ID")
