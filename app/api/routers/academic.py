from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.api_schemas import CourseCreate, CourseResponse, EnrollmentCreate, EnrollmentResponse, GradeUpdate
from app.services.academic_service import AcademicService

router = APIRouter(prefix="/academic", tags=["Academic (Courses, Enrollments & Grades)"])

def get_academic_service(db: Session = Depends(get_db)) -> AcademicService:
    return AcademicService(db)


# --- COURSES ENDPOINTS --- #
@router.post("/courses", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
def create_course(course_in: CourseCreate, service: AcademicService = Depends(get_academic_service)):
    return service.create_course(course_in)


@router.get("/courses", response_model=list[CourseResponse])
def list_courses(skip: int = 0, limit: int = 100, service: AcademicService = Depends(get_academic_service)):
    return service.list_courses(skip=skip, limit=limit)


@router.get("/courses/{course_id}", response_model=CourseResponse)
def get_course(course_id: int, service: AcademicService = Depends(get_academic_service)):
    return service.get_course(course_id)


# --- ENROLLMENTS & GRADES ENDPOINTS --- #
@router.post("/enrollments", response_model=EnrollmentResponse, status_code=status.HTTP_201_CREATED)
def enroll_student(enrollment_in: EnrollmentCreate, service: AcademicService = Depends(get_academic_service)):
    return service.enroll_student(enrollment_in)


@router.patch("/enrollments/{enrollment_id}/grade", response_model=EnrollmentResponse)
def assign_grade(enrollment_id: int, grade_in: GradeUpdate, service: AcademicService = Depends(get_academic_service)):
    return service.assign_grade(enrollment_id, grade_in)


@router.get("/students/{student_id}/career", response_model=list[EnrollmentResponse])
def get_student_career(student_id: int, service: AcademicService = Depends(get_academic_service)):
    return service.get_student_career(student_id)