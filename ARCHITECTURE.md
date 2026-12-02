# Arsitektur Aplikasi (MVC + OOP)

Aplikasi **MikroTik Backup** memakai pola **MVC (Model–View–Controller)** dengan
pemisahan tambahan **Service layer** untuk logika bisnis. Semua fitur, route,
endpoint, dan perilaku aplikasi **tidak berubah** — hanya struktur kode yang
dirapikan agar mudah dirawat.

---

## Struktur Direktori

```
mikrotik-backup/
│
├── app.py                    # Composition root / application factory
├── config.py                 # Konfigurasi (environment)
├── extensions.py             # Singleton: db (SQLAlchemy), migrate
│
├── routes.py                 # ROUTE: peta URL → Controller  (endpoint lama dipertahankan)
│
├── controllers/              # CONTROLLER: menangani request/response HTTP
│   ├── __init__.py
│   ├── auth_controller.py        # login, logout, rate limit
│   ├── dashboard_controller.py   # halaman dashboard + statistik
│   ├── router_controller.py      # CRUD router + API test koneksi
│   ├── backup_controller.py      # history, download, delete, trigger backup
│   ├── schedule_controller.py    # CRUD + toggle jadwal
│   ├── settings_controller.py    # ganti password, test semua router
│   └── event_controller.py       # SSE stream, status snapshot, health
│
├── services/                 # SERVICE: logika bisnis (dipakai controller & scheduler)
│   ├── __init__.py
│   ├── events.py                 # StatusHub (SSE broadcast berbasis class)
│   ├── router_service.py         # validasi, simpan, update, test koneksi
│   ├── backup_service.py         # eksekusi backup, retensi, hapus file
│   ├── schedule_service.py       # validasi cron, CRUD jadwal
│   ├── captcha_service.py        # math captcha login (generate + verify)
│   └── user_service.py           # autentikasi, ganti password
│
├── models/                   # MODEL: entitas SQLAlchemy (OOP)
│   ├── __init__.py
│   ├── user.py
│   ├── router.py
│   ├── backup.py
│   ├── schedule.py
│   └── activity_log.py           # + classmethod ActivityLog.log()
│
├── templates/                # VIEW: Jinja2
├── static/                   # CSS / JS / images
│
├── decorators.py             # login_required, csrf_protect
├── middleware.py             # context processor + security headers
├── filters.py                # template filter (fmt_dt, fmt_size, status_class)
├── handlers.py               # error handler 403/404/500
├── logging_setup.py          # konfigurasi logging
├── cli.py                    # perintah `flask create-admin`
│
├── mikrotik.py               # Klien SSH/SFTP MikroTik (sudah OOP)
├── security.py               # enkripsi, validasi, CSRF (sudah OOP/utility)
├── scheduler.py              # APScheduler (background jobs)
└── db.py                     # Shim kompatibilitas import lama
```

---

## Alur Request

```
HTTP request
    │
    ▼
routes.py            →  memetakan URL ke method controller
    │
    ▼
controllers/         →  baca request, panggil service, render template / JSON
    │
    ▼
services/            →  logika bisnis, transaksi DB, akses MikroTik
    │
    ▼
models/              →  entitas SQLAlchemy (query & persist)
    │
    ▼
templates/           →  HTML response (View)
```

---

## Tanggung Jawab Tiap Layer

| Layer | Tanggung jawab | Contoh |
|-------|----------------|--------|
| **Route** (`routes.py`) | Definisi URL, method, nama endpoint | `app.add_url_rule('/routers', 'routers', ...)` |
| **Controller** (`controllers/`) | Terima request, validasi ringan, panggil service, kembalikan response | `RouterController.new` |
| **Service** (`services/`) | Logika bisnis, transaksi, retensi, orkestrasi backup | `BackupService.perform` |
| **Model** (`models/`) | Skema tabel & relasi | `Router.backups` |
| **View** (`templates/`) | Tampilan HTML | `dashboard.html` |

---

## Kompatibilitas yang Dipertahankan

Semua hal berikut tetap bekerja seperti sebelumnya:

1. **Endpoint Flask identik** — `url_for('dashboard')`, `url_for('routers')`,
   `url_for('router_new')`, `url_for('backup_download', bid=...)`, dll.
2. **Entry point** — `FLASK_APP=app.py`, `gunicorn app:app`, `python app.py`.
3. **Import lama** — `from db import db, User, Router, Backup, Schedule, ActivityLog, log_activity`.
4. **Helper lama** — `app.emit_status()`, `app.perform_backup()`, `app._bg_test()`.
5. **Perintah CLI** — `flask create-admin`, `flask db upgrade`, `flask db migrate`.
6. **Skema database** — tidak ada perubahan model/migrasi.
7. **API & JS frontend** — `/api/events`, `/api/routers/<id>/backup`, `/api/routers/<id>/test`,
   `/api/schedules/<id>/toggle`, `/api/routers/status`.

---

## Verifikasi

```bash
# Daftar route yang terdaftar
.venv/bin/python -c "import app; print(app.app.url_map)"

# Jalankan aplikasi
.venv/bin/python app.py
```