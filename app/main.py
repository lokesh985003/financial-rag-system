from fastapi import (FastAPI,Depends,UploadFile,File,Form)
from fastapi.security import (HTTPBearer,HTTPAuthorizationCredentials)
import shutil
from app.database import (engine,Base,SessionLocal)
from app.models.user import User
from app.models.document import Document
from app.schemas.user_schema import (UserCreate,UserLogin)
from app.auth.hashing import (hash_password,verify_password)
from app.auth.token import (create_access_token,verify_token)
from app.rag.rag_service import (index_document,search_documents)
Base.metadata.create_all(bind=engine)
app = FastAPI()
security = HTTPBearer()
@app.get("/")
def home():
    return {"message": "Financial Document Management API"}
@app.post("/auth/register")
def register(user: UserCreate):
    db = SessionLocal()
    hashed_password = hash_password(user.password)
    new_user = User(username=user.username,email=user.email,password=hashed_password,role=user.role)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User registered successfully","username": new_user.username,"role": new_user.role}
@app.post("/auth/login")
def login(user: UserLogin):
    db = SessionLocal()
    existing_user = db.query(User).filter(User.username == user.username).first()
    if not existing_user:
        return {"message": "Invalid username"}
    if not verify_password(user.password,existing_user.password):
        return {"message": "Invalid password"}
    access_token = create_access_token(data={"sub": existing_user.username,"role": existing_user.role})
    return {"access_token": access_token,"token_type": "bearer","role": existing_user.role}
@app.get("/protected")
def protected_route(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    username = verify_token(token)
    if not username:
        return {"message": "Invalid token"}
    return {"message": "Protected route accessed","user": username}
@app.post("/documents/upload")
def upload_document(title: str = Form(...),company_name: str = Form(...),document_type: str = Form(...),uploaded_by: str = Form(...),file: UploadFile = File(...)):
    file_location = f"uploaded_documents/{file.filename}"
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file,buffer)
    db = SessionLocal()
    new_document = Document(title=title,company_name=company_name,document_type=document_type,uploaded_by=uploaded_by,file_path=file_location)
    db.add(new_document)
    db.commit()
    db.refresh(new_document)
    return {"message": "Document uploaded successfully","document_id": new_document.id,"filename": file.filename}
@app.get("/documents")
def get_documents():
    db = SessionLocal()
    documents = db.query(Document).all()
    return documents
@app.get("/documents/{document_id}")
def get_document(document_id: int):
    db = SessionLocal()
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        return {"message": "Document not found"}
    return document
@app.delete("/documents/{document_id}")
def delete_document(document_id: int):
    db = SessionLocal()
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        return {"message": "Document not found"}
    db.delete(document)
    db.commit()
    return {"message": "Document deleted successfully"}
@app.post("/rag/index-document/{document_id}")
def index_rag_document(document_id: int):
    db = SessionLocal()
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        return {"message": "Document not found"}
    total_chunks = index_document(document_id,document.file_path)
    return {"message": "Document indexed successfully","chunks_created": total_chunks}
@app.post("/rag/search")
def rag_search(query: str):
    results = search_documents(query)
    return results