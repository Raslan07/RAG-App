import logging
import os
import aiofiles
from bson import ObjectId
from fastapi import APIRouter, Depends, UploadFile, status, Request
from fastapi.responses import JSONResponse
from routes.schemes.data import ProcessRequest
from controllers import DataController, ProcessController
from helpers.config import get_settings, Settings
from models import ResponseSignal
from models import ProjectDataModel
from models import ChunkModel
from models import AssetDataModel
from models import DataChunk, Asset
from models import AssetTypeEnum

logger = logging.getLogger("uvicorn.error")


def _remove_upload_file(file_path: str) -> None:
    try:
        os.remove(file_path)
    except FileNotFoundError:
        pass
    except OSError:
        logger.exception("Could not remove incomplete upload: %s", file_path)


# Upload API, mounted at /api/v1/data/*
data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["api_v1", "data"],
)


@data_router.post("/upload/{project_id}")
async def upload_data(
    request: Request,
    project_id: str,
    file: UploadFile,
    app_settings: Settings = Depends(get_settings),
):
    """Upload a file for a given project.

    Steps: validate the file -> compute a unique destination path
    -> stream the file to disk in chunks.
    """

    project_model = await ProjectDataModel.create_instance(
        dp_client=request.app.state.dp_client
    )
    project = await project_model.get_project_or_create_one(project_id=project_id)
    data_controller = DataController()

    # 1. Reject bad files before they touch the disk
    is_valid, result_signal = data_controller.validate_uploaded_file(file=file)
    if not is_valid:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST, content={"signal": result_signal}
        )

    if file.filename is None:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal": "Uploaded file has no filename"},
        )

    if project.id is None:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal": "Project ID is required"},
        )

    # 2. Build the unique save path (also creates the project folder if needed)
    generated_filename = data_controller.generate_unique_filepath(
        original_filename=file.filename, project_id=project_id
    )

    if isinstance(generated_filename, JSONResponse):
        return generated_filename

    file_path, file_id = generated_filename

    # 3. Stream to disk chunk by chunk so large files never sit fully in memory
    try:
        async with aiofiles.open(file_path, "wb") as f:
            while chunk := await file.read(app_settings.FILE_DEFAULT_CHUNK_SIZE):
                await f.write(chunk)
    except Exception:
        logger.exception("Error occurred while saving the uploaded file")
        _remove_upload_file(file_path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"signal": ResponseSignal.FILE_GENERATION_ERROR.value},
        )

    # 4. Save the file metadata to the database
    try:
        asset_model = await AssetDataModel.create_instance(
            dp_client=request.app.state.dp_client
        )
        asset_resource = Asset(
            _id=ObjectId(),
            asset_project_id=project.id,
            asset_type=AssetTypeEnum.FILE.value,
            asset_name=file_id,
            asset_size=os.path.getsize(file_path),
        )
        await asset_model.create_asset(asset=asset_resource)
    except Exception:
        logger.exception("Error occurred while saving uploaded file metadata")
        _remove_upload_file(file_path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"signal": ResponseSignal.FILE_FAILURE_SUCCESS.value},
        )

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "signal": ResponseSignal.FILE_UPLOAD_SUCCESS.value,
            "file_id": file_id,
        },
    )


@data_router.post("/process/{project_id}")
async def process_endpoint(
    project_id: str, request: Request, process_request: ProcessRequest
):
    """Endpoint to trigger processing of a file for a given project.

    This is a placeholder for the actual processing logic.
    """
    # Here you would implement the logic to process the file based on the request parameters.
    # For now, we just return a success response with the received parameters.
    chunk_model = await ChunkModel.create_instance(
        dp_client=request.app.state.dp_client
    )
    project_model = await ProjectDataModel.create_instance(
        dp_client=request.app.state.dp_client
    )

    # file_id = process_request.file_id
    chunk_size = process_request.chunk_size
    overlap_size = process_request.overlap_size
    do_reset = process_request.do_reset

    project = await project_model.get_project_or_create_one(project_id=project_id)

    if chunk_size is None:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal": ResponseSignal.PROCESSING_FAILED.value},
        )
    if overlap_size is None:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal": ResponseSignal.PROCESSING_FAILED.value},
        )

    asset_model = await AssetDataModel.create_instance(
        dp_client=request.app.state.dp_client
    )
    project_assets = await asset_model.get_all_project_assets(
        asset_project_id=str(project.id),
        asset_type=AssetTypeEnum.FILE.value,
    )

    project_files_ids = {
        record.id: record.asset_name
        for record in project_assets
        if process_request.file_id is None
        or record.asset_name == process_request.file_id
    }
    if process_request.file_id:
        asset_record = await asset_model.get_asset_record(
            asset_project_id=str(project.id),
            asset_name=process_request.file_id
        )
        if asset_record is None:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"signal": ResponseSignal.FILE_ID_ERROR.value},
            )
        project_files_ids = {asset_record.id: asset_record.asset_name}

        
    if len(project_files_ids) == 0:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal": ResponseSignal.NO_FILE_ERROR.value},
        )

    process_controller = ProcessController(project_id=project_id)

    chunk_project_id = project.id
    if chunk_project_id is None:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal": ResponseSignal.PROCESSING_FAILED.value},
        )

    no_records = 0
    no_files = 0
    deleted_chunks = 0
    if do_reset:
        deleted_chunks = await chunk_model.delete_chunks_by_project_id(
            project_id=chunk_project_id
        )

    for asset_id , file_id in project_files_ids.items():

        if not isinstance(asset_id, ObjectId):
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"signal": ResponseSignal.PROCESSING_FAILED.value},
            )

        file_path = os.path.join(process_controller.project_path, file_id)
        if not os.path.isfile(file_path):
            logger.warning("Uploaded file is missing from disk: %s", file_path)
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "signal": ResponseSignal.PROCESSING_FAILED.value,
                    "detail": "Stored file is missing. Remove its stale asset record and upload it again.",
                },
            )

        file_content = process_controller.get_file_content(file_id=file_id)

        if file_content is None:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"signal": ResponseSignal.PROCESSING_FAILED.value},
            )
        file_chunks = process_controller.process_file_content(
            file_content=list(file_content),
            file_id=file_id,
            chunk_size=chunk_size,
            overlap_size=overlap_size,
        )

        if file_chunks is None or len(file_chunks) == 0:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"signal": ResponseSignal.PROCESSING_FAILED.value},
            )

        file_chunks_records = [
            DataChunk(
                _id=ObjectId(),
                chunk_text=chunk.page_content,
                chunk_metadata=chunk.metadata,
                chunk_order=i + 1,
                chunk_project_id=chunk_project_id,
                chunk_asset_id=asset_id
            )
            for i, chunk in enumerate(file_chunks)
        ]

        no_records += await chunk_model.insert_many_chunk(chunks=file_chunks_records)
        no_files += 1

    return JSONResponse(
        content={
            "signal": ResponseSignal.PROCESSING_SUCCESS.value,
            "inserted_chunk": no_records,
            "processed_files": no_files,
            "deleted_chunks": deleted_chunks,
        }
    )
