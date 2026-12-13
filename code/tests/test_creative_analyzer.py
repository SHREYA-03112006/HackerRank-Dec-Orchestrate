"""Mocked-API tests for Phase 3 Multimodal Creative Analyzer."""

import sys
from pathlib import Path

import pytest

CODE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE_DIR))

from db.sqlite_client import discover_media_files  # noqa: E402
from db.sqlite_client import split_media_paths  # noqa: E402
from tools.creative_analyzer import (  # noqa: E402
    CreativeAnalysisResult,
    analyze_creative,
    encode_image_base64,
    extract_video_frames_base64,
)


class _MockClient:
    def __init__(self, fail: bool = False):
        self.calls = 0
        self.fail = fail
        self.source = "mocked_model"

    def generate_creative(self, prompt, images):
        self.calls += 1
        if self.fail:
            raise RuntimeError("Simulated API failure")
        payload = {
            "visual_summary": "Product shown clearly in foreground.",
            "product_visibility": "High",
            "detected_text_and_cta": "Order now",
            "copy_alignment": "Aligned with campaign objective.",
            "improvement_suggestions": ["Test earlier product demo."],
            "image_analyses": [{"image_reference": image["reference"], "summary": f"Analyzed {image['reference']}"} for image in images],
        }
        return payload


def test_image_loading_and_video_frame_extraction():
    media = discover_media_files()
    jpgs = [p for p in media if p.suffix.lower() == ".jpg"]
    mp4s = [p for p in media if p.suffix.lower() == ".mp4"]
    assert len(jpgs) == 60
    assert len(mp4s) == 28

    b64_img = encode_image_base64(jpgs[0])
    assert isinstance(b64_img, str) and len(b64_img) > 100

    frames = extract_video_frames_base64(mp4s[0], max_frames=3)
    assert len(frames) >= 1
    assert "timestamp" in frames[0] and "base64" in frames[0]


def test_missing_and_unsupported_media(tmp_path):
    mock = _MockClient()
    res_missing = analyze_creative(
        {"ad_id": "ad_x", "campaign_id": "camp_x", "media_path": "nonexistent/file.jpg"},
        "Brief",
        client=mock,
        use_cache=False,
    )
    assert res_missing.status == "missing_media"
    assert res_missing.media_type == "missing"

    bad_file = tmp_path / "weird.xyz"
    bad_file.write_text("data", encoding="utf-8")
    res_unsup = analyze_creative(
        {"ad_id": "ad_y", "campaign_id": "camp_x", "media_path": str(bad_file)},
        "Brief",
        client=mock,
        use_cache=False,
    )
    assert res_unsup.status == "error" and res_unsup.media_type == "unsupported"
    assert mock.calls == 0


def test_text_only_ad_skips_vision_and_preserves_text_evidence(monkeypatch):
    def unexpected_provider_call(**kwargs):
        pytest.fail("Vision provider must not be constructed when the ad has no media")

    monkeypatch.setattr("tools.creative_analyzer.get_gemini_provider", unexpected_provider_call)
    result = analyze_creative(
        {"ad_id": "ad_text_only", "campaign_id": "camp_text", "ad_copy": "Save time every week.",
         "cta": "Start now", "media_path": None},
        "Brief evidence", video_segments=[{"metric": "views", "value": 4}],
        use_cache=False,
    )
    assert result.media_type == "text_only"
    assert result.status == "no_media"
    assert result.visual_summary == ""
    assert result.improvement_suggestions == []
    assert result.usage is None
    assert result.text_evidence == {
        "ad_copy": "Save time every week.", "cta": "Start now",
        "campaign_brief": "Brief evidence", "video_segments": [{"metric": "views", "value": 4}],
    }


def test_gallery_paths_are_split_and_deduplicated():
    assert split_media_paths(" media/a.jpg\n\nmedia/b.jpg\nmedia/a.jpg \n") == ["media/a.jpg", "media/b.jpg"]


def test_multiple_image_gallery_analysis_and_individual_evidence(tmp_path):
    images = [p for p in discover_media_files() if p.suffix.lower() == ".jpg"][:2]
    paths = [p.relative_to(CODE_DIR.parent / "dataset").as_posix() for p in images]
    mock = _MockClient()
    result = analyze_creative(
        {"ad_id": "ad_gallery", "campaign_id": "campaign_x", "media_path": "\n".join(paths + [paths[0]])},
        "Brief", client=mock, analysis_source="mocked_model", cache_path=tmp_path / "gallery.json", use_cache=False,
    )
    assert mock.calls == 1
    assert result.media_type == "image"
    assert len(result.image_results) == 2
    assert [x["media_path"] for x in result.image_results] == paths
    assert all(x["status"] == "analyzed" and x["evidence_ref"]["source_id"] == path for x, path in zip(result.image_results, paths))


def test_gallery_handles_bad_files_without_losing_valid_image(tmp_path):
    good = next(p for p in discover_media_files() if p.suffix.lower() == ".jpg")
    good_rel = good.relative_to(CODE_DIR.parent / "dataset").as_posix()
    bad = tmp_path / "corrupt.jpg"
    bad.write_bytes(b"not an image")
    unsupported = tmp_path / "notes.txt"
    unsupported.write_text("x", encoding="utf-8")
    mock = _MockClient()
    result = analyze_creative(
        {"ad_id": "ad_mixed", "campaign_id": "campaign_x", "media_path": f"{good_rel}\n{bad}\n{unsupported}\nmissing.jpg"},
        "Brief", client=mock, analysis_source="mocked_model", cache_path=tmp_path / "mixed.json", use_cache=False,
    )
    assert result.status == "partial"
    assert mock.calls == 1
    assert {x["status"] for x in result.image_results} == {"analyzed", "error", "unsupported", "missing_media"}


def test_structured_output_caching_and_api_failure(tmp_path):
    media = discover_media_files()
    jpg = next(p for p in media if p.suffix.lower() == ".jpg")
    rel_path = jpg.relative_to(CODE_DIR.parent / "dataset").as_posix()
    cache_file = tmp_path / "cache.json"

    mock = _MockClient()
    ad = {"ad_id": "ad_test_1", "campaign_id": "camp_1", "ad_copy": "Buy now", "cta": "Shop", "media_path": rel_path}

    res1 = analyze_creative(ad, "Campaign brief text", client=mock, analysis_source="mocked_model", cache_path=cache_file, use_cache=True)
    assert isinstance(res1, CreativeAnalysisResult)
    assert res1.status == "ok"
    assert res1.analysis_source == "mocked_model"
    assert res1.media_type == "image"
    assert res1.audio_analyzed is False
    assert mock.calls == 1

    res2 = analyze_creative(ad, "Campaign brief text", client=mock, cache_path=cache_file, use_cache=True)
    assert res2.status == "cached"
    assert res2.analysis_source == "cache"
    assert mock.calls == 1

    failing_mock = _MockClient(fail=True)
    res_err = analyze_creative(ad, "Brief", client=failing_mock, cache_path=cache_file, use_cache=False)
    assert res_err.status == "error"
    assert "Simulated API failure" in (res_err.error or "")
