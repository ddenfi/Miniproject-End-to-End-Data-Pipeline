from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

# Baca config dari ENV
# class Settings(BaseSettings):
#     openai_api_key: str
#     internal_api_key: str
#     app_env: str = "development"
#     model_config = SettingsConfigDict(
#         env_file = ".env", case_sensitive=False)

# settings = Settings()

app = FastAPI(
    title="Test API for AI Engineer",
    description="REST API practice for AI Engineer",
    version="1.2"
)

# def verify_api_key(x_api_key: str = Header(...)):
#     if x_api_key != settings.internal_api_key:
#         raise HTTPException(status_code=401)

PRODUCTS = [
    {"id": 1, "category": "electronics", "name": "Wireless Mouse"},
    {"id": 2, "category": "electronics", "name": "Mechanical Keyboard"},
    {"id": 3, "category": "clothing", "name": "Cotton T-Shirt"},
    {"id": 4, "category": "clothing", "name": "Denim Jacket"},
    {"id": 5, "category": "food", "name": "Instant Noodles"},
    {"id": 6, "category": "food", "name": "Green Tea Pack"},
    {"id": 7, "category": "electronics", "name": "USB-C Hub"},
]

# Route awal tanpa argumen
@app.get("/", tags=["Intro"],
         summary="Home Route",
         description="This is the default route of API")
def read_root():
    return {"message":"Hello, AI Engineer!"}

@app.get("/check_status", tags=["Intro"])
def health_check():
    return {"status":"ok"}

@app.get("/products", tags=["Product"])
def get_products(category: Optional[str] = None, limit: Optional[int] = None):
    hasil = PRODUCTS 

    # Filter by category
    if category is not None:
        hasil = [item for item in hasil if item["category"] == category]
    
    # Limit jumlah hasil (kalau ada)
    if limit is not None:
        hasil = hasil[:limit]
    return hasil

# Path parameter Validation Check
@app.get("/product/{product_id}" , tags=["Product"])
def get_product(product_id: int):
    return {"product_id": product_id, "name": f"Product {product_id}"}

# Class User
class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    email: str
    age: int = Field(ge=0, le=120)

@app.post("/users", status_code=201, tags=["User"])
def create_user(user: UserCreate):
    return {"id":1, "name": user.name, "email": user.email, 
            "age": user.age}

# Analisa dan Validasi
class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    threshold:float = Field(ge=0.0, le=1.0)

@app.post("/analyze" , tags=["AI Practice"])
def analyze_text(req: AnalyzeRequest):
    # Dummy Response - Ini response klasifikasi
    return{
        "label": "positif",
        "confidence": 0.85,
        "input_text": req.text,
        "treshold_used": req.threshold
    }