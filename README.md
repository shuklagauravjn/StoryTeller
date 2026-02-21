# Local Multi-Agent Story Platform

Offline-first, production-style multi-agent storytelling system using FastAPI, asyncio, SQLite, local OIDC JWT validation (JWKS), and LM Studio.

## Features

- Agent self-registration into SQLite
- OIDC access token validation using JWKS (no mocked auth)
- Async inter-agent orchestration
- Mandatory conversation logging to disk
- Local-only LLM calls to `http://localhost:1234/v1/chat/completions`
- Pluggable agent design using capability-based registry

## Project Structure

```text
multi_agent/
 ├── api/
 ├── auth/
 ├── agents/
 ├── orchestration/
 ├── repository/
 ├── llm/
 ├── logging/
 ├── db/
 ├── config.py
 └── main.py
```

## Setup

1. Create and activate a Python 3.11+ virtual environment.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create `.env` from `.env.example` and update values for your local OIDC provider:

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

4. Ensure local services are running:

- Local OIDC provider (issuer and JWKS URL from `.env`)
- LM Studio server at `http://localhost:1234/v1/chat/completions` with `mistral` model loaded
- For faster responses during testing, keep `MAX_REWRITE_ATTEMPTS=0` and set `LM_STUDIO_MAX_TOKENS` (for example `300`) in `.env`.

## Run

Start the API server:

```bash
uvicorn main:app --reload
```

Test the endpoint (PowerShell):

```powershell
curl -X POST "http://127.0.0.1:8000/story/start" `
  -H "Authorization: Bearer <ACCESS_TOKEN>" `
  -H "Content-Type: application/json" `
  -d "{\"prompt\":\"A mysterious event happened...\"}"
```

## API

`POST /story/start`

Headers:

- `Authorization: Bearer <access_token>`

Body:

```json
{
  "prompt": "A mysterious event happened..."
}
```

Response:

```json
{
  "story": "...final approved story..."
}
```

## Logs

Each conversation is appended to:

- `/logs/conversations/<conversation_id>.log`

Includes user input, agent questions, LLM prompts/responses, rewrite cycle, and final approval message.
