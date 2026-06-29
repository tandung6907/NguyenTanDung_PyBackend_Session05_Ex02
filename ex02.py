"""
PHÂN TÍCH LỖI BẰNG TEST CASE CỤ THỂ
Bối cảnh: API đăng ký khóa học (POST /enrollments) đang KHÔNG kiểm tra
xem học viên đã đăng ký khóa học đó hay chưa trước khi tạo bản ghi mới,
dẫn đến việc một học viên có thể đăng ký cùng một khóa học nhiều lần.

Nguyên nhân gốc: hàm create_enrollment() chỉ build new_enrollment và
append vào enrollments ngay lập tức, không có bước duyệt qua enrollments
để so sánh cặp (student_id, course_id) với các bản ghi đã tồn tại.

Bảng test case minh chứng lỗi:

STT | Dữ liệu gửi lên                          | Kết quả hiện tại                       | Kết quả đúng mong muốn                       | Lỗi phát hiện
----|--------------------------------------------|------------------------------------------|-------------------------------------------------|---------------------------------------
1   | student_id="SV001", course_id=1             | Đăng ký thành công (201), tạo thêm bản    | Trả lỗi 400 "Student already enrolled in        | Không kiểm tra trùng cặp
    | (đã tồn tại trong enrollments)               | ghi mới dù SV001 đã đăng ký course_id=1   | this course" hoặc tương tự                      | (student_id, course_id)
----|--------------------------------------------|------------------------------------------|-------------------------------------------------|---------------------------------------
2   | student_id="SV001", course_id=1             | Đăng ký thành công (201), hệ thống có 2+  | Trả lỗi 400, không tạo thêm bản ghi mới,        | Không kiểm tra trùng cặp
    | (gửi lại lần thứ 2 sau test 1)               | bản ghi giống nhau cho SV001 + course 1   | giữ nguyên dữ liệu cũ                            | (lặp lại để củng cố lỗi)
----|--------------------------------------------|------------------------------------------|-------------------------------------------------|---------------------------------------
3   | student_id="SV001", course_id=2             | Đăng ký thành công (201)                  | Đăng ký thành công (201)                         | Không có lỗi - dùng để kiểm chứng
    | (course_id khác, chưa từng đăng ký)          |                                            |                                                   | rằng case hợp lệ vẫn hoạt động bình thường

=> Test case 1 và 2 chứng minh: API hiện tại thiếu bước kiểm tra trùng
   cặp (student_id, course_id), vi phạm quy tắc "một học viên chỉ được
   đăng ký một khóa học một lần".
=> Test case 3 dùng để đảm bảo sau khi sửa, luồng đăng ký hợp lệ (cặp
   student_id + course_id chưa tồn tại) không bị ảnh hưởng. Lưu ý:
   cùng student_id nhưng course_id khác vẫn phải đăng ký được, vì lỗi
   trùng chỉ xảy ra khi CẢ HAI giá trị student_id và course_id giống nhau.

SOURCE CODE ĐÃ SỬA
Cách sửa: trước khi tạo new_enrollment, dùng any() để kiểm tra xem đã
có bản ghi nào trong enrollments có cùng student_id VÀ cùng course_id
với dữ liệu gửi lên chưa. Nếu có, raise HTTPException với
status_code=400 (Bad Request) kèm message rõ ràng. Nếu chưa, tiến hành
tạo bản ghi mới như cũ và trả về status_code=201 Created bằng cách
khai báo status_code trong decorator @app.post.
"""

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

app = FastAPI()

enrollments = [
    {
        "id": 1,
        "student_id": "SV001",
        "course_id": 1
    },
    {
        "id": 2,
        "student_id": "SV002",
        "course_id": 1
    }
]


class EnrollmentCreate(BaseModel):
    student_id: str
    course_id: int


@app.post("/enrollments", status_code=status.HTTP_201_CREATED)
def create_enrollment(enrollment: EnrollmentCreate):
    # Kiểm tra xem học viên đã đăng ký khóa học này chưa
    already_enrolled = any(
        e["student_id"] == enrollment.student_id and e["course_id"] == enrollment.course_id
        for e in enrollments
    )
    if already_enrolled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Student '{enrollment.student_id}' already enrolled in course {enrollment.course_id}"
        )

    new_enrollment = {
        "id": len(enrollments) + 1,
        "student_id": enrollment.student_id,
        "course_id": enrollment.course_id
    }
    enrollments.append(new_enrollment)
    return {
        "message": "Enroll successfully",
        "data": new_enrollment
    }