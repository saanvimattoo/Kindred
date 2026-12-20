import atexit
import io
import logging
import re
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path

import httpx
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
WHISPER_SERVER_EXECUTABLE = WHISPER_DIR / "Release" / "whisper-server.exe"
WHISPER_MODEL = WHISPER_DIR / "models" / "ggml-base.en.bin"
WHISPER_PORT = 8178
WHISPER_URL = f"http://127.0.0.1:{WHISPER_PORT}"

PIPER_DIR = BACKEND_DIR / "voice" / "piper"
PIPER_MODEL = PIPER_DIR / "models" / "en_US-lessac-medium.onnx"
PIPER_CONFIG = Path(str(PIPER_MODEL) + ".json")

MAX_AUDIO_SIZE = 20 * 1024 * 1024


class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=12000)


# ---------------------------------------------------------------
# Speech to text: keep Whisper loaded in a background server
# ---------------------------------------------------------------

_whisper_lock = threading.Lock()
_whisper_process = None
_whisper_failed = False


def _whisper_server_ready():
    try:
        httpx.get(WHISPER_URL + "/", timeout=1.0)
        return True
    except httpx.HTTPError:
        return False


def _stop_whisper_server():
    if _whisper_process and _whisper_process.poll() is None:
        _whisper_process.terminate()


atexit.register(_stop_whisper_server)


def ensure_whisper_server():
    """Start whisper-server once. Returns False if it can't be used."""

    global _whisper_process, _whisper_failed

    if _whisper_failed:
        return False

    with _whisper_lock:
        if _whisper_server_ready():
            return True

        if not WHISPER_SERVER_EXECUTABLE.is_file():
            logger.warning(
                "whisper-server.exe not found, using the slower CLI."
            )
            _whisper_failed = True
            return False

        try:
            _whisper_process = subprocess.Popen(
                [
                    str(WHISPER_SERVER_EXECUTABLE),
                    "-m", str(WHISPER_MODEL),
                    "--host", "127.0.0.1",
                    "--port", str(WHISPER_PORT),
                    "-l", "en",
                    "-ng",
                    "-t", "4",
                ],
                cwd=str(WHISPER_DIR),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError:
            logger.exception("Could not start whisper-server.")
            _whisper_failed = True
            return False

        deadline = time.time() + 40

        while time.time() < deadline:
            if _whisper_process.poll() is not None:
                break

            if _whisper_server_ready():
                logger.info("Whisper server is ready.")
                return True

            time.sleep(0.5)

        logger.error("whisper-server did not start, using the CLI.")
        _stop_whisper_server()
        _whisper_failed = True
        return False


def clean_transcript(text):
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", text)
    return " ".join(text.split())


def transcribe_with_server(audio_bytes):
    if not ensure_whisper_server():
        return None

    try:
        response = httpx.post(
            WHISPER_URL + "/inference",
            files={"file": ("recording.wav", audio_bytes, "audio/wav")},
            data={"response_format": "json", "temperature": "0.0"},
            timeout=60.0,
        )
        response.raise_for_status()
        return clean_transcript(response.json().get("text", ""))

    except (httpx.HTTPError, ValueError):
        logger.exception("whisper-server request failed, using the CLI.")
        return None


def transcribe_with_cli(audio_bytes):
    if not WHISPER_EXECUTABLE.is_file():
        raise HTTPException(
            status_code=500,
            detail="Whisper executable was not found.",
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

        return clean_transcript(result.stdout)


@router.post("/transcribe")
def transcribe_audio(
    audio: UploadFile = File(...),
):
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

    started = time.perf_counter()

    transcription = transcribe_with_server(audio_bytes)

    if transcription is None:
        transcription = transcribe_with_cli(audio_bytes)

    logger.info(
        "TIMING transcribe: %.2fs",
        time.perf_counter() - started,
    )

    return {
        "text": transcription,
    }


# ---------------------------------------------------------------
# Text to speech: load the Piper voice once
# ---------------------------------------------------------------

_piper_lock = threading.Lock()
_piper_voice = None
_piper_failed = False


def get_piper_voice():
    global _piper_voice, _piper_failed

    if _piper_voice is not None:
        return _piper_voice

    if _piper_failed:
        return None

    with _piper_lock:
        if _piper_voice is not None:
            return _piper_voice

        try:
            from piper import PiperVoice

            _piper_voice = PiperVoice.load(
                str(PIPER_MODEL),
                config_path=str(PIPER_CONFIG),
            )
            logger.info("Piper voice loaded.")

        except Exception:
            logger.exception(
                "Could not load Piper in-process, using the slower CLI."
            )
            _piper_failed = True

        return _piper_voice


def synthesize_in_process(text):
    voice = get_piper_voice()

    if voice is None:
        return None

    buffer = io.BytesIO()

    try:
        with _piper_lock:
            with wave.open(buffer, "wb") as wav_file:
                if hasattr(voice, "synthesize_wav"):
                    voice.synthesize_wav(text, wav_file)
                else:
                    voice.synthesize(text, wav_file)

    except Exception:
        logger.exception("In-process Piper failed, using the CLI.")
        return None

    return buffer.getvalue()


def synthesize_with_cli(text):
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
            logger.error("Piper stderr: %s", result.stderr)

            raise HTTPException(
                status_code=500,
                detail="Speech synthesis failed.",
            )

        return output_path.read_bytes()


@router.post("/synthesize")
def synthesize_speech(request: SpeechRequest):
    text = request.text.strip()

    if not text:
        raise HTTPException(
            status_code=400,
            detail="Speech text cannot be empty.",
        )

    if not PIPER_MODEL.is_file() or not PIPER_CONFIG.is_file():
        raise HTTPException(
            status_code=500,
            detail="Piper voice model was not found.",
        )

    started = time.perf_counter()

    audio_bytes = synthesize_in_process(text)

    if audio_bytes is None:
        audio_bytes = synthesize_with_cli(text)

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
        "TIMING synthesize: %.2fs for %s characters",
        time.perf_counter() - started,
        len(text),
    )

    return Response(
        content=audio_bytes,
        media_type="audio/wav",
    )


def warm_voice():
    """Called at startup so the first spoken turn isn't slow."""

    try:
        if WHISPER_MODEL.is_file():
            ensure_whisper_server()

        if PIPER_MODEL.is_file() and PIPER_CONFIG.is_file():
            synthesize_in_process("Hello.")

    except Exception:
        logger.exception("Voice warm-up failed.")