from pydantic import BaseModel, ConfigDict

class AdminMeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    nickname: str | None = None
    avatar_url: str | None = None

class AdminUpdateRequest(BaseModel):
    nickname: str | None = None
    avatar_file_id: int | None = None

class StudentProfileCreate(BaseModel):
    real_name: str
    nickname: str | None = None
    real_student_no: str | None = None
    grade: str
    learning_stage: str | None = None
    school_text: str | None = None
    class_text: str | None = None

class StudentCreateRequest(BaseModel):
    username: str
    password: str | None = None
    phone: str | None = None
    profile: StudentProfileCreate

class StudentUpdateRequest(BaseModel):
    phone: str | None = None
    profile: StudentProfileCreate | None = None

class AdminCreateRequest(BaseModel):
    username: str
    phone: str | None = None
    confirmation_password: str 

class ResetStudentPasswordRequest(BaseModel):
    new_password: str | None = None 

class ResetAdminPasswordRequest(BaseModel):
    new_password: str | None = None
    confirmation_password: str 
    
class ResetAdminConfirmationPasswordRequest(BaseModel):
    new_password: str | None = None
    confirmation_password: str 
