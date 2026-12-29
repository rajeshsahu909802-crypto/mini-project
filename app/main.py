from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from . import ai, models, schemas
from .database import Base, engine, get_db

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Local AI-Powered CRUD API")

INDEX_PAGE = Path(__file__).resolve().parent / "static" / "index.html"


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(INDEX_PAGE)


@app.get("/health")
def health():
    return {"status": "ok"}


# ---------- Notes (CRUD) ----------

def find_note(note_id: int, db: Session) -> models.Note:
    # SQLite ids are 64-bit; a bigger number would crash the query.
    note = db.get(models.Note, note_id) if 0 < note_id < 2**63 else None
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.post("/notes", status_code=201, response_model=schemas.NoteOut)
def create_note(data: schemas.NoteIn, db: Session = Depends(get_db)):
    note = models.Note(title=data.title, content=data.content)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@app.get("/notes", response_model=list[schemas.NoteOut])
def list_notes(db: Session = Depends(get_db)):
    return db.query(models.Note).order_by(models.Note.id).all()


@app.get("/notes/{note_id}", response_model=schemas.NoteOut)
def get_note(note_id: int, db: Session = Depends(get_db)):
    return find_note(note_id, db)


@app.put("/notes/{note_id}", response_model=schemas.NoteOut)
def update_note(note_id: int, data: schemas.NoteIn, db: Session = Depends(get_db)):
    note = find_note(note_id, db)
    note.title = data.title
    note.content = data.content
    db.commit()
    db.refresh(note)
    return note


@app.delete("/notes/{note_id}")
def delete_note(note_id: int, db: Session = Depends(get_db)):
    note = find_note(note_id, db)
    db.delete(note)
    db.commit()
    return {"message": "Note deleted"}


# ---------- Local AI ----------

@app.post("/ai/ask", response_model=schemas.QAOut)
def ask_ai(data: schemas.Question, db: Session = Depends(get_db)):
    try:
        answer = ai.ask_model(data.question)
    except ai.AIError as error:
        raise HTTPException(status_code=503, detail=str(error))

    row = models.QAHistory(question=data.question, answer=answer)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@app.get("/ai/history", response_model=list[schemas.QAOut])
def ai_history(db: Session = Depends(get_db)):
    return db.query(models.QAHistory).order_by(models.QAHistory.id).all()
