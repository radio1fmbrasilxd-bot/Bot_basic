import asyncio
import json

from pathlib import Path


class EmoteSystem:

    def __init__(self, bot):

        self.bot = bot
        self.active = {}
        self.tasks = {}
        self.moving = set()
        self.locks = {}

        path = Path(__file__).with_name("emotes.json")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.emotes = [
            emote for emote in data
            if not emote.get("disabled", False)
        ]

        self.by_name = {
            emote["name"].casefold(): emote
            for emote in self.emotes
        }

    def find(self, message):

        text = message.strip().casefold()

        if text.isdecimal():
            index = int(text) - 1

            if 0 <= index < len(self.emotes):
                return self.emotes[index]

            return None

        return self.by_name.get(text)

    def get_lock(self, user_id):

        return self.locks.setdefault(
            user_id, asyncio.Lock()
        )

    async def cancel_task(self, user_id):

        task = self.tasks.pop(user_id, None)

        if task and not task.done():
            task.cancel()

            try:
                await task
            except asyncio.CancelledError:
                pass

    async def start(self, user_id, emote):

        async with self.get_lock(user_id):

            await self.cancel_task(user_id)

            self.moving.discard(user_id)
            self.active[user_id] = emote

            self.tasks[user_id] = asyncio.create_task(
                self.loop(user_id, emote)
            )

    async def stop(self, user_id, reset=True):

        async with self.get_lock(user_id):

            self.active.pop(user_id, None)
            self.moving.discard(user_id)

            await self.cancel_task(user_id)

            if reset:
                await self.bot.highrise.send_emote(
                    "idle", user_id
                )

    async def restart_on_move(self, user_id):

        async with self.get_lock(user_id):

            emote = self.active.get(user_id)

            if emote is None:
                return

            await self.cancel_task(user_id)

            if user_id not in self.moving:

                self.moving.add(user_id)

                try:
                    await self.bot.highrise.send_emote(
                        "idle", user_id
                    )
                except Exception as e:
                    print(f"[MOVEMENT] {e}")

            self.tasks[user_id] = asyncio.create_task(
                self.loop(user_id, emote, delay=2.0)
            )

    async def loop(self, user_id, emote, delay=0):

        failures = 0
        clock = asyncio.get_running_loop()

        try:

            if delay:
                await asyncio.sleep(delay)

            self.moving.discard(user_id)

            while True:

                started = clock.time()

                try:

                    await self.bot.highrise.send_emote(
                        emote["id"], user_id
                    )

                    failures = 0

                except asyncio.CancelledError:
                    raise

                except Exception as e:

                    failures += 1
                    print(f"[EMOTE] {e}")

                    if failures >= 3:
                        return

                    await asyncio.sleep(2)
                    continue

                elapsed = clock.time() - started

                duration = float(emote["duration"])

                await asyncio.sleep(
                    max(duration - elapsed, 0.10)
                )

        except asyncio.CancelledError:
            pass

        finally:

            if self.tasks.get(user_id) is asyncio.current_task():

                self.tasks.pop(user_id, None)
                self.active.pop(user_id, None)
                self.moving.discard(user_id)

    def get_page(self, page=1):

        pages = []
        current = ""

        for number, emote in enumerate(self.emotes, 1):

            entry = f"{number} - {emote['name']}"

            candidate = (
                f"{current}\n{entry}"
                if current else entry
            )

            if len(candidate) > 180:
                pages.append(current)
                current = entry
            else:
                current = candidate

        if current:
            pages.append(current)

        if not pages:
            return "Nenhum emote disponível."

        page = max(1, min(page, len(pages)))

        response = (
            f"🎭 Emotes {page}/{len(pages)}\n"
            f"{pages[page - 1]}"
        )

        if page < len(pages):
            response += f"\n/lista {page + 1}"

        return response
