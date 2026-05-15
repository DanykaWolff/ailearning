import pytest
import io
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import UploadFile
from app.modules.user.import_service import UserImportService
from app.modules.user.models import UserImportBatch

@pytest.fixture
def mock_db():
    db = MagicMock() # Use MagicMock for sync methods like .add()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    return db

@pytest.fixture
def mock_redis():
    return AsyncMock()

@pytest.fixture
def import_service(mock_db, mock_redis):
    service = UserImportService(mock_db, mock_redis)
    service.user_repo = AsyncMock()
    service.profile_repo = AsyncMock()
    service.import_repo = AsyncMock()
    return service

@pytest.mark.asyncio
async def test_import_students_invalid_format(import_service):
    # Setup
    mock_file = MagicMock(spec=UploadFile)
    mock_file.read = AsyncMock(return_value=b"invalid content")
    mock_file.filename = "test.txt"
    
    with pytest.raises(Exception): # openpyxl will fail
        await import_service.import_students(mock_file, operator_id=1)

@pytest.mark.asyncio
async def test_import_students_success(import_service):
    # This is a bit complex to mock openpyxl fully, but we can mock the entire sheet processing
    mock_file = MagicMock(spec=UploadFile)
    mock_file.read = AsyncMock(return_value=b"dummy excel content")
    mock_file.filename = "students.xlsx"
    
    # Mock openpyxl.load_workbook
    with patch("openpyxl.load_workbook") as mock_load:
        mock_wb = MagicMock()
        mock_sheet = MagicMock()
        mock_load.return_value = mock_wb
        mock_wb.active = mock_sheet
        
        # Header + 1 Data Row
        mock_sheet.iter_rows.return_value = [
            ["姓名", "年级", "账号", "手机号"],
            ["张三", "一年级", "zhangsan", "13800138000"]
        ]
        
        # Mock Repo responses
        from datetime import datetime
        import_service.import_repo.create_batch.return_value = UserImportBatch(
            id=1, 
            file_name="students.xlsx",
            skipped_count=0,
            created_at=datetime.now()
        )
        import_service.user_repo.get_user_by_username.return_value = None
        
        response = await import_service.import_students(mock_file, operator_id=1)
        
        assert response.total_count == 1
        assert response.success_count == 1
        assert response.status == "completed"
        assert len(response.details) == 1
        assert response.details[0].status == "success"
