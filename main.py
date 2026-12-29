import asyncio
import time

from highrise import BaseBot
from highrise.models import Position
from highrise.__main__ import BotDefinition, main

from config import ROOM_ID, BOT_TOKEN, ADMIN_ID
from emote_system import EmoteSystem
from idle_dance import IdleDance
from teleport_system import TeleportSystem

class Bot(BaseBot):

    def __init__(self):
        super().__init__()

        self.emotes = EmoteSystem(self)
        self.bot_id = None
        self.follow_id = None
        self.last_follow_move = 0
        self.room_players = set()
        self.idle_dance = IdleDance(self)
        self.teleport_system = TeleportSystem(self)

    async def on_start(self, session_metadata):

        self.bot_id = session_metadata.user_id

        try:
            response = await self.highrise.get_room_users()

            self.room_players = {
                player.id for player, position in response.content
                if player.id != self.bot_id
            }

        except Exception as e:
            print(f"[SALA] Erro: {e}", flush=True)

        self.idle_dance.start()

        print(
            f"Bot conectado! "
            f"{len(self.emotes.emotes)} emotes disponíveis.",
            flush=True
        )

    async def on_user_join(self, user, position):

        if user.id == self.bot_id:
            return
        self.room_players.add(user.id)

        await self.highrise.chat(
            f"<#60A5FA>👋 Bem-vindo(a), @{user.username}!\n"
            f"<#FFFFFF>💃 {len(self.emotes.emotes)} emotes disponíveis!\n"
            "Digite o nome ou número do emote.\n"
            "STOP para parar.\n"
            "<#60A5FA>Use /ajuda para ver os comandos."
        )

    async def on_chat(self, user, message):

        if user.id == self.bot_id:
            return

        text = message.strip().lower()

        if not text:
            return

        parts = text.split()
        command = parts[0]

        try:

            if command in ("/tp", "/tpbot"):
                await self.teleport_system.execute(
                    user, parts
                )
                return

            if text in ("stop", "/stop"):

                await self.emotes.stop(user.id)

                await self.highrise.send_whisper(
                    user.id, "Emote encerrado."
                )

                return

            if command == "/lista":

                page = 1

                if len(parts) > 1:
                    try:
                        page = int(parts[1])
                    except ValueError:
                        page = 1

                await self.highrise.send_whisper(
                    user.id,
                    self.emotes.get_page(page)
                )

                return

            if text == "/ajuda":

                response = (
                    "<#60A5FA>🎭 <b>COMANDOS\n"
                    "<#FFFFFF>Nome ou número: executar emote.\n"
                    "STOP: parar emote.\n"
                    "/lista: lista de emotes.\n"
                    "/lista 2: próxima página.\n"
                    "/tp @usuario: ir até o jogador."
                )

                await self.highrise.send_whisper(
                    user.id, response
                )

                if user.id == ADMIN_ID:

                    await self.highrise.send_whisper(
                        user.id,
                        "<#FFD700><b>👑 ADMINISTRADOR\n"
                        "<#FFFFFF>/seguir: seguir você.\n"
                        "/para: parar de seguir.\n"
                        "/copiar: copiar seu visual.\n"
                        "/tpbot: trazer o bot até você."
                    )

                return

            if text == "/copiar":

                if user.id != ADMIN_ID:

                    await self.highrise.send_whisper(
                        user.id,
                        "Comando exclusivo do administrador."
                    )

                    return

                try:

                    response = await self.highrise.get_user_outfit(
                        user.id
                    )

                    await self.highrise.set_outfit(
                        response.outfit
                    )

                    await self.highrise.chat(
                        "Pronto! Visual copiado com sucesso. 😎"
                    )

                except Exception as e:

                    print(
                        f"[COPIAR] Erro: {e}",
                        flush=True
                    )

                    await self.highrise.send_whisper(
                        user.id,
                        "Não foi possível copiar seu visual."
                    )

                return

            if text in ("/seguir", "/para"):

                if user.id != ADMIN_ID:

                    await self.highrise.send_whisper(
                        user.id,
                        "Comando exclusivo do administrador."
                    )

                    return

                if text == "/para":

                    self.follow_id = None
                    self.last_follow_move = 0

                    await self.highrise.send_whisper(
                        user.id,
                        "🤖 Parei de seguir!"
                    )

                    return

                response = await self.highrise.get_room_users()

                for player, position in response.content:

                    if player.id != user.id:
                        continue

                    if not isinstance(position, Position):

                        await self.highrise.send_whisper(
                            user.id,
                            "Você precisa estar em pé."
                        )

                        return

                    await self.highrise.walk_to(
                        Position(
                            position.x + 1.0,
                            position.y,
                            position.z,
                            position.facing
                        )
                    )

                    self.follow_id = user.id
                    self.last_follow_move = 0

                    await self.highrise.send_whisper(
                        user.id,
                        "🤖 Estou seguindo você!"
                    )

                    return

                return

            emote = self.emotes.find(text)

            if emote:

                await self.emotes.start(
                    user.id, emote
                )

        except Exception as e:
            print(f"[CHAT] Erro: {e}", flush=True)

    async def on_user_move(self, user, destination):

        if user.id == self.bot_id:
            return

        if not isinstance(destination, Position):
            return

        if user.id in self.emotes.active:

            await self.emotes.restart_on_move(
                user.id
            )

        if user.id != self.follow_id:
            return

        now = time.monotonic()

        if now - self.last_follow_move < 0.5:
            return

        self.last_follow_move = now

        try:

            await self.highrise.walk_to(
                Position(
                    destination.x + 1.0,
                    destination.y,
                    destination.z,
                    destination.facing
                )
            )

        except Exception as e:
            print(f"[SEGUIR] Erro: {e}")

    async def on_user_leave(self, user):

        self.room_players.discard(user.id)
        self.teleport_system.cooldowns.pop(user.id, None)

        await self.emotes.stop(
            user.id, reset=False
        )

        self.emotes.locks.pop(user.id, None)

        if self.follow_id == user.id:
            self.follow_id = None


if __name__ == "__main__":

    asyncio.run(
        main([
            BotDefinition(
                Bot(),
                ROOM_ID,
                BOT_TOKEN
            )
        ])
    )
