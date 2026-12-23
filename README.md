\# Enterprise AI Sales Assistant



An enterprise-grade AI-powered sales assistant built with \*\*Python, FastAPI, PostgreSQL, OpenRouter, Tool Calling, and Retrieval-Augmented Generation (RAG)\*\*.



The system enables authenticated users to query business analytics, retrieve company policies, review quotation requests, and interact with enterprise data through a conversational AI interface.



\## Key Features



\- \*\*AI Agent:\*\* Multi-turn conversational assistant with LLM-based tool selection and execution.

\- \*\*Tool Calling:\*\* Structured function calling with JSON Schema validation and execution tracking.

\- \*\*Persian RAG:\*\* Semantic retrieval over company knowledge documents using embeddings and PostgreSQL with pgvector.

\- \*\*Temporal Retrieval:\*\* Knowledge documents are filtered according to their validity dates.

\- \*\*Business Analytics:\*\* Net sales, top services, overdue balances, active customers, monthly comparisons, and customer purchase history.

\- \*\*Role-Based Access Control:\*\* Separate permissions for sales representatives, analysts, and administrators.

\- \*\*Branch-Level Isolation:\*\* Sales and analytics data are restricted according to the authenticated user's branch.

\- \*\*Quotation Workflow:\*\* Preview, explicit confirmation, creation, and cancellation with transaction safety and idempotency.

\- \*\*Auditability:\*\* Conversation history and tool execution traces.

\- \*\*Automated Tests:\*\* Unit, permission, transaction, and concurrency tests.



\## Technology Stack



| Component | Technology |

|---|---|

| Backend | Python, FastAPI |

| Database | PostgreSQL |

| Vector Search | pgvector |

| ORM | SQLAlchemy |

| Data Validation | Pydantic |

| AI Provider | OpenRouter |

| Chat Model | Qwen3.6 Flash |

| Embedding Model | Qwen3 Embedding 8B |

| Authentication | JWT |

| Password Hashing | Argon2 |

| Testing | Pytest |

| Infrastructure | Docker Compose |



\## Project Structure



```text

Enterprise-AI-Sales-Assistant/

│

├── app/

│   ├── ai/

│   │   ├── agent.py

│   │   ├── conversation\_service.py

│   │   ├── llm/

│   │   └── rag/

│   ├── analytics/

│   ├── api/

│   ├── core/

│   ├── database/

│   ├── quotations/

│   ├── tools/

│   └── main.py

│

├── erp/

│   ├── init/

│   ├── knowledge/

│   └── compose.yaml

│

├── scripts/

├── tests/

│   ├── unit/

│   └── transactions/

│

├── .env.example

├── .gitignore

├── DESIGN.md

├── README.md

└── requirements.txt

```



\## Prerequisites



\- Python 3.12+

\- Docker Desktop

\- Git

\- An OpenRouter API key



\## Installation and Setup



\### 1. Clone the repository



```bash

git clone <repository-url>

cd Enterprise-AI-Sales-Assistant

```



\### 2. Create a virtual environment



Windows CMD:



```cmd

python -m venv .venv

.venv\\Scripts\\activate.bat

```



\### 3. Install dependencies



```cmd

pip install -r requirements.txt

```



\### 4. Configure environment variables



Create your local `.env` file from the example:



```cmd

copy .env.example .env

```



Update `.env` with your own configuration:



```dotenv

APP\_NAME=Enterprise AI Sales Assistant



DATABASE\_URL=postgresql+psycopg://erp:local\_demo@127.0.0.1:55432/erp



JWT\_SECRET=YOUR\_SECURE\_SECRET



OPENROUTER\_API\_KEY=YOUR\_OPENROUTER\_API\_KEY



OPENROUTER\_BASE\_URL=https://openrouter.ai/api/v1



OPENROUTER\_EMBEDDING\_MODEL=qwen/qwen3-embedding-8b



OPENROUTER\_CHAT\_MODEL=qwen/qwen3.6-flash

```



Never commit `.env` or real API credentials to version control.



\### 5. Start PostgreSQL and pgvector



```cmd

docker compose -f erp\\compose.yaml up -d --wait

```



The database is exposed locally on port `55432`.



\### 6. Initialize application data



Run the database setup and user initialization scripts provided in the `scripts/` directory according to their configuration.



The starter database includes customers, services, invoices, invoice lines, and payment records.



\### 7. Index knowledge documents



```cmd

python scripts/index\_knowledge.py

```



This indexes the knowledge documents in `erp/knowledge/` for semantic retrieval.



\### 8. Start the API server



```cmd

uvicorn app.main:app --reload

```



The API will be available at:



```text

http://127.0.0.1:8000

```



Interactive API documentation:



```text

http://127.0.0.1:8000/docs

```



\## API Overview



\### Authentication



\- `POST /auth/login`

\- `GET /auth/me`



\### Assistant



\- `POST /assistant/conversations`

\- `GET /assistant/conversations/{conversation\_id}`

\- `POST /assistant/chat`



\### Analytics



\- `GET /analytics/net-sales`

\- `GET /analytics/top-services`

\- `GET /analytics/overdue-balances`

\- `GET /analytics/active-customers`

\- `GET /analytics/compare-months`

\- `GET /analytics/customer-history/{customer\_id}`



\### Quotations



\- `POST /quotations/preview`

\- `POST /quotations/confirm`

\- `POST /quotations/create`

\- `POST /quotations/void/preview`

\- `POST /quotations/void`



Authentication is required for protected endpoints. See `/docs` for request parameters and response schemas.



\## User Roles and Permissions



| Role | Access |

|---|---|

| Sales Representative | Branch-scoped analytics and quotation operations |

| Analyst | Read-only analytics and knowledge retrieval |

| Administrator | Company-wide access and administrative operations |



Branch restrictions are enforced by the backend using the authenticated user's identity and permissions.



\## RAG Architecture



The knowledge retrieval pipeline consists of:



1\. Loading Markdown knowledge documents.

2\. Extracting document metadata and validity periods.

3\. Generating embeddings through OpenRouter.

4\. Storing vectors and metadata in PostgreSQL with pgvector.

5\. Retrieving relevant documents using cosine similarity.

6\. Applying temporal validity filters.

7\. Generating Persian answers grounded in retrieved documents.

8\. Validating document citations before returning the answer.



Each knowledge document is treated as a complete retrieval unit.



\## Quotation Safety



Quotation operations follow an explicit approval workflow:



1\. Preview the requested quotation.

2\. Display the customer, service, quantity, pricing, discount, and final amount.

3\. Obtain explicit confirmation from the authenticated user.

4\. Create the quotation transactionally.

5\. Preserve quotation history and audit events.



Cancellation also requires a preview and explicit confirmation. Repeated requests are protected through idempotency controls.



\## Running Tests



Run the complete test suite:



```cmd

python -m pytest -v

```



Current test coverage includes:



\- Agent and tool-calling behavior

\- Tool schema validation

\- Role-based tool access

\- Branch-level permission isolation

\- RAG document loading

\- Conversation management

\- Quotation transaction rollback

\- Concurrent quotation confirmation



\## Security Notes



\- Keep API keys and secrets in `.env`.

\- Use a strong, unique JWT secret outside local development.

\- Do not expose database credentials publicly.

\- Enforce authorization on the backend, not through model instructions.

\- Do not treat LLM output as an authorization decision.

\- Keep audit records for sensitive business operations.



\## License



Add an appropriate license before distributing this project publicly.