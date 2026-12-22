# RAG Customer Support Chatbot

A document-based AI customer support chatbot that answers questions using your company's documents, policies, and help-center content.

The system includes:
- **Customer Chat Widget:** Visitors can ask questions directly on your website.
- **AI-Powered Answers:** Responses are generated using your uploaded company documents.
- **Source Citations:** Answers identify the document and page used as a source when available.
- **Admin Dashboard:** Upload, view, delete, and re-index documents.
- **Customer Enquiries:** When the chatbot cannot find a reliable answer, visitors can leave their email and question for your team.

---

## 1. What You Need

Before installation, make sure you have:

- Docker and Docker Compose installed (recommended).
- An API key from either [Groq](https://console.groq.com/) or [OpenAI](https://platform.openai.com/).
- Your company's approved PDF, Word, text, or website content.
- A server or hosting environment for deployment.

You do not need to install Python or PostgreSQL separately when using the Docker deployment.

## 2. Installation and Setup

### Step 1: Download the project

Clone the project repository or copy the project files to your server.

```bash
git clone YOUR_REPOSITORY_URL
cd RAG_Chatbot
```

### Step 2: Create the configuration file

Copy the example environment file:

```bash
cp .env.example .env
```

Open `.env` and configure the following settings:

| Setting | What to enter |
|---|---|
| `POSTGRES_PASSWORD` | A strong database password |
| `ADMIN_API_TOKEN` | A long, random secret token for admin access |
| `LLM_PROVIDER` | `groq` or `openai` |
| Provider API key | Your selected AI provider's API key |
| `CORS_ORIGINS` | Your website's exact URL |

Use the variable names already provided in `.env.example`. Do not share your `.env` file or upload it to GitHub.

**Important:** Keep your API keys, database password, and admin token private.

### Step 3: Start the chatbot

Run:

```bash
docker compose up --build -d
```

This starts the application and PostgreSQL database.

To check whether the application is running:

```bash
docker compose ps
```

To view application logs:

```bash
docker compose logs -f api
```

The first startup may take longer because the system needs to download its embedding model and initialize the database.

### Step 4: Open the application

Once the application is running, open:

| Page | Address |
|---|---|
| Admin Dashboard | `http://localhost:8000/admin/` |
| Chatbot Preview | `http://localhost:8000/widget/` |
| API Health Check | `http://localhost:8000/health` |
| API Documentation | `http://localhost:8000/docs` |

Replace `localhost` with your server's address when accessing a deployed instance.

---

## 3. Adding Your Company Documents

The chatbot needs your company's documents before it can answer customer questions.

### Supported file formats

- PDF
- DOCX
- HTML / HTM
- TXT
- Markdown (MD)

### Option A: Upload through the Admin Dashboard

1. Open `/admin/`.
2. Enter your admin token.
3. Navigate to document management.
4. Upload your company documents.
5. Run the indexing process if required.
6. Confirm that the documents appear in the document list.

The default maximum upload size is 20 MB per file.

### Option B: Add documents manually

Place your documents inside:

```text
data/documents/
```

Then run:

```bash
python -m scripts.reindex
```

The system processes the documents and makes their content searchable.

**When documents change:** Re-index them so the chatbot can use the latest information.

**When documents are removed:** Delete them through the admin dashboard. If files were removed manually from the documents folder, run:

```bash
python -m scripts.reindex --remove-missing
```

---

## 4. Connecting the Chatbot to Your Website

After deploying the chatbot, you can add it to your website using a small JavaScript snippet.

Add the following code to your website's HTML, preferably before the closing `</body>` tag:

```html
<script
  src="https://YOUR-CHATBOT-HOST/widget/widget.js"
  data-api-url="https://YOUR-CHATBOT-HOST"
></script>
```

Replace `YOUR-CHATBOT-HOST` with your actual deployed chatbot URL.

For example:

```html
<script
  src="https://chatbot.example.com/widget/widget.js"
  data-api-url="https://chatbot.example.com"
></script>
```

Once added, the chat widget will appear on your website.

No separate chatbot frontend installation is required.

---

## 5. Managing the Chatbot

The Admin Dashboard is where your team manages the chatbot.

### Document management

Your team can:

- Upload new company documents.
- View uploaded documents.
- Delete outdated documents.
- Re-index documents after updates.

### Customer enquiries

When a customer asks a question that the chatbot cannot reliably answer, the chatbot can ask for their email address.

The submitted question and email address are stored in the database.

Your team can review these enquiries through the Admin Dashboard.

**Note:** The system stores enquiries but does not automatically send email notifications. Your team must review and respond to enquiries using its normal email workflow.

---

## 6. How the Chatbot Works

The chatbot follows a document-grounded answering process:

1. A customer asks a question.
2. The system searches your uploaded company documents for relevant information.
3. Relevant document sections are retrieved.
4. The AI generates an answer using the retrieved information.
5. The response includes source references when available.

If the system cannot find sufficient supporting information, it does not intentionally invent an answer. Instead, it returns an insufficient-information response and allows the customer to submit an enquiry.

This helps keep responses aligned with your company's approved documentation.

---

## 7. API Endpoints

The following endpoints are available for integration and administration.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check application status |
| POST | `/chat` | Ask the chatbot a question |
| POST | `/inquiries` | Submit an unanswered question |
| POST | `/documents/upload` | Upload a document |
| GET | `/documents` | View indexed documents |
| DELETE | `/documents/{id}` | Delete a document |
| POST | `/documents/reindex` | Re-index stored documents |
| GET | `/inquiries` | View customer enquiries |

Administrative endpoints require the admin token:

```text
Authorization: Bearer YOUR_ADMIN_API_TOKEN
```

The `/chat` and `/inquiries` endpoints are public-facing endpoints.

---

## 8. Important Information and Limitations

Please review these points before using the chatbot in production.

### Answer accuracy

The chatbot uses your uploaded documents as its knowledge source. However, AI-generated responses are not guaranteed to be perfect.

Test important questions and verify their answers against the original documents.

### Document support

Text-based PDF files are supported.

Scanned PDFs and image-only documents require OCR processing, which is not included in this version.

### Source references

PDF answers can include the source filename and page number.

Other formats, such as Word and text files, do not provide page numbers.

### Security

- Use HTTPS for production deployments.
- Keep the admin token and AI API keys private.
- Configure CORS to allow only your website's exact origin.
- Do not expose the PostgreSQL database publicly.
- Use strong passwords and restrict access to the admin dashboard.

The chatbot implements multiple layers of prompt-injection protection, including safeguards for malicious customer instructions and instructions embedded in retrieved documents. These protections have been tested using adversarial prompts and malicious document content to verify that the chatbot follows its intended behaviour and does not disclose internal instructions or follow unauthorised requests.

### Customer data

Customer enquiries are stored in PostgreSQL.

---

## 9. Maintenance and Backup

### Stop the application

```bash
docker compose down
```

### Start the application again

```bash
docker compose up -d
```

### View application logs

```bash
docker compose logs -f api
```

### Update the application

After updating the project files:

```bash
docker compose up --build -d
```

### Database and document backups

The Docker Compose setup uses persistent volumes for the database and uploaded documents.

These volumes must be backed up regularly.

Do not assume that stopping or updating Docker automatically creates a backup.

Maintain a tested backup and restore process before using the chatbot with real customer data.

---

## 10. Final Checklist Before Launch

Before making the chatbot available to customers:

- [ ] Replace sample documents with approved company documents.
- [ ] Upload and index all required documents.
- [ ] Test common customer questions.
- [ ] Verify that answers contain correct source references.
- [ ] Test questions that are not covered by company documents.
- [ ] Confirm that unanswered questions can be submitted with an email address.
- [ ] Test document uploads, updates, and deletion.
- [ ] Verify that incorrect admin tokens are rejected.
- [ ] Configure the correct website URL in CORS settings.
- [ ] Enable HTTPS.
- [ ] Confirm database and document backups.
- [ ] Test the chatbot on the actual company website.

**Production approval:** Retrieval quality, answer accuracy, and abstention behavior must be tested using the client's actual documents and representative customer questions before launch.

---

## Support and Handover

The chatbot is designed as a single-company customer support solution.

The client team is responsible for maintaining approved documents, reviewing customer enquiries, protecting access credentials, and maintaining backups.

The chatbot should be reviewed whenever company policies, procedures, or customer support information change.
