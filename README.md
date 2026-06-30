# 🤖 AI Chatbot Using LLM & RAG

An AI-powered chatbot built using Retrieval-Augmented Generation (RAG), Google Gemini, Pinecone Vector Database, and Streamlit. The application allows users to upload PDF documents and ask questions based on document content using semantic search and conversational memory.

## 🚀 Live Demo

* Application: https://ai-chatbot-using-llm-rag.streamlit.app/


## Features

* Upload PDF documents through the Streamlit interface
* Extract text from PDF files
* Intelligent text chunking
* Store document embeddings in Pinecone
* Semantic search using vector similarity
* Conversational AI powered by Google Gemini
* Chat memory for follow-up questions
* Retrieval-Augmented Generation (RAG)
* Clean ChatGPT-style interface
* Streamlit frontend
* Multi-turn conversation support

## Tech Stack

### Frontend

* Streamlit

### AI Model

* Google Gemini

### Vector Database

* Pinecone

### Backend

* Python

### PDF Processing

* PyPDF

### Environment Management

* Python Dotenv

## Architecture

```text
User Query
    ↓
Conversation Memory
    ↓
Question Rewriting
    ↓
Pinecone Retrieval
    ↓
Relevant Chunks
    ↓
Gemini LLM
    ↓
Response Generation
    ↓
Answer
```

## Project Structure

```text
AI_Chatbot_Using_LLM&RAG/
│
├── frontend.py
│
├── app/
│   ├── chunker.py
│   ├── ingest_service.py
│   ├── memory.py
│   ├── pdf_loader.py
│   ├── rag_chat.py
│   ├── chat.py
│   ├── main.py
│   └── uploader.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

Clone the repository:

```bash
git clone https://github.com/ashishjadhav-001/AI-Chatbot-Using-LLM-RAG
cd AI_Chatbot-Using-LLM-RAG
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment:

### Windows

```bash
.venv\Scripts\activate
```

### Linux / Mac

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=YOUR_GOOGLE_API_KEY
PINECONE_API_KEY=YOUR_PINECONE_API_KEY
PINECONE_INDEX=YOUR_PINECONE_INDEX
```

## Run the Application

```bash
streamlit run frontend.py
```

Open:

```text
http://localhost:8501
```

## How to Use

1. Launch the application.
2. Upload a PDF document.
3. Wait for the document to be processed and indexed.
4. Ask questions related to the uploaded document.
5. Continue the conversation using follow-up questions.
6. Clear chat history whenever needed.

## Example Questions

```text
What is supervised learning?

Explain reinforcement learning.

What are the advantages of machine learning?

Give me an example.

Summarize the document.

What is Retrieval-Augmented Generation?
```

## Key Concepts Implemented

* Retrieval-Augmented Generation (RAG)
* Semantic Search
* Vector Embeddings
* Pinecone Vector Database
* Conversational Memory
* Question Rewriting
* Prompt Engineering
* Context-Aware Retrieval
* PDF Processing
* Large Language Models (LLMs)

## Future Enhancements

* Multiple Chat Sessions
* User Authentication
* Chat Export
* Multi-PDF Support
* Docker Deployment
* Cloud Deployment
* Hybrid Search
* Response Citations
* Reranking Pipeline

## Author

Ashish Jadhav

## License

This project is intended for educational, learning, and portfolio purposes.
