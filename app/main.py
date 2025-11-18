from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.db import start_ssh_tunnel, stop_ssh_tunnel, DB_PORT
from app.config import settings
import logging


logging.basicConfig(
    level=logging.DEBUG,
    filename="logs/api.log"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Открыть SSH туннель
    local_port = await start_ssh_tunnel()
    app.state.db_port = local_port
    logger.debug(f"Application started with DB on port {local_port}")

    yield

    # Shutdown: Закрыть SSH туннель
    await stop_ssh_tunnel()
    logger.debug("Application shutdown complete")


app = FastAPI(lifespan=lifespan)



@app.get("/")
def read_root():
    return "."

