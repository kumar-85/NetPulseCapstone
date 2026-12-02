import asyncio
import time

from app.services.probe import simulate_device_probe


DEVICE_IDS = ("RTR-DEMO-1", "SW-DEMO-1", "SRV-DEMO-1")


async def probe_sequentially() -> list[dict[str, str | bool]]:
    results = []
    for device_id in DEVICE_IDS:
        results.append(await simulate_device_probe(device_id))
    return results


async def probe_concurrently() -> list[dict[str, str | bool]]:
    return await asyncio.gather(
        *(simulate_device_probe(device_id) for device_id in DEVICE_IDS)
    )


async def main() -> None:
    started_at = time.perf_counter()
    sequential_results = await probe_sequentially()
    sequential_elapsed = time.perf_counter() - started_at

    started_at = time.perf_counter()
    concurrent_results = await probe_concurrently()
    concurrent_elapsed = time.perf_counter() - started_at

    print(f"Sequential results ({len(sequential_results)}): {sequential_results}")
    print(f"Sequential elapsed: {sequential_elapsed:.3f} seconds")
    print(f"Concurrent results ({len(concurrent_results)}): {concurrent_results}")
    print(f"Concurrent elapsed: {concurrent_elapsed:.3f} seconds")


if __name__ == "__main__":
    asyncio.run(main())