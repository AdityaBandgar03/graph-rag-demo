# GraphRAG Condensed Project

A comprehensive GraphRAG-based document analysis system with FastAPI backend and React frontend for processing and querying documents using graph-based retrieval augmented generation.

## Features

- Document upload and processing (PDF, DOCX, PPTX, images)
- OCR support for image-based documents
- Graph-based knowledge extraction using Microsoft GraphRAG
- Interactive web interface for document management and querying
- User authentication and case management
- Support for multiple document formats

## Prerequisites

Before setting up the project, you need to install the following system dependencies:

### System Dependencies

#### 1. Install Tesseract OCR

**Windows:**
```bash
# Download and install from: https://github.com/UB-Mannheim/tesseract/wiki
# Or using chocolatey:
choco install tesseract

# Or using scoop:
scoop install tesseract
```

**macOS:**
```bash
brew install tesseract
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install tesseract-ocr
```

#### 2. Install Poppler

**Windows:**
```bash
# Download from: https://poppler.freedesktop.org/
# Or using chocolatey:
choco install poppler

# Or using conda:
conda install -c conda-forge poppler
```

**macOS:**
```bash
brew install poppler
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install poppler-utils
```

#### 3. Install Python (Version < 3.12)

**Important:** GraphRAG requires Python version less than 3.12. Recommended versions: 3.9, 3.10, or 3.11.

- Download from: https://www.python.org/downloads/
- Make sure to add Python to your PATH during installation

#### 4. Install Node.js (for frontend)

- Download from: https://nodejs.org/
- Recommended version: Node.js 18 or higher

## Project Setup

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd graphrag_condensed
```

### 2. Create Python Virtual Environment

**Windows:**
```bash
# Navigate to project root
cd /path/to/graphrag_condensed

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate
```

**macOS/Linux:**
```bash
# Navigate to project root
cd /path/to/graphrag_condensed

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate
```

### 3. Install Python Dependencies

```bash
# Make sure virtual environment is activated
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Environment Configuration

Create a `.env` file in the project root and configure the following variables:

```env
# OpenAI API Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_API_BASE=https://api.openai.com/v1

# JWT Secret Key
JWT_SECRET_KEY=your_jwt_secret_key_here

# Database Configuration (SQLite by default)
DATABASE_URL=sqlite:///./app.db

# Other configurations
UPLOAD_DIRECTORY=./input
OUTPUT_DIRECTORY=./output
```

### 5. Initialize Database

```bash
# Run the application once to initialize the database
python -c "from app.db import init_db; init_db()"
```

## Running the Application

### Backend Server

**Windows:**
```bash
# Make sure you're in the project root and virtual environment is activated
.\venv\Scripts\activate
uvicorn app.main:app --port 8002 --host localhost --reload
```

**macOS/Linux:**
```bash
# Make sure you're in the project root and virtual environment is activated
source venv/bin/activate
uvicorn app.main:app --port 8002 --host localhost --reload
```

The backend API will be available at: `http://localhost:8002`

### Frontend Server

**Windows:**
```bash
# Navigate to web directory
cd web

# Install dependencies (first time only)
npm install

# Start development server
npm run dev
```

**macOS/Linux:**
```bash
# Navigate to web directory
cd web

# Install dependencies (first time only)
npm install

# Start development server
npm run dev
```

The frontend will be available at: `http://localhost:5173`

## API Documentation

Once the backend is running, you can access the interactive API documentation at:
- Swagger UI: `http://localhost:8002/docs`
- ReDoc: `http://localhost:8002/redoc`

## Project Structure

```
graphrag_condensed/
├── app/                    # FastAPI backend
│   ├── routers/           # API route handlers
│   ├── services/          # Business logic services
│   ├── models/            # Database models
│   ├── middleware/        # Custom middleware
│   └── main.py           # FastAPI application entry point
├── web/                   # React frontend
│   ├── src/              # React source code
│   ├── package.json      # Node.js dependencies
│   └── vite.config.ts    # Vite configuration
├── ragtest/               # GraphRAG configuration
│   └── settings.yaml     # GraphRAG settings
├── requirements.txt       # Python dependencies
├── README.md             # This file
└── .env                  # Environment variables (create this)
```

## Usage

1. **Start both servers** (backend and frontend)
2. **Open your browser** to `http://localhost:5173`
3. **Create an account** or login
4. **Create a new case** for organizing your documents
5. **Upload documents** (PDF, DOCX, PPTX, images)
6. **Process documents** using GraphRAG
7. **Query your documents** using natural language

## Troubleshooting

### Common Issues

1. **Import Error for sqlmodel:**
   - Make sure virtual environment is activated
   - Run `pip install -r requirements.txt` again

2. **OCR not working:**
   - Verify Tesseract is installed and in PATH
   - Check if Poppler is properly installed

3. **PDF processing fails:**
   - Ensure Poppler is installed for pdf2image
   - Check if the PDF file is not corrupted

4. **Frontend build errors:**
   - Delete `node_modules` and `package-lock.json`
   - Run `npm install` again

5. **GraphRAG processing fails:**
   - Check your OpenAI API key in `.env`
   - Ensure you have sufficient API credits

### Performance Tips

- Use smaller documents for faster processing during development
- Consider using local LLM models for cost-effective processing
- Monitor your OpenAI API usage to avoid unexpected charges

## Dependencies

### Python Packages (requirements.txt)
- FastAPI - Web framework
- GraphRAG - Graph-based RAG implementation
- SQLModel - Database ORM
- Pytesseract - OCR functionality
- pdf2image - PDF to image conversion
- And many more...

### Node.js Packages (web/package.json)
- React - Frontend framework
- Vite - Build tool
- TypeScript - Type safety
- And more...


