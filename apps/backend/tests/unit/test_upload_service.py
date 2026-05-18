import pytest
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
from fastapi import UploadFile, HTTPException
from app.modules.system.service import UploadService
from app.modules.system.models import UploadedFile

@pytest.fixture
def mock_db():
    db = MagicMock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    db.execute = AsyncMock()
    db.refresh = AsyncMock()
    return db

@pytest.fixture
def upload_service(mock_db):
    return UploadService(mock_db)

@pytest.mark.asyncio
async def test_upload_file_success(upload_service):
    mock_file = MagicMock(spec=UploadFile)
    mock_file.read = AsyncMock(return_value=b"dummy file content")
    mock_file.filename = "test.png"
    mock_file.content_type = "image/png"
    
    with patch("os.makedirs"), patch("builtins.open", mock_open()):
        record = await upload_service.upload_file(
            file=mock_file,
            user_id=1,
            client_type="mobile",
            purpose="avatar",
            file_category="image"
        )
        
        assert record.uploader_user_id == 1
        assert record.client_type == "mobile"
        assert record.purpose == "avatar"
        assert record.file_category == "image"
        assert record.original_name == "test.png"
        assert record.extension == ".png"
        assert record.sha256 is not None
        upload_service.db.add.assert_called()
        upload_service.db.commit.assert_called()

@pytest.mark.asyncio
async def test_get_file_success_owner(upload_service):
    mock_record = MagicMock(spec=UploadedFile)
    mock_record.uploader_user_id = 1
    
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_record
    upload_service.db.execute.return_value = mock_result
    
    record = await upload_service.get_file(file_id=10, user_id=1, client_type="student")
    assert record == mock_record

from app.core.exceptions import BusinessException

@pytest.mark.asyncio
async def test_get_file_forbidden_for_student(upload_service):
    mock_record = MagicMock(spec=UploadedFile)
    mock_record.uploader_user_id = 2  # Different owner

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_record
    upload_service.db.execute.return_value = mock_result

    with pytest.raises(BusinessException) as exc:
        await upload_service.get_file(file_id=10, user_id=1, client_type="student")

    assert exc.value.status_code == 403
