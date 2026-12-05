from contextlib import asynccontextmanager

from fastapi import FastAPI
from routes import base, data
from motor.motor_asyncio import AsyncIOMotorClient
from helpers.config import get_settings
from stores.llm.LLMProviderFactory import LLMProviderFactory


@asynccontextmanager
async def lifespan(app: FastAPI):
    #  Startup function
    settings = get_settings()
    mongo_conn = AsyncIOMotorClient(settings.MONGODB_URL)

    try:
        app.state.mongo_conn = mongo_conn
        app.state.dp_client = mongo_conn[settings.MONGODB_DATABASE]
        llm_provider_factory = LLMProviderFactory(settings.model_dump())

        # generation client
        generation_client = llm_provider_factory.create(
            provider=settings.GENERATION_BACKEND
        )
        if generation_client is None:
            raise RuntimeError("Failed to create the generation client")
        app.state.generation_client = generation_client
        app.state.generation_client.set_generation_model(
            model_id=settings.GENERATION_MODEL_ID
        )

        # embedding client
        app.state.embedding_client = llm_provider_factory.create(
            provider=settings.EMBEDDING_BACKEND
        )
        if app.state.embedding_client is None:
            raise RuntimeError("Failed to create the embedding client")
        app.state.embedding_client.set_embedding_model(
            model_id=settings.EMBEDDING_MODEL_ID,
            embedding_size=settings.EMBEDDING_MODEL_SIZE,
        )

        yield
        # shutdown function
    finally:
        mongo_conn.close()


app = FastAPI(lifespan=lifespan)

# Mount both routers: base_router serves /api/v1/, data_router serves /api/v1/data/*
app.include_router(base.base_router)
app.include_router(data.data_router)
