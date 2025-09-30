import os
import shutil
import uuid
import glob
import logging
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Request, Depends, Form, BackgroundTasks
from sqlmodel import Session, select
from app.models.schemas import UploadResponse
from app.config import settings
from app.db import get_session
from app.models.models import Document, Case, User
from app.services.graph_store import graph_store

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("document_upload")

router = APIRouter()
# Simple in-memory status tracker (replace with DB for production)
processing_status = {}

@router.delete("/delete/{document_id}")
async def delete_document(document_id: str, request: Request, session: Session = Depends(get_session)):
	user_id = getattr(request.state, "user_id", "")
	if not user_id:
		raise HTTPException(status_code=401, detail="Not authenticated")
	# Delete from DB
	doc = session.exec(select(Document).where(Document.id == document_id, Document.owner_user_id == user_id)).first()
	if not doc:
		raise HTTPException(status_code=404, detail="Document not found")
	session.delete(doc)
	session.commit()
	return {"status": "deleted"}

@router.get("/case/{case_id}", response_model=List[dict])
async def list_documents_for_case(case_id: str, request: Request, session: Session = Depends(get_session)):
	user_id = getattr(request.state, "user_id", "")
	if not user_id:
		raise HTTPException(status_code=401, detail="Not authenticated")
	docs = list(session.exec(select(Document).where(Document.case_id == case_id, Document.owner_user_id == user_id)))
	return [
		{"id": d.id, "filename": d.filename, "uploaded_at": d.uploaded_at.isoformat()} for d in docs
	]

def process_documents_bg(file_infos, case_id, case_name, user_id, session, firm_name, firm_id, c, upload_ids):
	logger.info(f"Starting background document processing for case_id={case_id}, user_id={user_id}")
	from app.services.extract_text import extract_text
	supported_exts = [".txt", ".md", ".pdf", ".docx", ".pptx"]
	for info in file_infos:
		filename = info["filename"]
		file_path_win = info["file_path_win"]
		document_id = info["document_id"]
		document_name = info["document_name"]
		dir_path = info["dir_path"]
		file_ext = os.path.splitext(filename)[1].lower()
		logger.info(f"Processing file: {filename} (ext={file_ext}) at {file_path_win}")
		if file_ext not in supported_exts:
			logger.error(f"Unsupported file type: {filename}")
			processing_status[filename] = {"status": "error", "detail": "Unsupported file type."}
			continue
		processing_status[filename] = {"status": "extracting"}
		try:
			print("here")
			extracted_text = extract_text(file_path_win)
		except Exception as e:
			logger.error(f"Error extracting text from {filename}: {e}")
			processing_status[filename] = {"status": "error", "detail": str(e)}
			continue
		if extracted_text and info.get("exists") == False:
			text_path = os.path.join(dir_path, f"{document_name}_{document_id}.txt")
			os.makedirs(os.path.dirname(text_path), exist_ok=True)
			text_path_win = file_path_win.replace(filename, f"{document_name}_{document_id}.txt")
			with open(text_path_win, "w", encoding="utf-8") as txt_out:
				txt_out.write(extracted_text)
			logger.info(f"Extracted text written to {text_path_win}")
			processing_status[filename] = {"status": "extracted"}
		else:
			logger.error(f"Could not extract text from {filename}")
			processing_status[filename] = {"status": "error", "detail": f"Could not extract text from {filename}"}
			continue
		doc = Document(id=document_id, owner_user_id=firm_id, case_id=c.id, filename=filename)
		session.add(doc)
		session.commit()
		upload_ids.append(document_id)
		logger.info(f"Document {filename} indexed and DB updated.")
		processing_status[filename] = {"status": "indexed"}
	# Trigger GraphRAG indexing after all uploads are complete
	try:
		logger.info("Starting GraphRAG indexing...")
		processing_status["indexing"] = {"status": "running"}
		import asyncio
		loop = asyncio.new_event_loop()
		asyncio.set_event_loop(loop)
		loop.run_until_complete(graph_store.run_indexing())
		logger.info("GraphRAG indexing complete.")
		processing_status["indexing"] = {"status": "done"}
	except Exception as e:
		logger.error(f"Indexing failed: {e}")
		processing_status["indexing"] = {"status": "error", "detail": str(e)}

@router.post("/upload", response_model=UploadResponse)
async def upload_documents(
	request: Request,
	files: List[UploadFile] = File(...),
	case_id: str = Form(...),
	case_name: Optional[str] = Form(None),
	session: Session = Depends(get_session),
	background_tasks: BackgroundTasks = None
) -> UploadResponse:
	user_id = getattr(request.state, "user_id", "")
	if not user_id:
		raise HTTPException(status_code=401, detail="Not authenticated")
	c = session.exec(select(Case).where(Case.id == case_id, Case.owner_user_id == user_id)).first()
	if not c:
		if not case_name:
			raise HTTPException(status_code=400, detail="Unknown case_id; provide case_name to create")
		c = Case(id=case_id, owner_user_id=user_id, name=case_name)
		session.add(c)
		session.commit()
	from app.models.models import User
	user = session.exec(select(User).where(User.id == user_id)).first()
	if not user:
		raise HTTPException(status_code=404, detail="User not found")
	firm_name = user.username
	firm_id = user.id
	upload_ids: List[str] = []
	file_infos = []
	for f in files:
		exists = False
		print(f.filename, "******************")
		file_ext = os.path.splitext(f.filename or "")[1].lower()
		document_id = str(uuid.uuid4())
		document_name = os.path.splitext(f.filename)[0] if f.filename else f"document"
		dir_path = os.path.join(
			settings.upload_dir,
			f"{firm_name}_{firm_id}",
			f"{c.name}_{c.id}",
			f"{document_name}"
		)
		
		file_path = os.path.join(dir_path, f.filename)
		print(os.path.exists(file_path))
		if not os.path.exists(file_path):
			os.makedirs(dir_path, exist_ok=True)
			os.makedirs(os.path.dirname(file_path), exist_ok=True)
		else:
			exists = True
			processing_status[f.filename] = {"status": "skipped", "detail": "File already exists."}
			continue
		def win_long_path(path):
			if os.name == 'nt' and len(os.path.abspath(path)) > 240:
				abs_path = os.path.abspath(path)
				if not abs_path.startswith('\\\\?\\'):
					return '\\\\?\\' + abs_path
				return abs_path
			return path
		file_path_win = win_long_path(file_path)
		try:
			f.file.seek(0)
			with open(file_path_win, "wb") as out:
				shutil.copyfileobj(f.file, out)
		except Exception as e:
			processing_status[f.filename] = {"status": "error", "detail": str(e)}
			continue
		file_infos.append({
			"filename": f.filename,
			"file_path_win": file_path_win,
			"document_id": document_id,
			"document_name": document_name,
			"dir_path": dir_path,
			"exists": exists

		})
		processing_status[f.filename] = {"status": "queued"}
	# Start background processing with file paths
	background_tasks.add_task(process_documents_bg, file_infos, case_id, case_name, user_id, session, firm_name, firm_id, c, upload_ids)
	return UploadResponse(document_ids=upload_ids)

@router.delete("/delete_history")
async def delete_history(request: Request):
	user_id = getattr(request.state, "user_id", "")
	if not user_id:
		raise HTTPException(status_code=401, detail="Not authenticated")
	import shutil
	import os
	folders = ["input", "output"]
	for folder in folders:
		if os.path.exists(folder):
			shutil.rmtree(folder)
	return {"status": "deleted"}

@router.get("/status")
async def get_case_status(case_id: str):
    """
    Returns overall status for a case: 'processing', 'done', or 'error'.
    Checks all files and indexing status in processing_status.
    """
    statuses = list(processing_status.values())
    if not statuses:
        return {"status": "not_started"}
    # If any file or indexing is running/extracting/queued
    for s in statuses:
        if s.get("status") in ["queued", "extracting", "extracted", "running"]:
            return {"status": "processing"}
        if s.get("status") == "error":
            return {"status": "error"}
    # If all are indexed/done
    if any(s.get("status") == "done" or s.get("status") == "indexed" for s in statuses):
        return {"status": "done"}
    return {"status": "unknown"}


