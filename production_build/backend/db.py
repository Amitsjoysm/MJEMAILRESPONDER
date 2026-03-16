"""Shared MongoDB connection module for connection pooling"""
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
import logging

from config import config

logger = logging.getLogger(__name__)

# Shared MongoDB client with connection pooling
_client: AsyncIOMotorClient = None
_db: AsyncIOMotorDatabase = None


def get_mongo_client() -> AsyncIOMotorClient:
    """Get or create shared MongoDB client with connection pooling"""
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(
            config.MONGO_URL,
            maxPoolSize=50,
            minPoolSize=10,
            maxIdleTimeMS=45000,
            serverSelectionTimeoutMS=5000
        )
        logger.info("MongoDB client created with connection pooling")
    return _client


def get_db() -> AsyncIOMotorDatabase:
    """Get shared database instance"""
    global _db
    if _db is None:
        client = get_mongo_client()
        _db = client[config.DB_NAME]
        logger.info(f"Database instance created: {config.DB_NAME}")
    return _db


async def close_db():
    """Close shared database connection"""
    global _client, _db
    if _client is not None:
        _client.close()
        _client = None
        _db = None
        logger.info("MongoDB connection closed")
