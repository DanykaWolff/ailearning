from pydantic import BaseModel, ConfigDict

class StudentProfileDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    student_code: str
    real_name: str
    nickname: str | None = None
    real_student_no: str | None = None
    grade: str
    learning_stage: str | None = None
    school_text: str | None = None
    class_text: str | None = None

class MobileUserMeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    nickname: str | None = None
    avatar_url: str | None = None
    must_change_password: bool
    profile: StudentProfileDTO | None = None

class MobileUserUpdateRequest(BaseModel):
    nickname: str | None = None
    avatar_file_id: int | None = None
