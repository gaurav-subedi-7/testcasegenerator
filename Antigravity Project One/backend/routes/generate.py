import json
from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional

from database.connection import get_db
from database.models import User, TestCaseHistory, Configuration
from models.schemas import GenerateResponse, TestCaseItem
from services.llm_service import generate_test_cases
from services.file_service import extract_text_from_file
from utils.dependencies import get_current_user
from utils.exceptions import ValidationException

router = APIRouter(prefix="/generate", tags=["Test Case Generation"])


@router.post("/uat", response_model=GenerateResponse)
async def generate_uat_cases(
    file: Optional[UploadFile] = File(None),
    manual_text: Optional[str] = Form(None),
    epic_id: Optional[str] = Form(None),
    story_id: Optional[str] = Form(None),
    test_case_id: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate UAT test cases from file upload or manual text input."""
    context_text = ""

    # Extract text from uploaded file
    if file and file.filename:
        file_bytes = await file.read()
        if file_bytes:
            context_text = extract_text_from_file(file_bytes, file.filename)

    # Append manual text
    if manual_text and manual_text.strip():
        context_text = context_text + "\n\n" + manual_text.strip() if context_text else manual_text.strip()

    if not context_text.strip():
        raise ValidationException("Either a file upload or manual text input is required.")

    config = db.query(Configuration).filter(Configuration.user_id == current_user.id).first()
    api_key_from_db = config.llm_api_key if config else None

    # Generate test cases via LLM
    raw_cases = await generate_test_cases(
        context_text=context_text,
        module_type="UAT",
        epic_id=epic_id,
        story_id=story_id,
        base_test_id=test_case_id,
        api_key=api_key_from_db,
    )

    # Map to schema
    test_cases = [TestCaseItem(**tc) for tc in raw_cases]

    # Save to history
    history_entry = TestCaseHistory(
        user_id=current_user.id,
        module_type="UAT",
        input_data=context_text[:2000],  # Truncate for storage
        generated_output=json.dumps(raw_cases),
    )
    db.add(history_entry)
    db.commit()

    return GenerateResponse(success=True, testCases=test_cases)


@router.post("/story", response_model=GenerateResponse)
async def generate_story_cases(
    file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    story_id: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate test cases from a user story or feature description."""
    context_text = ""

    # Extract text from uploaded file
    if file and file.filename:
        file_bytes = await file.read()
        if file_bytes:
            context_text = extract_text_from_file(file_bytes, file.filename)

    # Append story text
    if text and text.strip():
        context_text = context_text + "\n\n" + text.strip() if context_text else text.strip()

    if not context_text.strip():
        raise ValidationException("Story context text is required.")

    config = db.query(Configuration).filter(Configuration.user_id == current_user.id).first()
    api_key_from_db = config.llm_api_key if config else None

    # Generate test cases via LLM
    raw_cases = await generate_test_cases(
        context_text=context_text,
        module_type="STORY",
        story_id=story_id,
        api_key=api_key_from_db,
    )

    test_cases = [TestCaseItem(**tc) for tc in raw_cases]

    # Save to history
    history_entry = TestCaseHistory(
        user_id=current_user.id,
        module_type="STORY",
        input_data=context_text[:2000],
        generated_output=json.dumps(raw_cases),
    )
    db.add(history_entry)
    db.commit()

    return GenerateResponse(success=True, testCases=test_cases)
