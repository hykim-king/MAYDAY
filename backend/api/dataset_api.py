"""데이터셋 관리 API."""
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from backend.dto.dataset_dto import DatasetResponse
from backend.service import dataset_service

router = APIRouter(prefix="/api/datasets", tags=["dataset"])


@router.get("", response_model=list[DatasetResponse])
def get_datasets():
    """데이터셋 목록 조회 (FR-081)."""
    return dataset_service.get_datasets()


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(dataset_id: int):
    """데이터셋 1개 조회 (FR-081)."""
    dataset = dataset_service.get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="데이터셋을 찾을 수 없습니다.")
    return dataset


@router.post("", response_model=DatasetResponse, status_code=201)
def upload_dataset(dataset_name: Annotated[str, Form(min_length=1)],
                   file: Annotated[UploadFile, File()]):
    """CSV 데이터셋 업로드 및 등록 (FR-080, FR-082)."""
    try:
        return dataset_service.upload_dataset(dataset_name, file.filename, file.file)
    except dataset_service.InvalidDatasetError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
