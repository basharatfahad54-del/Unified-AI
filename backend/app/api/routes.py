from fastapi import APIRouter, HTTPException, UploadFile, File, Query
from fastapi.responses import Response

from app.core.config import get_settings
from app.models.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    BatchHumanizeRequest,
    BatchHumanizeResponse,
    ConfigResponse,
    DetectionRequest,
    DetectionResponse,
    DocumentExtractResponse,
    HealthResponse,
    HistoryListResponse,
    HumanizeRequest,
    HumanizeResponse,
    ReportRequest,
)
from app.services.humanizer_service import get_humanizer_service
from app.services.model_manager import get_local_model_manager
from app.services.detection_service import detect_ai_text
from app.services.document_service import extract_text_from_bytes
from app.services.report_service import generate_detection_report_pdf
from app.services.history_service import add_history, list_history, get_history, delete_history

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["system"])
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(status="ok", app=settings.app_name, version=settings.app_version)


@router.get("/v1/config", response_model=ConfigResponse, tags=["system"])
async def config() -> ConfigResponse:
    settings = get_settings()
    local_mgr = get_local_model_manager()
    return ConfigResponse(
        app=settings.app_name,
        version=settings.app_version,
        defaults={
            "intensity": settings.default_intensity,
            "mode": settings.default_mode,
            "max_input_chars": settings.max_input_chars,
            "chunk_size_chars": settings.chunk_size_chars,
        },
        llm_configured=bool(settings.llm_api_key.strip()),
        local_model_configured=local_mgr.available(),
        supported_modes=["rule", "llm", "hybrid", "local_model"],
        supported_styles=["academic", "professional", "casual", "conversational", "technical", "neutral"],
    )


@router.post("/v1/analyze", response_model=AnalyzeResponse, tags=["analysis"])
async def analyze(req: AnalyzeRequest) -> AnalyzeResponse:
    service = get_humanizer_service()
    result = await service.analyze(req.text)
    try:
        add_history(operation_type="analyze", word_count=result.word_count, summary=f"AI-tell score: {result.ai_tell_score}")
    except Exception:
        pass
    return result


@router.post("/v1/detect", response_model=DetectionResponse, tags=["detection"])
async def detect(req: DetectionRequest) -> DetectionResponse:
    try:
        data = detect_ai_text(req.text, include_sentences=req.include_sentences)
        try:
            add_history(
                operation_type="detect",
                word_count=data["word_count"],
                summary=f"{data['classification']} ({data['ai_likelihood']}%)",
                metadata={"ai_likelihood": data["ai_likelihood"], "classification": data["classification"]},
            )
        except Exception:
            pass
        return DetectionResponse(**data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Detection failed: {e}") from e


@router.post("/v1/humanize", response_model=HumanizeResponse, tags=["humanize"])
async def humanize(req: HumanizeRequest) -> HumanizeResponse:
    service = get_humanizer_service()
    try:
        result = await service.humanize(req.text, req.options)
        try:
            add_history(
                operation_type="humanize",
                mode=result.mode_used,
                style=req.options.style,
                word_count=result.word_count_original,
                summary=f"Humanized ({result.mode_used}, {req.options.style})",
                metadata={"modifications": result.modifications_count},
            )
        except Exception:
            pass
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Humanization failed: {e}") from e


@router.post("/v1/humanize/batch", response_model=BatchHumanizeResponse, tags=["humanize"])
async def humanize_batch(req: BatchHumanizeRequest) -> BatchHumanizeResponse:
    service = get_humanizer_service()
    results: list[HumanizeResponse] = []
    for item in req.items:
        try:
            results.append(await service.humanize(item.text, item.options))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        except RuntimeError as e:
            raise HTTPException(status_code=503, detail=str(e)) from e
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Batch humanization failed: {e}") from e
    try:
        add_history(operation_type="batch_humanize", word_count=sum(r.word_count_original for r in results), summary=f"Batch: {len(results)} item(s)")
    except Exception:
        pass
    return BatchHumanizeResponse(success=True, results=results)


@router.post("/v1/documents/extract", response_model=DocumentExtractResponse, tags=["documents"])
async def extract_document(file: UploadFile = File(...)) -> DocumentExtractResponse:
    try:
        data = await file.read()
        result = extract_text_from_bytes(file.filename or "upload", data)
        try:
            add_history(operation_type="extract", filename=result["filename"], word_count=result["word_count"], summary=f"Extracted {result['file_type'].upper()} ({result['word_count']} words)")
        except Exception:
            pass
        return DocumentExtractResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document extraction failed: {e}") from e


@router.post("/v1/detect/document", response_model=DetectionResponse, tags=["detection"])
async def detect_document(file: UploadFile = File(...)) -> DetectionResponse:
    try:
        data = await file.read()
        extracted = extract_text_from_bytes(file.filename or "upload", data)
        text = (extracted.get("text") or "").strip()
        if not text:
            raise HTTPException(status_code=400, detail="No extractable text found in document. For scanned PDFs, OCR is not enabled in this build.")
        detection = detect_ai_text(text, include_sentences=True)
        try:
            add_history(operation_type="detect_document", filename=extracted["filename"], word_count=detection["word_count"], summary=f"Document detect: {detection['classification']}")
        except Exception:
            pass
        return DetectionResponse(**detection)
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document detection failed: {e}") from e


@router.post("/v1/reports/generate", tags=["reports"])
async def generate_report(req: ReportRequest):
    try:
        pdf = generate_detection_report_pdf(
            title=req.title,
            filename=req.filename,
            text=req.text,
            detection=req.detection.model_dump(),
            report_id=req.report_id,
            analyzed_at=req.analyzed_at,
        )
        try:
            add_history(operation_type="report", filename=req.filename, word_count=req.detection.word_count, summary="Generated AI detection PDF report")
        except Exception:
            pass
        safe_id = "".join(ch for ch in (req.report_id or "").upper() if ch.isalnum() or ch in "-_")
        download_name = f"AI-Detection-Report-{safe_id}.pdf" if safe_id else "AI-Detection-Report.pdf"
        return Response(
            content=pdf,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{download_name}"'},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {e}") from e


@router.get("/v1/history", response_model=HistoryListResponse, tags=["history"])
async def history(limit: int = Query(100, ge=1, le=500)):
    return HistoryListResponse(items=list_history(limit=limit))


@router.get("/v1/history/{item_id}", tags=["history"])
async def history_item(item_id: str):
    item = get_history(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="History item not found")
    return item


@router.delete("/v1/history/{item_id}", tags=["history"])
async def delete_history_item(item_id: str):
    ok = delete_history(item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="History item not found")
    return {"success": True, "id": item_id}
