Fast API POSTMAN Collection Import

1\. Buka Postman Desktop 

2\. Buat workspace jika belum, jika sudah maka pilih workspace 

3\. Drag and drop collection ke sisi collection

4\. Jalankan request yang ada



Docs

1\. Jalankan FASTAPI dengan **uvicorn main\_starter:app --reload**  atau **python -m uvicorn main\_starter:app --reload** (ini hanya untuk Path python yang belum dimasukkan ke environment variable)

2\. Buka docs dengan cara http://localhost:8000/docs atau http://localhost:8000/redoc



Note: Metode Curl untuk yang belum bisa menjalankan postman

**curl -v http://localhost:8000/route-yang-dituju** --> Untuk GET



Untuk POST

**curl -v -X POST http://localhost:8000/route-yang-dituju \\**  

&#x20; **-H "Content-Type: application/json" \\**

&#x20; **-d '{"key1": "value1", "key2": "value2"}'**
