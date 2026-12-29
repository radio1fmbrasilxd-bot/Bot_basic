import asyncio
import random


DANCES = [
    "dance-macarena",
    "dance-blackpink",
    "dance-tiktok8",
    "dance-tiktok2",
    "dance-russian",
    "dance-shoppingcart",
    "dance-smoothwalk",
    "dance-singleladies",
    "dance-metal"
]


class IdleDance:

    def __init__(self, bot):
        self.bot = bot
        self.task = None

    def start(self):
        if self.task is None or self.task.done():
            self.task = asyncio.create_task(self.run())

    async def run(self):

        previous = None
        clock = asyncio.get_running_loop()

        while True:

            try:

                if (
                    not self.bot.bot_id
                    or self.bot.follow_id
                    or not self.bot.room_players
                ):
                    previous = None
                    await asyncio.sleep(2)
                    continue

                dances = [
                    emote for emote in self.bot.emotes.emotes
                    if emote["id"] in DANCES
                    and emote["id"] != previous
                ]

                if not dances:
                    await asyncio.sleep(5)
                    continue

                emote = random.choice(dances)
                previous = emote["id"]

                started = clock.time()

                await self.bot.highrise.send_emote(
                    emote["id"],
                    self.bot.bot_id
                )

                elapsed = clock.time() - started

                await asyncio.sleep(
                    max(float(emote["duration"]) - elapsed, 0.1)
                )

            except asyncio.CancelledError:
                raise

            except Exception as e:
                print(f"[DANCA] Erro: {e}", flush=True)
                await asyncio.sleep(5)
