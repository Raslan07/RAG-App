# RAG App

A minimal RAG application for question answering, built with FastAPI, LangChain, and MongoDB.

## Requirements

- Python 3.15
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Docker with Docker Compose

## Set up the environment

Install the project's Python version and dependencies from the lockfile:

```bash
uv python install 3.15
uv sync --locked
```

## Start MongoDB

Create `docker/.env` with the MongoDB credentials used in your `MONGODB_URL`:

```dotenv
MONGO_INITDB_ROOT_USERNAME=<username>
MONGO_INITDB_ROOT_PASSWORD=<password>
```

Start the MongoDB service:

```bash
docker compose --env-file docker/.env -f docker/docker-compose.yml up -d
```

Stop the service when you're done:

```bash
docker compose --env-file docker/.env -f docker/docker-compose.yml down
```

The Compose file persists MongoDB data in a named volume, which is retained when you run `down`.

## Configure and run the app

Create a root `.env` file and configure the MongoDB connection. The credentials should match those in `docker/.env`:

```dotenv
MONGODB_URL=mongodb://<username>:<password>@localhost:27007/?authSource=admin
MONGODB_DATABASE=mini-rag
```

Run the FastAPI development server from the repository root:

```bash
uv run --env-file .env fastapi dev src/main.py
```

## Postman collection

The Postman collection is available at [`src/assets/My Collection.postman_collection.json`](src/assets/My%20Collection.postman_collection.json).
