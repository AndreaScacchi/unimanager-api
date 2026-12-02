# 🎓 UniManager API

> **RESTful Backend API per la gestione accademica universitaria**, sviluppata in **Python** con **FastAPI**, **SQLAlchemy 2.0**, **PostgreSQL** e **Docker**, seguendo una **Layered Architecture** a 4 livelli con test automatizzati (**Pytest**) e pipeline CI/CD (**GitHub Actions**).

---

## 📋 Panoramica del Progetto

**UniManager API** modella e gestisce i flussi operativi principali di un ateneo: registrazione di studenti e docenti, creazione e gestione dei corsi di studio, controllo automatico della capienza delle aule durante le iscrizioni e verbalizzazione dei voti d'esame (scala `18–30`, con `31` per rappresentare `30 e Lode`).

Il progetto è stato ingegnerizzato con un approccio orientato agli standard di produzione:
* **Separazione netta delle responsabilità (Layered Architecture):** disaccoppiamento completo tra contratti HTTP, logica di business, accesso ai dati e modelli relazionali.
* **Ereditarietà relazionale (Joined Table Inheritance):** modellazione polimorfica degli utenti (`User` $\rightarrow$ `Student` / `Professor`) mappata su tabelle PostgreSQL normalizzate.
* **Integrità dei dati a doppio livello:** validazione preventiva sui bordi HTTP tramite **Pydantic v2** e vincoli fisici (`ForeignKey`, `UniqueConstraint`, `CheckConstraint`) direttamente nel database relazionale.
* **Qualità e Automazione:** suite di test isolata in memoria con **Pytest** eseguita automaticamente a ogni push tramite **GitHub Actions**.

---

## 🛠️ Stack Tecnologico

| Ambito | Tecnologia | Ruolo nel progetto |
| :--- | :--- | :--- |
| **Linguaggio** | Python 3.12+ / 3.14 | Core applicativo con Type Hints completi |
| **Web Framework** | FastAPI + Uvicorn | Routing REST, Dependency Injection e documentazione OpenAPI/Swagger |
| **Validazione & Config** | Pydantic v2 + Pydantic Settings | Validazione DTO Request/Response e gestione centralizzata `.env` |
| **ORM & Database** | SQLAlchemy 2.0 + PostgreSQL 16 | Persistenza relazionale, query tipizzate e Joined Table Inheritance |
| **Testing** | Pytest + FastAPI TestClient | Test end-to-end su database SQLite in-memory isolato |
| **Containerizzazione** | Docker & Docker Compose | Isolamento del database PostgreSQL e impacchettamento dell'API |
| **CI/CD** | GitHub Actions | Esecuzione automatica della suite di test ad ogni `push` e `pull_request` |

---

## 🏗️ Architettura a Strati (Layered Architecture)

Il flusso dei dati attraversa quattro livelli unidirezionali, garantendo manutenibilità, testabilità e indipendenza dal framework:

```text
app/
├── api/routers/          # 1. API Layer: Endpoint HTTP, parsing DTO, Dependency Injection
├── services/             # 2. Service Layer: Regole di business ed eccezioni di dominio
├── repositories/         # 3. Repository Layer: Query SQLAlchemy 2.0 isolate dal dominio
├── models/               # 4. Data Layer: Modelli ORM, relazioni e vincoli PostgreSQL
├── schemas/              # Contratti Pydantic (Request/Response DTO)
├── core/                 # Configurazione fail-fast (config.py) e sessioni DB (database.py)
└── main.py               # Entrypoint FastAPI, Lifespan e Global Exception Handlers
```

### Scelte Ingegneristiche Chiave
1. **Joined Table Inheritance (`app/models/domain.py`):** `Student` e `Professor` ereditano da `User` condividendo la chiave primaria `users.id` e una colonna discriminatrice `role`, mentre gli attributi specifici risiedono nelle rispettive tabelle figlio (`students`, `professors`) collegate con `ondelete="CASCADE"`.
2. **Eccezioni di Dominio Disaccoppiate (`app/services/exceptions.py`):** Il Service Layer solleva eccezioni semantiche pure (`EntityNotFoundError`, `EntityAlreadyExistsError`, `BusinessRuleViolationError`) tradotte centralmente in risposte HTTP (`404`, `409`, `422`) dagli `exception_handler` in `app/main.py`.
3. **Database Isolato per i Test (`tests/conftest.py`):** Tramite `app.dependency_overrides[get_db]`, Pytest sostituisce PostgreSQL con un database SQLite in memoria (`StaticPool` con vincoli `PRAGMA foreign_keys=ON` abilitati), rendendo i test veloci, deterministici e privi di effetti collaterali.

---

## 📊 Diagrammi Architetturali

### 1. Class Diagram (Modello di Dominio)

```mermaid
classDiagram
    class User {
        +int id
        +str email
        +str full_name
        +str role
    }

    class Student {
        +int id
        +str matricola
        +int enrollment_year
    }

    class Professor {
        +int id
        +str department
        +str title
    }

    class Course {
        +int id
        +str code
        +str title
        +int cfu
        +int max_students
        +int professor_id
    }

    class Enrollment {
        +int id
        +int student_id
        +int course_id
        +int grade
        +datetime enrolled_at
    }

    User <|-- Student : Joined Table Inheritance
    User <|-- Professor : Joined Table Inheritance
    Professor "1" --> "0..*" Course : insegna (RESTRICT)
    Student "1" --> "0..*" Enrollment : effettua (CASCADE)
    Course "1" --> "0..*" Enrollment : raccoglie (CASCADE)
```

### 2. Sequence Diagram (Iscrizione a un Corso con Controllo Capienza)

```mermaid
sequenceDiagram
    autonumber
    actor Client
    participant Router as API Router (/enrollments)
    participant Service as AcademicService
    participant Repo as Academic & User Repo
    participant DB as PostgreSQL

    Client->>Router: POST /api/v1/academic/enrollments
    Router->>Router: Validazione Pydantic (EnrollmentCreate)
    Router->>Service: enroll_student(enrollment_data)
    Service->>Repo: get_student_by_id & get_course_by_id
    Repo->>DB: SELECT student, course
    DB-->>Repo: Entità trovate
    Service->>Repo: get_enrollment(student_id, course_id)
    Repo->>DB: SELECT enrollment
    DB-->>Repo: None (nessun duplicato)
    Service->>Repo: count_course_enrollments(course_id)
    Repo->>DB: SELECT COUNT(*)
    DB-->>Repo: current_enrolled
    alt current_enrolled >= course.max_students
        Service-->>Router: raise BusinessRuleViolationError
        Router-->>Client: HTTP 422 Unprocessable Entity
    else Posti disponibili
        Service->>Repo: create_enrollment(student_id, course_id)
        Repo->>DB: INSERT INTO enrollments
        DB-->>Repo: Enrollment creato
        Repo-->>Service: Enrollment
        Service-->>Router: Enrollment
        Router-->>Client: HTTP 201 Created (EnrollmentResponse)
    end
```

---

## 🔌 Catalogo Endpoint REST (`/api/v1`)

### System
* `GET /health` — Verifica lo stato attivo del servizio e la versione dell'API.

### Users (`/api/v1/users`)
* `POST /students` — Registra un nuovo studente (`201 Created` / `409 Conflict` se email o matricola duplicata).
* `GET /students` — Restituisce l'elenco paginato degli studenti (`skip`, `limit`).
* `GET /students/{student_id}` — Recupera il profilo di uno studente specifico (`404 Not Found` se inesistente).
* `POST /professors` — Registra un nuovo docente (`201 Created` / `409 Conflict` se email duplicata).
* `GET /professors` — Restituisce l'elenco paginato dei docenti.
* `GET /professors/{professor_id}` — Recupera il profilo di un docente specifico.

### Academic (`/api/v1/academic`)
* `POST /courses` — Crea un nuovo corso associato a un docente esistente (`201 Created` / `404` / `409`).
* `GET /courses` — Restituisce l'elenco paginato dei corsi disponibili.
* `GET /courses/{course_id}` — Recupera i dettagli di un singolo corso.
* `POST /enrollments` — Iscrive uno studente a un corso verificando duplicati (`409`) e capienza massima (`422`).
* `PATCH /enrollments/{enrollment_id}/grade` — Verbalizza il voto d'esame (`18–31`, dove `31 = 30 e Lode`).
* `GET /students/{student_id}/career` — Restituisce il libretto universitario completo dello studente.

---

## 🚀 Guida all'Avvio Rapido

### 1. Clona il repository e configura l'ambiente
```bash
git clone [https://github.com/AndreaScacchi/unimanager-api.git](https://github.com/AndreaScacchi/unimanager-api.git)
cd unimanager-api

python3 -m venv .venv
source .venv/bin/activate
pip install fastapi "uvicorn[standard]" sqlalchemy "psycopg[binary]" "pydantic[email]" pydantic-settings pytest httpx
```

### 2. Configura le variabili d'ambiente
Crea un file `.env` nella root del progetto:
```env
POSTGRES_USER=unimanager
POSTGRES_PASSWORD=unimanager_secret
POSTGRES_DB=university_db
DATABASE_URL=postgresql+psycopg://unimanager:unimanager_secret@localhost:5432/university_db
```

### 3. Avvia PostgreSQL con Docker Compose e lancia l'API
```bash
docker compose up -d
uvicorn app.main:app --reload
```
Apri il browser su **`http://127.0.0.1:8000/docs`** per esplorare e testare tutti gli endpoint tramite **Swagger UI**.

### 4. Esegui la suite di test automatici
```bash
pytest -v
```