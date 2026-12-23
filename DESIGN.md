\# System Design



\## 1. Architecture Overview



The application follows a modular, layered architecture built with FastAPI, PostgreSQL, and an LLM-based agent.



The main request flow is:



1\. The user authenticates through the API.

2\. The API identifies the user's role and branch scope.

3\. The assistant agent receives the message and conversation history.

4\. The agent selects and invokes authorized tools when needed.

5\. Tool handlers execute business logic, analytics queries, or knowledge retrieval.

6\. The agent generates a response using the tool results.

7\. Messages, tool calls, and results are persisted for traceability.



\## 2. Main Components



\- \*\*API Layer:\*\* FastAPI endpoints for authentication, assistant conversations, analytics, and quotations.

\- \*\*Authentication and Authorization:\*\* JWT-based authentication, password hashing, role checks, and branch-level access control.

\- \*\*Agent Layer:\*\* Coordinates LLM requests, tool selection, execution, conversation context, and response generation.

\- \*\*Tool Registry:\*\* Defines available tools, validates arguments against JSON schemas, and dispatches calls to registered handlers.

\- \*\*Analytics Layer:\*\* Executes PostgreSQL queries for sales, services, overdue balances, active customers, and customer history.

\- \*\*RAG Layer:\*\* Loads complete knowledge documents, generates embeddings through OpenRouter, retrieves relevant documents using pgvector, and generates cited answers.

\- \*\*Quotation Layer:\*\* Handles quotation previews, confirmations, creation, and void operations with transactional safeguards.

\- \*\*Database Layer:\*\* Separates application-owned tables under the `app` schema from ERP source data under the `source` schema.



\## 3. Security and Access Control



\- Users authenticate using JWT access tokens.

\- Passwords are stored as secure hashes.

\- Sales users can access data belonging to their assigned branch.

\- Analysts have read-only access to permitted reports and knowledge tools.

\- Administrators can access company-wide data.

\- Branch scope is derived from the authenticated user, not from arbitrary client input.

\- Tool availability is determined by the user's role.



\## 4. Retrieval-Augmented Generation



Knowledge documents are stored as complete retrieval units; documents are not split into overlapping chunks.



Each document has an embedding and metadata including its document ID, title, validity period, source path, and content hash.



Retrieval uses vector similarity and filters documents by their validity dates. The answer generator is instructed to use retrieved sources, identify insufficient information, and cite document IDs.



Citation validation checks that cited document IDs exist among the retrieved documents.



\## 5. Tool Execution and Auditability



The assistant uses schema-validated tools for analytics, knowledge retrieval, and quotation previews.



Tool calls and their results are recorded in the conversation history. Failed tool calls are handled without blindly repeating the same failed request.



Quotation creation and voiding are separate explicit API operations. They require a preview and confirmation by the same user. Database transactions and idempotency protections help prevent duplicate or partially completed operations.



\## 6. Important Design Decisions



\- PostgreSQL is used for structured business data and application persistence.

\- pgvector supports semantic retrieval of knowledge documents.

\- OpenRouter provides access to chat and embedding models.

\- Business calculations are performed by application code and SQL, not invented by the LLM.

\- Authorization is enforced in the backend and tool handlers.

\- Knowledge validity dates are applied during retrieval to support date-aware answers.

\- Complete documents are retained as single retrieval units to preserve their full context.