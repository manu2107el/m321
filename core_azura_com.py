import asyncio
import aiohttp
import json

CORE_STATION_RECEIVE_URL = "http://10.1.1.40:2027/receive"
CORE_STATION_SEND_URL = "http://10.1.1.40:2027/send"

AZURA_STATION_RECEIVE_URL = "http://10.1.1.40:2030/messages_for_other_stations"
AZURA_STATION_SEND_URL = "http://10.1.1.40:2030/put_message"

POLL_INTERVAL_SECONDS = 0

async def forward_messages_from_core_to_azura(session: aiohttp.ClientSession):
    try:
        async with session.post(CORE_STATION_RECEIVE_URL) as core_response:
            core_response.raise_for_status()  # fuck me life
            data = await core_response.json()
            
            received_messages = data.get("received_messages", [])
            if received_messages:
                print(f"Received {len(received_messages)} message(s) from Core Station.")

            for message in received_messages:
                base64_data = message.get("data")
                if base64_data:
                    payload = {
                        "sending_station": "Core Station",
                        "base64data": base64_data,
                    }
                    async with session.post(AZURA_STATION_SEND_URL, json=payload) as azura_response:
                        azura_response.raise_for_status()
                        await azura_response.json()
                        print("Message forwarded from")

    except aiohttp.ClientError as e:
        print(f"Arschloch: {e}")
    except json.JSONDecodeError:
        print("bist du dumm?")
    except Exception as e:
        print(f"its over:{e}")

async def forward_messages_from_azura_to_core(session: aiohttp.ClientSession):
    try:
        async with session.get(AZURA_STATION_RECEIVE_URL) as azura_response:
            azura_response.raise_for_status()
            data = await azura_response.json()

            received_messages = data.get("received_messages", [])
            if received_messages:
                print(f"Received {len(received_messages)} new message(s) from Azura Station. Forwarding to Core...")

            for message in received_messages:
                base64_data = message.get("base64data")
                if base64_data:
                    # Construct the payload for Core Station
                    payload = {
                        "source": "Azura Station",
                        "message": base64_data,
                    }
                    async with session.post(CORE_STATION_SEND_URL, json=payload) as core_response:
                        core_response.raise_for_status()
                        await core_response.json()
                        print("Message successfully forwarded from Azura to Core.")

    except aiohttp.ClientError as e:
        print(f"An error occurred while communicating with Azura or Core: {e}")
    except json.JSONDecodeError:
        print("Failed to decode JSON response from Azura Station.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

async def main():

    print("Starting the communication bridge between Core and Azura Stations...")
    
    async with aiohttp.ClientSession() as session:
        while True:
            await asyncio.gather(
                forward_messages_from_core_to_azura(session),
                forward_messages_from_azura_to_core(session),
            )
            await asyncio.sleep(POLL_INTERVAL_SECONDS)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nCommunication bridge stopped by user.")