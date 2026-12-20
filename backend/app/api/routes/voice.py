from pathlib import Path
import subprocess
import tempfile
import sys
import logging

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field


router = APIRouter(
    prefix="/voice",
    tags=["Voice"],
)

logger = logging.getLogger("uvicorn.error")

BACKEND_DIR = Path(__file__).resolve().parents[3]

WHISPER_DIR = BACKEND_DIR / "voice" / "whisper"
WHISPER_EXECUTABLE = WHISPER_DIR / "Release" / "whisper-cli.exe"
WHISPER_MODEL = WHISPER_DIR / "models" / "ggml-base.en.bin"

PIPER_DIR = BACKEND_DIR / "voice" / "piper"
PIPER_MODEL = PIPER_DIR / "models" / "en_US-lessac-medium.onnx"
PIPER_CONFIG = Path(str(PIPER_MODEL) + ".json")

MAX_AUDIO_SIZE = 20 * 1024 * 1024


class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=12000)


@router.post("/transcribe")
def transcribe_audio(
    audio: UploadFile = File(...),
):
    if not WHISPER_EXECUTABLE.is_file():
        raise HTTPException(
            status_code=500,
            detail="Whisper executable was not found.",
        )

    if not WHISPER_MODEL.is_file():
        raise HTTPException(
            status_code=500,
            detail="Whisper model was not found.",
        )

    audio_bytes = audio.file.read(MAX_AUDIO_SIZE + 1)

    if not audio_bytes:
        raise HTTPException(
            status_code=400,
            detail="The uploaded audio file is empty.",
        )

    if len(audio_bytes) > MAX_AUDIO_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Audio file exceeds the 20 MB limit.",
        )

    if (
        len(audio_bytes) < 12
        or audio_bytes[:4] != b"RIFF"
        or audio_bytes[8:12] != b"WAVE"
    ):
        raise HTTPException(
            status_code=400,
            detail="Please upload a valid WAV audio file.",
        )

    with tempfile.TemporaryDirectory() as temp_dir:
        audio_path = Path(temp_dir) / "recording.wav"
        audio_path.write_bytes(audio_bytes)

        command = [
            str(WHISPER_EXECUTABLE),
            "-m", str(WHISPER_MODEL),
            "-f", str(audio_path),
            "-l", "en",
            "-ng",
            "-nt",
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
                cwd=str(WHISPER_DIR),
            )

        except subprocess.TimeoutExpired:
            raise HTTPException(
                status_code=504,
                detail="Audio transcription timed out.",
            )

        except OSError:
            logger.exception("Could not start Whisper.")

            raise HTTPException(
                status_code=500,
                detail="Could not start the local Whisper process.",
            )

        if result.returncode != 0:
            logger.error("Whisper stderr: %s", result.stderr)

            raise HTTPException(
                status_code=500,
                detail="Whisper could not transcribe the audio.",
            )

        transcription = result.stdout.strip()

    return {
        "text": transcription,
    }


@router.post("/synthesize")
def synthesize_speech(request: SpeechRequest):
    text = request.text.strip()

    if not text:
        raise HTTPException(
            status_code=400,
            detail="Speech text cannot be empty.",
        )

    if not PIPER_MODEL.is_file():
        logger.error("Missing Piper model: %s", PIPER_MODEL)

        raise HTTPException(
            status_code=500,
            detail="Piper voice model was not found.",
        )

    if not PIPER_CONFIG.is_file():
        logger.error("Missing Piper config: %s", PIPER_CONFIG)

        raise HTTPException(
            status_code=500,
            detail="Piper model configuration was not found.",
        )

    with tempfile.TemporaryDirectory() as temp_dir:
        output_path = Path(temp_dir) / "response.wav"

        command = [
            sys.executable,
            "-m",
            "piper",
            "-m",
            str(PIPER_MODEL),
            "-f",
            str(output_path),
        ]

        logger.info("Starting Piper speech synthesis.")
        logger.info("Python executable: %s", sys.executable)

        try:
            result = subprocess.run(
                command,
                input=text + "\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=90,
                check=False,
                cwd=str(PIPER_DIR),
            )

        except subprocess.TimeoutExpired:
            logger.error("Piper synthesis timed out.")

            raise HTTPException(
                status_code=504,
                detail="Speech synthesis timed out.",
            )

        except OSError:
            logger.exception("Could not start Piper.")

            raise HTTPException(
                status_code=500,
                detail="Could not start Piper.",
            )

        if result.returncode != 0 or not output_path.is_file():
            logger.error("Piper command: %s", command)
            logger.error("Piper return code: %s", result.returncode)
            logger.error("Piper stdout: %s", result.stdout)
            logger.error("Piper stderr: %s", result.stderr)

            raise HTTPException(
                status_code=500,
                detail="Speech synthesis failed.",
            )

        audio_bytes = output_path.read_bytes()

        if (
            len(audio_bytes) <= 44
            or audio_bytes[:4] != b"RIFF"
            or audio_bytes[8:12] != b"WAVE"
        ):
            raise HTTPException(
                status_code=500,
                detail="Piper generated an invalid audio file.",
            )

        logger.info(
            "Speech synthesis successful. Audio size: %s bytes.",
            len(audio_bytes),
        )

    return Response(
        content=audio_bytes,
        media_type="audio/wav",
    )