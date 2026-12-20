import asyncio


async def send_message(id: str, message: str):
    reader, writer = await asyncio.open_connection("127.0.0.1", 6379)
    print(f'Client [{id}] ⬆️ sending: "{message}"')
    writer.write(message.encode())
    await writer.drain()

    data = await reader.read(1024)
    print(f'Client [{id}] 📥 receiving: "{data.decode()}"')
    writer.close()
    await writer.wait_closed()


async def main():
    await asyncio.gather(
        send_message("101", "HELLO BUDDY!!"), send_message("102", "HELLO BUDDY!!!!!!")
    )


asyncio.run(main())
