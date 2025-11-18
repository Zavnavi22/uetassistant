from sqlmodel import create_engine, Session
import os
from config import settings
import asyncssh
import asyncio
import pandas as pd
import threading
from contextlib import contextmanager



ssh_host = settings.ssh_host
db_ssh_key = settings.db_ssh_key
ssh_port = settings.ssh_port

db_user = settings.db_user
db_pswd = settings.db_pswd
db_port = settings.db_port
db_host = settings.db_host


class SSHTunnel:
    """SSH Tunnel manager using asyncssh"""

    def __init__(self):
        self.conn = None
        self.listener = None
        self.local_port = None
        self.loop = None
        self.thread = None

    def _run_event_loop(self, ready_event):
        """Run event loop in separate thread"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)

        async def start():
            self.conn = await asyncssh.connect(
                ssh_host,
                port=22,
                username="uet",
                client_keys=[db_ssh_key] if db_ssh_key else None,
                known_hosts=None
            )

            self.listener = await self.conn.forward_local_port(
                '', 0,
                '127.0.0.1', 5432
            )

            self.local_port = self.listener.get_port()
            ready_event.set()

        self.loop.run_until_complete(start())
        self.loop.run_forever()

    def start(self):
        """Start SSH tunnel in background thread"""
        ready_event = threading.Event()
        self.thread = threading.Thread(target=self._run_event_loop, args=(ready_event,), daemon=True)
        self.thread.start()
        ready_event.wait()  # Wait until tunnel is ready
        return self.local_port

    def stop(self):
        """Stop SSH tunnel"""
        if self.loop:
            async def cleanup():
                if self.listener:
                    self.listener.close()
                    await self.listener.wait_closed()
                if self.conn:
                    self.conn.close()
                    await self.conn.wait_closed()

            asyncio.run_coroutine_threadsafe(cleanup(), self.loop).result()
            self.loop.call_soon_threadsafe(self.loop.stop)


# Create and start tunnel
tunnel = SSHTunnel()
local_port = tunnel.start()

# Use psycopg2 (synchronous driver) instead of asyncpg
engine = create_engine('postgresql+psycopg2://{}:{}@{}:{}/{}'.format("postgres", "postgres", "127.0.0.1", local_port, "uralenergotel"))

dataDF = pd.read_sql("SELECT * FROM \"{}\";".format("brands"), engine)
print(dataDF.head())

tunnel.stop()