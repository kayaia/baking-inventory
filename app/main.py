import csv
from fastapi.responses import StreamingResponse
from io import StringIO

from fastapi import FastAPI
from .database import engine
from .models import Base

from sqlalchemy.orm import Session
from fastapi import Depends
from .models import InventoryItem
from .database import SessionLocal

from fastapi import Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi import Request

from fastapi.responses import RedirectResponse

from fastapi import Form

app = FastAPI(title="Baking Inventory App")
templates = Jinja2Templates(directory="app/templates")

# Create all tables in the database
Base.metadata.create_all(bind=engine)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/", response_class=HTMLResponse)
def home_page(request: Request, search: str = "", db: Session = Depends(get_db)):
    query = db.query(InventoryItem)
    if search:
        query = query.filter(
            (InventoryItem.name.contains(search)) |
            (InventoryItem.category.contains(search))
        )
    items = query.all()

    # calculate total quantity
    total_quantity = sum(item.quantity for item in items)

    return templates.TemplateResponse("index.html", {
        "request": request,
        "items": items,
        "search": search,
        "total_quantity": total_quantity
    })


@app.get("/")
def home():
    return {"message": "Baking Inventory is running 🎂"}

@app.post("/items/")
def add_item(
    name: str,
    category: str,
    quantity: float,
    unit: str,
    db: Session = Depends(get_db)
):
    item = InventoryItem(
        name=name,
        category=category,
        quantity=quantity,
        unit=unit
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

@app.get("/items/")
def get_items(db: Session = Depends(get_db)):
    return db.query(InventoryItem).all()

@app.post("/add-item")
def add_item_form(
    request: Request,
    name: str = Form(...),
    category: str = Form(...),
    quantity: float = Form(...),
    unit: str = Form(...),
    db: Session = Depends(get_db)
):
    item = InventoryItem(
        name=name,
        category=category,
        quantity=quantity,
        unit=unit
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    # redirect back to home page
    items = db.query(InventoryItem).all()
    return templates.TemplateResponse("index.html", {"request": request, "items": items})

@app.get("/delete-item/{item_id}")
def delete_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if item:
        db.delete(item)
        db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.get("/edit-item/{item_id}", response_class=HTMLResponse)
def edit_item_page(request: Request, item_id: int, db: Session = Depends(get_db)):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    return templates.TemplateResponse("edit_item.html", {"request": request, "item": item})

@app.post("/edit-item/{item_id}")
def edit_item_submit(
    item_id: int,
    name: str = Form(...),
    category: str = Form(...),
    quantity: float = Form(...),
    unit: str = Form(...),
    db: Session = Depends(get_db)
):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if item:
        item.name = name
        item.category = category
        item.quantity = quantity
        item.unit = unit
        db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.get("/export")
def export_csv(db: Session = Depends(get_db)):
    items = db.query(InventoryItem).all()

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "Category", "Quantity", "Unit"])
    for item in items:
        writer.writerow([item.name, item.category, item.quantity, item.unit])

    output.seek(0)
    return StreamingResponse(output, media_type="text/csv", headers={"Content-Disposition": "attachment; filename=inventory.csv"})
