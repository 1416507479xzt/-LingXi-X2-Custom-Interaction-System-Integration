"""CLI interrupt handling: cancel between callbacks, keep ROS alive for cleanup."""
import asyncio
import logging
import signal

logger = logging.getLogger('x2_agent.agent')


async def run_agent(agent):
    loop = asyncio.get_running_loop()
    task = asyncio.create_task(agent.run())
    previous = signal.getsignal(signal.SIGINT)
    interrupted = False
    installed = False

    def stop(_signum, _frame):
        nonlocal interrupted
        if not interrupted:
            interrupted = True
            loop.call_soon_threadsafe(task.cancel)

    try:
        try:
            signal.signal(signal.SIGINT, stop)
            installed = True
        except ValueError:
            pass  # A library caller may already own signals on another thread.
        await task
    except asyncio.CancelledError:
        if not interrupted:
            raise
        logger.info('Agent 已停止（已等待异步退出清理）')
    finally:
        if installed:
            signal.signal(signal.SIGINT, previous)
