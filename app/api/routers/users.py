from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.api_schemas import ProfessorCreate, ProfessorResponse, StudentCreate, StudentResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users (Students & Professors)"])

def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(db)

# --- STUDENTS ENDPOINTS --- #
@router.post("/students", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
def create_student(student_in: StudentCreate, service: UserService = Depends(get_user_service)):
    return service.register_student(student_in)


@router.get("/students", response_model=list[StudentResponse])
def list_students(skip: int = 0, limit: int = 100, service: UserService = Depends(get_user_service)):
    return service.list_students(skip=skip, limit=limit)


@router.get("/students/{student_id}", response_model=StudentResponse)
def get_student(student_id: int, service: UserService = Depends(get_user_service)):
    return service.get_student(student_id)


# --- PROFESSORS ENDPOINTS --- #
@router.post("/professors", response_model=ProfessorResponse, status_code=status.HTTP_201_CREATED)
def create_professor(professor_in: ProfessorCreate, service: UserService = Depends(get_user_service)):
    return service.register_professor(professor_in)


@router.get("/professors", response_model=list[ProfessorResponse])
def list_professors(skip: int = 0, limit: int = 100, service: UserService = Depends(get_user_service)):
    return service.list_professors(skip=skip, limit=limit)


@router.get("/professors/{professor_id}", response_model=ProfessorResponse)
def get_professor(professor_id: int, service: UserService = Depends(get_user_service)):
    return service.get_professor(professor_id)