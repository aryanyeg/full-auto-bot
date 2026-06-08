import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from dotenv import load_dotenv

# Ensure environment is loaded in case this file is imported outside main.py
load_dotenv()

# Read the connection URL from environment variable, with a safe fallback
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+asyncmy://aryan123:aryanyeg123@localhost/autobot"
)

engine = create_async_engine(
    DATABASE_URL,
    echo=True,
    pool_size=40,
    max_overflow=20,
    pool_recycle=6200
)

async_session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

class Base(DeclarativeBase):
    pass

async def init_db() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
