import time

from highrise.models import Position
from config import ADMIN_ID


class TeleportSystem:

    def __init__(self, bot):
        self.bot = bot
        self.cooldowns = {}

    async def execute(self, user, parts):

        command = parts[0]

        if command == "/tpbot":

            if user.id != ADMIN_ID:
                await self.bot.highrise.send_whisper(
                    user.id,
                    "Comando exclusivo do administrador."
                )
                return

            if len(parts) != 1:
                return

        elif command == "/tp":

            if len(parts) != 2 or not parts[1].startswith("@"):
                await self.bot.highrise.send_whisper(
                    user.id, "Use: /tp @usuario"
                )
                return

        else:
            return

        now = time.monotonic()

        if now - self.cooldowns.get(user.id, -1000) < 5:
            return

        self.cooldowns[user.id] = now

        try:

            response = await self.bot.highrise.get_room_users()

            if command == "/tpbot":
                username = user.username.lower()
                target_id = self.bot.bot_id
            else:
                username = parts[1].lstrip("@").lower()
                target_id = user.id

            for player, position in response.content:

                if player.username.lower() != username:
                    continue

                if not isinstance(position, Position):
                    await self.bot.highrise.send_whisper(
                        user.id,
                        "O jogador precisa estar em pé."
                    )
                    return

                if command == "/tpbot":
                    self.bot.follow_id = None
                    self.bot.last_follow_move = 0

                await self.bot.highrise.teleport(
                    target_id, position
                )

                return

            await self.bot.highrise.send_whisper(
                user.id,
                "Jogador não encontrado na sala."
            )

        except Exception as e:
            print(f"[TP] Erro: {e}", flush=True)

            await self.bot.highrise.send_whisper(
                user.id,
                "Não foi possível realizar o teleporte."
            )
