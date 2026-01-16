# main.py
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
import models, schemas
from database import SessionLocal, engine
from email_sender import send_email
from openai import OpenAI
import config

# Create tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI()

client = OpenAI(api_key=config.OPENAI_API_KEY)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def root():
    return {"status": "AI Email Automation Server Running"}

@app.post("/contacts/")
def add_contact(contact: schemas.ContactCreate, db: Session = Depends(get_db)):
    db_contact = models.Contact(name=contact.name, email=contact.email)
    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    return db_contact

@app.get("/contacts/")
def list_contacts(db: Session = Depends(get_db)):
    return db.query(models.Contact).all()

@app.post("/send-emails/")
def send_emails(db: Session = Depends(get_db)):
    contacts = db.query(models.Contact).all()
    sent = []
    for contact in contacts:
        if not contact.email:
            continue

        prompt = f"Write a friendly, professional welcome email for {contact.name}."
        response = client.responses.create(model="gpt-4.1-mini", input=prompt)
        message = response.output_text

        send_email(to_email=contact.email,
                   subject="Welcome to GEOANALTECH",
                   message=message)

        sent.append(contact.email)

    return {"emails_sent": sent}
