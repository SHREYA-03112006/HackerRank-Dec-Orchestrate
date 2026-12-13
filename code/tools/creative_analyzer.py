"""Multimodal Creative Analyzer for images, videos, and ad copy."""

import base64
import io
import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
from PIL import Image

from db.sqlite_client import resolve_media_path, split_media_paths
from agent.state import APICallBudgetExceeded
from providers.gemini import ProviderQuotaExhausted, get_gemini_provider

CODE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_CACHE_PATH = CODE_DIR / ".cache" / "creative_cache.json"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv"}


@dataclass
class CreativeAnalysisResult:
    ad_id: str
    campaign_id: str
    media_path: Optional[str]
    media_type: str  # "image", "video", "text_only", "missing", "unsupported"
    status: str  # "ok", "cached", "error", "missing_media"
    visual_summary: str = ""
    product_visibility: str = ""
    detected_text_and_cta: str = ""
    copy_alignment: str = ""
    improvement_suggestions: List[str] = field(default_factory=list)
    audio_analyzed: bool = False
    frames_extracted: int = 0
    evidence_ref: Dict[str, str] = field(default_factory=dict)
    error: Optional[str] = None
    image_results: List[Dict[str, Any]] = field(default_factory=list)
    analysis_source: str = "unavailable"  # real_model, mocked_model, cache, unavailable
    provider: Optional[str] = None
    model: Optional[str] = None
    usage: Optional[Dict[str, Any]] = None
    text_evidence: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def encode_image_base64(image_path: Path, max_size: int = 1024) -> str:
    """Load an image with Pillow, resize if needed, and return base64 JPEG string."""
    with Image.open(image_path) as img:
        img = img.convert("RGB")
        img.thumbnail((max_size, max_size))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return base64.b64encode(buf.getvalue()).decode("utf-8")


def extract_video_frames_base64(
    video_path: Path, max_frames: int = 4, max_size: int = 768
) -> List[Dict[str, str]]:
    """Extract evenly spaced frames from a video using OpenCV."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")
    try:
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
        if total_frames <= 0:
            return []

        indices = (
            [0]
            if total_frames == 1
            else sorted({int(i * (total_frames - 1) / max(1, max_frames - 1)) for i in range(max_frames)})
        )
        frames: List[Dict[str, str]] = []
        for idx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(rgb)
            pil_img.thumbnail((max_size, max_size))
            buf = io.BytesIO()
            pil_img.save(buf, format="JPEG", quality=80)
            sec = idx / fps if fps > 0 else 0.0
            ts = f"{int(sec // 60):02d}:{int(sec % 60):02d}"
            frames.append({
                "timestamp": ts,
                "base64": base64.b64encode(buf.getvalue()).decode("utf-8"),
            })
        return frames
    finally:
        cap.release()


def _load_cache(cache_path: Path) -> Dict[str, Any]:
    if cache_path.exists():
        try:
            return json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_cache(cache_path: Path, data: Dict[str, Any]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _text_evidence(ad: Dict[str, Any], campaign_brief: str,
                   video_segments: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
    """Retain source text for downstream reasoning without deriving visual claims."""
    return {
        "ad_copy": ad.get("ad_copy"),
        "cta": ad.get("cta"),
        "campaign_brief": campaign_brief[:1500],
        "video_segments": video_segments or [],
    }


def analyze_creative(
    ad: Dict[str, Any],
    campaign_brief: str,
    video_segments: Optional[List[Dict[str, Any]]] = None,
    client: Optional[Any] = None,
    analysis_source: Optional[str] = None,
    cache_path: Path = DEFAULT_CACHE_PATH,
    use_cache: bool = True,
) -> CreativeAnalysisResult:
    """Analyze every image in an ad gallery or its local video frames."""
    ad_id = str(ad.get("ad_id", ""))
    campaign_id = str(ad.get("campaign_id", ""))
    raw_media_path = ad.get("media_path")
    text_evidence = _text_evidence(ad, campaign_brief, video_segments)
    cache_key = f"gemini::{os.getenv('VISION_MODEL', 'gemini-3.5-flash-lite')}::{ad_id}::{raw_media_path or 'text_only'}"

    # No media reference means there is nothing for Vision to inspect. Return
    # source text for the downstream text reasoning prompt without constructing
    # a provider or inventing a visual summary/recommendation.
    if not split_media_paths(raw_media_path):
        return CreativeAnalysisResult(
            ad_id=ad_id,
            campaign_id=campaign_id,
            media_path=raw_media_path,
            media_type="text_only",
            status="no_media",
            text_evidence=text_evidence,
            evidence_ref={
                "source_id": ad_id,
                "detail": "Text evidence only (ad copy, CTA, campaign brief, and available video metrics); no visual analysis performed.",
            },
        )

    if use_cache:
        cache = _load_cache(cache_path)
        if cache_key in cache:
            cached = CreativeAnalysisResult(**cache[cache_key])
            cached.status = "cached"
            cached.analysis_source = "cache"
            cached.usage = None
            return cached

    media_paths = split_media_paths(raw_media_path)
    media_type = "image" if media_paths else "text_only"
    images_b64: List[Dict[str, str]] = []
    image_results: List[Dict[str, Any]] = []
    media_errors: List[str] = []
    video_result = None
    seen_resolved = set()
    for path in media_paths:
        try:
            resolved = resolve_media_path(path)
            canonical = str(resolved.resolve())
            if canonical in seen_resolved:
                continue
            seen_resolved.add(canonical)
            ext = resolved.suffix.lower()
            if ext in IMAGE_EXTS:
                try:
                    encoded = encode_image_base64(resolved)
                except Exception as exc:
                    media_errors.append(f"Corrupted image {path}: {exc}")
                    image_results.append({"media_path": path, "status": "error", "error": f"Corrupted image: {exc}"})
                    continue
                images_b64.append({"timestamp": path, "base64": encoded})
                image_results.append({"media_path": path, "status": "pending_analysis", "evidence_ref": {"source_id": path, "detail": f"Image in ad {ad_id}."}})
            elif ext in VIDEO_EXTS:
                if video_result is not None:
                    media_errors.append(f"Multiple videos supplied; skipped duplicate video {path}")
                    continue
                video_result = (resolved, path)
            else:
                media_errors.append(f"Unsupported media extension for {path}: {ext}")
                image_results.append({"media_path": path, "status": "unsupported", "evidence_ref": {"source_id": path, "detail": f"Unsupported media extension {ext}."}})
        except FileNotFoundError as exc:
            media_errors.append(str(exc))
            image_results.append({"media_path": path, "status": "missing_media", "error": str(exc), "evidence_ref": {"source_id": path, "detail": "Referenced media file is missing."}})

    if video_result:
        media_type = "video"
        try:
            frames = extract_video_frames_base64(video_result[0])
            images_b64.extend({**frame, "timestamp": f"{video_result[1]}@{frame['timestamp']}"} for frame in frames)
        except Exception as exc:
            media_errors.append(f"Video frame extraction failed for {video_result[1]}: {exc}")

    if not images_b64:
        only_missing = all(x["status"] == "missing_media" for x in image_results)
        return CreativeAnalysisResult(
            ad_id=ad_id,
            campaign_id=campaign_id,
            media_path=raw_media_path,
            media_type="missing" if only_missing else ("video" if video_result else "unsupported"),
            status="missing_media" if only_missing else "error",
            image_results=image_results,
            error="; ".join(media_errors) or None,
            text_evidence=text_evidence,
            evidence_ref={"source_id": ad_id, "detail": "No usable creative media was available."},
        )

    if client is None:
        try:
            client = get_gemini_provider(model_env="VISION_MODEL")
        except Exception as exc:
            return CreativeAnalysisResult(
                ad_id=ad_id,
                campaign_id=campaign_id,
                media_path=raw_media_path,
                media_type=media_type,
                status="error",
                frames_extracted=len(images_b64),
                error=str(exc),
                image_results=image_results,
                text_evidence=text_evidence,
                evidence_ref={"source_id": ad_id, "detail": "Gemini provider not configured."},
            )
    prompt_text = (
        "Analyze this marketing ad creative. Return strict JSON with keys: "
        "visual_summary, product_visibility, detected_text_and_cta, copy_alignment, improvement_suggestions (list of strings). "
        f"Ad Copy: {ad.get('ad_copy')}\nCTA: {ad.get('cta')}\n"
        f"Video Segment Metrics: {json.dumps(video_segments or [])}\n"
        f"Campaign Brief:\n{campaign_brief[:1500]}\n"
        "For every image input, discuss it separately in image_analyses as objects with image_reference and summary."
    )

    try:
        image_inputs = [
            {"reference": item["timestamp"], "data": base64.b64decode(item["base64"])}
            for item in images_b64
        ]
        if hasattr(client, "generate_creative"):
            parsed = client.generate_creative(prompt_text, image_inputs)
        else:
            # Test doubles may implement this adapter protocol directly.
            parsed = client.generate_creative(prompt_text, image_inputs)
        usage = parsed.pop("_usage", None)
        provider_name = parsed.pop("_provider", None)
        model_name = parsed.pop("_model", None)
        provider_source = parsed.pop("_analysis_source", None)
        model_image_results = parsed.get("image_analyses", [])
        parsed_by_ref = {str(x.get("image_reference")): x for x in model_image_results if isinstance(x, dict)}
        for image_result in image_results:
            analyzed = parsed_by_ref.get(str(image_result["media_path"]))
            if analyzed:
                image_result.update({"status": "analyzed", "analysis": analyzed})
            elif image_result["status"] == "pending_analysis":
                image_result.update({"status": "combined_only", "analysis": {"summary": "Included in the combined creative analysis; model omitted an image-specific summary."}})
        result = CreativeAnalysisResult(
            ad_id=ad_id,
            campaign_id=campaign_id,
            media_path=raw_media_path,
            media_type=media_type,
            status="ok" if not media_errors else "partial",
            visual_summary=str(parsed.get("visual_summary", "")),
            product_visibility=str(parsed.get("product_visibility", "")),
            detected_text_and_cta=str(parsed.get("detected_text_and_cta", "")),
            copy_alignment=str(parsed.get("copy_alignment", "")),
            improvement_suggestions=list(parsed.get("improvement_suggestions", [])),
            audio_analyzed=False,
            frames_extracted=len(images_b64),
            image_results=image_results,
            analysis_source=analysis_source or provider_source or getattr(client, "source", "provided_client"),
            provider=provider_name,
            model=model_name or getattr(client, "model", None),
            usage=usage,
            text_evidence=text_evidence,
            evidence_ref={
                "source_id": ad_id,
                "detail": f"Creative analysis of {media_type} ({raw_media_path or 'text_only'}).",
            },
            error="; ".join(media_errors) or None,
        )
        if use_cache:
            cache = _load_cache(cache_path)
            cache[cache_key] = result.to_dict()
            _save_cache(cache_path, cache)
        return result
    except (ProviderQuotaExhausted, APICallBudgetExceeded):
        raise
    except Exception as exc:
        return CreativeAnalysisResult(
            ad_id=ad_id,
            campaign_id=campaign_id,
            media_path=raw_media_path,
            media_type=media_type,
            status="error",
            frames_extracted=len(images_b64),
            error=f"Gemini API error: {exc}",
            analysis_source="unavailable",
            text_evidence=text_evidence,
            evidence_ref={"source_id": ad_id, "detail": "API call failed"},
        )
