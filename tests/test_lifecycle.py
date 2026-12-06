import asyncio
import signal
import unittest
from x2_agent.lifecycle import run_agent


class LifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_ctrl_c_waits_for_cleanup_and_restores_handler(self):
        ready = asyncio.Event()
        cleaned = asyncio.Event()
        previous = signal.getsignal(signal.SIGINT)

        class Agent:
            async def run(self):
                ready.set()
                try:
                    await asyncio.Event().wait()
                finally:
                    await asyncio.sleep(.01)
                    cleaned.set()

        task = asyncio.create_task(run_agent(Agent()))
        await ready.wait()
        signal.raise_signal(signal.SIGINT)
        signal.raise_signal(signal.SIGINT)
        await asyncio.wait_for(task, 1)
        self.assertTrue(cleaned.is_set())
        self.assertIs(signal.getsignal(signal.SIGINT), previous)

    async def test_external_cancellation_is_not_reported_as_user_stop(self):
        ready = asyncio.Event()

        class Agent:
            async def run(self):
                ready.set()
                await asyncio.Event().wait()

        task = asyncio.create_task(run_agent(Agent()))
        await ready.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task

    async def test_agent_errors_are_not_swallowed(self):
        class Agent:
            async def run(self):
                raise ValueError('configuration error')
        with self.assertRaisesRegex(ValueError, 'configuration error'):
            await run_agent(Agent())
