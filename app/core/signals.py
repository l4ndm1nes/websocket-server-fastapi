import asyncio
import signal
import sys
import logging
from typing import Callable


logger = logging.getLogger(__name__)


def setup_signal_handlers(shutdown_callback: Callable[[], None]) -> None:
    try:
        loop = asyncio.get_running_loop()
        
        if sys.platform == "win32":
            signal.signal(signal.SIGINT, lambda s, f: shutdown_callback())
            try:
                signal.signal(signal.SIGTERM, lambda s, f: shutdown_callback())
            except (ValueError, OSError):
                pass
        else:
            for sig in (signal.SIGTERM, signal.SIGINT):
                loop.add_signal_handler(sig, shutdown_callback)
        
        logger.info("Signal handlers configured")
    except Exception as e:
        logger.error(f"Failed to setup signal handlers: {e}")

