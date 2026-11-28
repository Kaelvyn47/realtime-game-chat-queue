import argparse
import asyncio
import json

from infrai_realtime import InfraiRealtime


async def create(room: str) -> None:
    client = InfraiRealtime.from_environment()
    try:
        result = await client.create_channel(room)
        print(json.dumps(result, indent=2, sort_keys=True))
    finally:
        await client.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a realtime game chat channel")
    parser.add_argument("room")
    args = parser.parse_args()
    asyncio.run(create(args.room))


if __name__ == "__main__":
    main()

