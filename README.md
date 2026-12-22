# RAG Customer Support Chatbot

Single-client, document-grounded support chatbot with PostgreSQL/pgvector, FastAPI, a website widget, admin document management, and unanswered-question collection.

## Requirements

- Python 3.11+
- PostgreSQL with the pgvector extension installed
- A Groq or OpenAI API key

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`: set `DATABASE_URL`, choose `LLM_PROVIDER`, configure the matching provider key/model, and set a long random `ADMIN_API_TOKEN`. Set `CORS_ORIGINS` to the exact website origin(s), comma-separated. Do not commit `.env`.

Create the database and enable pgvector once:

```sql
CREATE DATABASE rag_support;
```

Connect to that database and run:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

Create/update application tables:

```bash
python -m scripts.init_db
```

## Index documents

Place PDF, DOCX, HTML, HTM, TXT, or Markdown files in `data/documents/` (or the configured `DOCUMENTS_DIR`) and run:

```bash
python -m scripts.reindex
```

The indexer skips identical content and replaces the indexed record when a file at the same stored path changes. To remove database records whose source files have been removed, explicitly run:

```bash
python -m scripts.reindex --remove-missing
```

## Run with Docker Compose (deployment option)

Set `POSTGRES_PASSWORD` and `ADMIN_API_TOKEN` in `.env`, configure the LLM key and the client's `CORS_ORIGINS`, then run:

```bash
docker compose up --build -d
docker compose logs -f api
```

The Compose stack runs PostgreSQL with pgvector and the API, and persists the database and uploaded documents in named volumes. The first API start creates the application tables and downloads the embedding model. Use a long alphanumeric database password in this Compose template so the connection URL does not need URL-encoding. For production, terminate HTTPS at a reverse proxy and do not expose the database port publicly.

## Run the API locally

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- API docs: `http://localhost:8000/docs`
- Health: `http://localhost:8000/health`
- Admin: `http://localhost:8000/admin/`
- Widget preview: `http://localhost:8000/widget/`

The embedding model is loaded once when the API starts. First startup may download the model.

## Admin features

Open `/admin/` and enter the `ADMIN_API_TOKEN` value. The admin page supports document upload, listing, deletion, re-indexing, and viewing customer enquiries. Admin API routes require `Authorization: Bearer <ADMIN_API_TOKEN>`.

Supported upload formats: PDF, DOCX, HTML, HTM, TXT, MD. Upload size is limited by `MAX_UPLOAD_MB` (default 20 MB).

## Embed the customer widget

Host the API and widget assets on your deployment, then add this to the client website:

```html
<script
  src="https://YOUR-CHATBOT-HOST/widget/widget.js"
  data-api-url="https://YOUR-CHATBOT-HOST"
></script>
```

The widget sends questions to `/chat`. If the API reports insufficient document evidence, it offers an email form and stores the question/email through `/inquiries`. The enquiry is visible in the admin page and `GET /inquiries`.

## API endpoints

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/health` | Public | Health check |
| POST | `/chat` | Public | Ask a document-grounded question |
| POST | `/inquiries` | Public | Store customer email and unanswered question |
| POST | `/documents/upload` | Admin token | Upload and index a document |
| GET | `/documents` | Admin token | List indexed documents |
| DELETE | `/documents/{id}` | Admin token | Delete document and indexed chunks |
| POST | `/documents/reindex` | Admin token | Re-index stored files |
| GET | `/inquiries` | Admin token | Review customer enquiries |

## Important behavior and limitations

- Answers are generated only from retrieved document context. When the model cannot provide a supported answer, the API returns `insufficient_context` and the widget collects an email.
- Citations identify the source filename and page where page metadata exists. DOCX/HTML/TXT/MD sources do not have page numbers.
- Citation IDs are validated against retrieved context, but this is not a formal proof that every generated claim is entailed by its cited passage. Review answer quality with the client's actual documents before launch.
- Prompt-injection defenses are layered prompt and input/output validation, not a guarantee against all attacks. Keep adversarial tests in the release checklist.
- Customer enquiries are stored in PostgreSQL. This implementation does not send email notifications. The client team reviews enquiries in `/admin/` and replies using their normal email workflow.
- Use HTTPS in production. Set exact `CORS_ORIGINS`; do not use `*` for a public deployment. Put the API behind a reverse proxy with TLS and appropriate request/body limits.
- This is a single-client deployment. It does not implement tenant separation, user accounts, or customer conversation history.

## Client acceptance checks before go-live

1. Replace the sample policy PDF with the client's approved help-center and policy files.
2. Run `python -m scripts.reindex` and verify the indexed document/chunk counts.
3. Test questions with known answers and confirm the correct source filename/page is cited.
4. Test questions absent from the documents and confirm the bot abstains and the widget collects an email.
5. Test malicious instructions in both customer questions and uploaded document text; confirm they do not override system behavior.
6. Upload a changed document, re-index, and verify the updated content is returned. Delete a document and verify its content is no longer retrieved.
7. Verify admin routes reject missing/incorrect tokens and the public website origin is the only configured CORS origin.
8. Confirm the client has a backup/restore process for PostgreSQL and the documents volume.

Text extraction currently supports text-based PDFs. Scanned/image-only PDFs need an OCR stage, which is not included. Retrieval quality and any similarity/abstention thresholds must be evaluated against the client's actual content and representative customer questions before production approval.
