from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.api.routers import academic, users
from app.core.config import settings
from app.core.database import Base, engine
from app.services.exceptions import BusinessRuleViolationError, EntityAlreadyExistsError, EntityNotFoundError


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield
    

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="RESTful API per la gestione universitaria (Studenti, Docenti, Corsi, Iscrizioni e Voti).",
    lifespan=lifespan,
)


# --- GLOBAL DOMAIN EXCEPTION HANDLERS --- #
@app.exception_handler(EntityNotFoundError)
async def entity_not_found_handler(request: Request, exc: EntityNotFoundError):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": exc.message},
    )
    

@app.exception_handler(EntityAlreadyExistsError)
async def entity_already_exists_handler(request: Request, exc: EntityAlreadyExistsError):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": exc.message},
    )
    

@app.exception_handler(BusinessRuleViolationError)
async def business_rule_violation_handler(request: Request, exc: BusinessRuleViolationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": exc.message},
    )
    
    
# --- ROUTERS & HEALTHCHECK --- #
app.include_router(users.router, prefix="/api/v1")
app.include_router(academic.router, prefix="/api/v1")


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "healthy", "project": settings.PROJECT_NAME, "version": settings.VERSION}