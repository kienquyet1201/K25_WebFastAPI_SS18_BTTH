from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import engine, Base, get_db, SessionLocal
from models import enrollment_model, course_model, department_student_model
from models.department_student_model import Department, Student
from models.course_model import Course
from models.enrollment_model import Enrollment
import schemas

Base.metadata.create_all(bind=engine)
app = FastAPI(title="School Management API")

@app.on_event("startup")
def startup_populate_data():
    db = SessionLocal()
    try:
        if db.query(Department).count() == 0:
            d1 = Department(name="Công nghệ thông tin")
            d2 = Department(name="Kinh tế đối ngoại")
            db.add_all([d1, d2])
            db.commit()

            s1 = Student(full_name="Nguyễn Văn Đạt", status="ACTIVE", department_id=d1.id)
            s2 = Student(full_name="Trần Thị B", status="INACTIVE", department_id=d2.id)
            db.add_all([s1, s2])
            db.commit()

            c1 = Course(name="Lập trình FastAPI nâng cao", status="OPEN")
            c2 = Course(name="Cơ sở dữ liệu SQL chuyên sâu", status="OPEN")
            c3 = Course(name="Kỹ năng giao tiếp tiếng Nhật", status="CLOSED")
            db.add_all([c1, c2, c3])
            db.commit()

            e1 = Enrollment(student_id=s1.id, course_id=c1.id)
            db.add(e1)
            db.commit()
    finally:
        db.close()


@app.get("/students/{student_id}", response_model=schemas.StudentDetailResponse)
def get_student_detail(student_id: int, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == student_id).first()
    if student is None:
        raise HTTPException(status_code=404, detail="Sinh viên không tồn tại")
    return student

@app.post("/enrollments", response_model=schemas.EnrollmentResponse, status_code=status.HTTP_201_CREATED)
def create_enrollment(data: schemas.EnrollmentCreate, db: Session = Depends(get_db)):

    student = db.query(Student).filter(Student.id == data.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Sinh viên không tồn tại")

    if student.status != "ACTIVE":
        raise HTTPException(status_code=400, detail="Sinh viên không ở trạng thái ACTIVE")
    
    course = db.query(Course).filter(Course.id == data.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Khóa học không tồn tại")

    if course.status != "OPEN":
        raise HTTPException(status_code=400, detail="Khóa học đã đóng, không thể đăng ký")

    duplicate = db.query(Enrollment).filter(
        Enrollment.student_id == data.student_id,
        Enrollment.course_id == data.course_id
    ).first()
    if duplicate:
        raise HTTPException(status_code=400, detail="Sinh viên đã đăng ký khóa học này trước đó")

    new_enrollment = Enrollment(student_id=data.student_id, course_id=data.course_id)
    db.add(new_enrollment)
    db.commit()
    db.refresh(new_enrollment)
    return new_enrollment