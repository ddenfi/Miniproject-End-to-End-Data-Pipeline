# Mini Project 2: End-to-End Data Pipeline API

Lanjutan dari Sesi 9 dan Sesi 10. Data artikel hasil scraping (jalur ETL) dan data IBM HR Attrition (jalur ELT) yang sudah ada di PostgreSQL sekarang bisa diakses lewat REST API berbasis FastAPI.

Semua kode mini project ada di folder `Sesi 9`:

| File | Isi |
|------|-----|
| `pipeline.py`, `scraper.py`, `cleaner.py` | Pipeline Sesi 9 untuk mengisi database |
| `db.py` | Koneksi database dan semua query, termasuk query baru untuk mini project ini |
| `main.py` | Aplikasi FastAPI dengan 4 endpoint baru |
| `test_main.py` | Tes endpoint terhadap database asli |
| `Mini Project 2.postman_collection.json` | Collection Postman untuk 7 screenshot laporan |

## Menjalankan

```bash
cd "Sesi 9"
pip install -r requirements.txt
cp .env.example .env   # lalu isi DATABASE_URL, STUDENT_NAME, INTERNAL_API_KEY
python pipeline.py --attrition-csv employee_attrition.csv   # kalau tabel belum terisi
uvicorn main:app --reload
```

Dokumentasi interaktif tersedia di http://localhost:8000/docs. Klik tombol Authorize lalu masukkan API key supaya bisa mencoba endpoint dari browser.

Tes dijalankan dengan `python -m pytest test_main.py -q`.

## Autentikasi

Semua endpoint di bawah butuh header `X-API-Key` yang nilainya sama dengan `INTERNAL_API_KEY` di `.env`. Request tanpa key atau dengan key yang salah dibalas `401`.

```bash
curl -H "X-API-Key: <key>" http://localhost:8000/articles/stats
```

## Endpoint

### GET /articles/search

Mencari artikel dengan filter opsional dan pagination.

| Parameter | Default | Keterangan |
|-----------|---------|------------|
| `source` | - | Filter source, misalnya `bbc` atau `nytimes` |
| `title` | - | Pencarian sebagian judul, tidak peduli huruf besar/kecil |
| `date_from` | - | `YYYY-MM-DD`, `published_at >= date_from` |
| `date_to` | - | `YYYY-MM-DD`, `published_at <= date_to` (sampai akhir hari itu) |
| `page` | 1 | Mulai dari 1 |
| `per_page` | 10 | Maksimal 50 |

Hasil diurutkan dari artikel terbaru. Query memakai `LIMIT per_page OFFSET (page - 1) * per_page`, dan `total_pages` dihitung dengan `math.ceil(total_items / per_page)`. Format tanggal yang salah atau `per_page` di atas 50 dibalas `422`.

```json
{ "data": [ ... ], "page": 1, "per_page": 10, "total_items": 531, "total_pages": 54 }
```

### GET /articles/stats

Total artikel dan jumlah per source, dari `count_articles_by_source()` di `db.py` (`GROUP BY source`).

```json
{
  "total_articles": 531,
  "by_source": { "books.toscrape": 200, "quotes.toscrape": 100, "nytimes": 94, "bbc": 43, "cnn": 40, "aljazeera": 25, "techcrunch": 20, "skynews": 9 }
}
```

### GET /attrition/department/{dept_name}

Statistik satu department. Nama department tidak peka huruf besar/kecil, jadi `sales` juga cocok dengan `Sales`. Kalau department tidak ada, balasannya `404`. Tiga karyawan dengan gaji tertinggi diambil memakai `RANK() OVER (ORDER BY "MonthlyIncome" DESC)`.

```json
{
  "department": "Sales",
  "total_employees": 446,
  "attrition_count": 92,
  "attrition_rate": 0.2063,
  "avg_income": 6959.17,
  "min_income": 1052,
  "max_income": 19847,
  "top_earners": [
    { "EmployeeNumber": 1282, "JobRole": "Manager", "MonthlyIncome": 19847 },
    { "EmployeeNumber": 1038, "JobRole": "Manager", "MonthlyIncome": 19845 },
    { "EmployeeNumber": 1740, "JobRole": "Manager", "MonthlyIncome": 19833 }
  ]
}
```

### GET /attrition/risk-profile

Karyawan yang lembur (`OverTime = 'Yes'`), bekerja kurang dari 3 tahun, dan gajinya di bawah rata-rata department-nya. Rata-rata department dihitung dalam CTE `dept_avg` lalu di-join ke tabel karyawan. Parameter `limit` default 20, maksimal 100. Hasil diurutkan dari gaji terendah, dan `total_high_risk` menunjukkan jumlah semua karyawan yang masuk kriteria sebelum dipotong `limit`.

```json
{
  "criteria": { "OverTime": "Yes", "YearsAtCompany": "< 3", "MonthlyIncome": "< rata-rata department" },
  "total_high_risk": 82,
  "limit": 20,
  "data": [
    { "EmployeeNumber": 701, "Department": "Research & Development", "JobRole": "Research Scientist", "OverTime": "Yes", "YearsAtCompany": 1, "MonthlyIncome": 1009, "dept_avg_income": 6281.25, "Attrition": "Yes" }
  ]
}
```

## Screenshot Postman

Import `Sesi 9/Mini Project 2.postman_collection.json` ke Postman, buka tab Variables pada collection, lalu isi `api_key` dengan nilai `INTERNAL_API_KEY`. Delapan request di dalamnya sudah berurutan sesuai daftar screenshot di laporan. Request 7a sengaja tidak mengirim API key untuk menunjukkan respons `401`, sedangkan 7b mengirimnya dan mendapat `200`.
