import os
import subprocess
from pathlib import Path
from threading import Lock

import time

import mlx.core as mx
import numpy as np
import sounddevice as sd
import soundfile as sf

from parakeet_mlx import DecodingConfig, from_pretrained, Beam

PARAKEET_REPO = os.environ.get("PARAKEET_REPO", "mlx-community/parakeet-tdt-1.1b")
PARAKEET_CACHE = Path(
    os.environ.get("PARAKEET_CACHE_DIR", Path.home() / ".cache" / "parakeet_mlx")
)
PARAKEET_CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("PARAKEET_CACHE_DIR", str(PARAKEET_CACHE))

_PARAKEET_MODEL = None
_MODEL_LOCK = Lock()
_DECODING_CONFIG = DecodingConfig(decoding=Beam())
BASE_RMS_THRESHOLD = float(os.environ.get("VAD_RMS_THRESHOLD", "0.010"))
MIN_RMS_THRESHOLD = float(os.environ.get("VAD_MIN_RMS_THRESHOLD", "0.003"))
ADAPTIVE_FACTOR = float(os.environ.get("VAD_ADAPTIVE_FACTOR", "3.0"))
NOISE_HISTORY_LIMIT = int(os.environ.get("VAD_NOISE_HISTORY", "12"))
PRE_SILENCE_CHUNKS = int(os.environ.get("VAD_PRE_PAD_CHUNKS", "10"))
POST_SILENCE_CHUNKS = int(os.environ.get("VAD_POST_PAD_CHUNKS", "2"))


class VADState:
    """Persistent VAD state to avoid re-learning noise floor on every turn."""
    def __init__(self):
        self.noise_history: list[float] = []
        self.current_threshold = BASE_RMS_THRESHOLD
        self.reset_turn()

    def reset_turn(self):
        """Reset transient state for a new turn, but keep adaptation."""
        self.voice_detected = False
        self.trailing_silence_chunks = 0
        self.pre_voice_buffer: list[np.ndarray] = []
        self.kept_chunks: list[np.ndarray] = []


class AudioService:
    """Singleton to keep the microphone stream open and ready."""
    def __init__(self, rate: int, chunk_frames: int):
        self.rate = rate
        self.chunk_frames = chunk_frames
        self.stream = sd.InputStream(
            samplerate=rate, 
            channels=1, 
            dtype="float32", 
            latency="low",
            blocksize=chunk_frames
        )
        self.stream.start()
        print(f"🎤 AudioService started (rate={rate}, chunk={chunk_frames})")

    def read_frames(self, num_frames: int):
        data, overflow = self.stream.read(num_frames)
        if overflow:
            print("⚠ Audio overflow (input buffer full)")
        return data.reshape(-1).astype("float32")
    
    def close(self):
        self.stream.stop()
        self.stream.close()


_AUDIO_SERVICE: "AudioService | None" = None
_VAD_STATE = VADState()


def _get_audio_service(config, chunk_seconds: float) -> AudioService:
    global _AUDIO_SERVICE
    rate = config.input_sample_rate
    chunk_frames = max(1, int(rate * min(chunk_seconds, config.record_seconds)))
    
    if _AUDIO_SERVICE is None:
        _AUDIO_SERVICE = AudioService(rate, chunk_frames)
    return _AUDIO_SERVICE


def record_audio(config, filename="input.wav"):
    """Legacy full record used for fallback."""
    print("🎙 Listening...")
    seconds = config.record_seconds
    rate = config.input_sample_rate
    audio = sd.rec(int(seconds * rate), samplerate=rate, channels=1)
    sd.wait()
    _log_audio_levels(audio.reshape(-1), rate, label="full recording")
    sf.write(filename, audio, rate)
    print("🛑 Saved")


def transcribe(audio_file):
    print("🧠 Transcribing...")
    try:
        model = _get_parakeet_model()
    except Exception as err:
        print("⚠ Parakeet-MLX unavailable, falling back to CLI:", err)
        return _transcribe_cli(audio_file)

    result = model.transcribe(audio_file, decoding_config=_DECODING_CONFIG)
    text = result.text.strip()
    if not text:
        print("⚠ No speech detected")
    return text


def record_and_transcribe(config, filename="input.wav", chunk_seconds: float = 0.4):
    """Capture microphone audio while streaming it into Parakeet for low-latency STT."""
    try:
        model = _get_parakeet_model()
    except Exception as err:
        print("⚠ Parakeet-MLX unavailable, falling back to CLI:", err)
        record_audio(config, filename=filename)
        return _transcribe_cli(filename)

    service = _get_audio_service(config, chunk_seconds)
    audio_stream = service # Use the singleton
    
    # Prepare persistent VAD state for this turn
    _VAD_STATE.reset_turn()
    vad = _VAD_STATE

    rate = config.input_sample_rate
    total_frames = int(rate * config.record_seconds)
    chunk_frames = service.chunk_frames
    
    raw_chunks: list[np.ndarray] = []

    print("🎙 Listening & transcribing...")
    
    # Note: We do NOT open a new InputStream here. We use service.read_frames().
    with model.transcribe_stream(
        context_size=(256, 256), depth=2, decoding_config=_DECODING_CONFIG
    ) as streamer:
        frames_remaining = total_frames
        chunk_index = 1
        
        while frames_remaining > 0:
            frames = min(chunk_frames, frames_remaining)
            mono = audio_stream.read_frames(frames)
            
            raw_chunks.append(mono)
            chunk_rms = _chunk_rms(mono)
            _log_audio_levels(
                mono,
                rate,
                label=f"chunk {chunk_index} (rms={chunk_rms:.4f}, thresh={vad.current_threshold:.4f})",
            )

            voiced = chunk_rms >= vad.current_threshold

            if not vad.voice_detected:
                if not voiced:
                    vad.noise_history.append(chunk_rms)
                    if len(vad.noise_history) > NOISE_HISTORY_LIMIT:
                        vad.noise_history.pop(0)
                    noise_floor = float(np.median(vad.noise_history)) if vad.noise_history else 0.0
                    adaptive_threshold = max(
                        MIN_RMS_THRESHOLD,
                        BASE_RMS_THRESHOLD,
                        noise_floor * ADAPTIVE_FACTOR,
                    )
                    if abs(adaptive_threshold - vad.current_threshold) > vad.current_threshold * 0.1:
                        print(
                            f"🎚 Updating VAD threshold from {vad.current_threshold:.4f} to {adaptive_threshold:.4f}"
                        )
                    vad.current_threshold = adaptive_threshold
                else:
                    print(f"🗣 Voice start detected (rms={chunk_rms:.4f} > {vad.current_threshold:.4f})")

            if voiced:
                if not vad.voice_detected and vad.pre_voice_buffer:
                    print("✅ Voice detected — prepending buffered audio.")
                    for buff_chunk in vad.pre_voice_buffer:
                        vad.kept_chunks.append(buff_chunk)
                        streamer.add_audio(mx.array(buff_chunk))
                    vad.pre_voice_buffer.clear()
                vad.voice_detected = True
                vad.trailing_silence_chunks = 0
                vad.kept_chunks.append(mono)
                streamer.add_audio(mx.array(mono))
            else:
                if not vad.voice_detected:
                    vad.pre_voice_buffer.append(mono)
                    if len(vad.pre_voice_buffer) > PRE_SILENCE_CHUNKS:
                        vad.pre_voice_buffer = vad.pre_voice_buffer[-PRE_SILENCE_CHUNKS:]
                else:
                    # Voice was detected previously, now we are in silence.
                    vad.kept_chunks.append(mono)
                    streamer.add_audio(mx.array(mono))
                    vad.trailing_silence_chunks += 1
                    
                    # Early exit if we have enough silence after speech
                    silence_duration = vad.trailing_silence_chunks * chunk_seconds
                    if silence_duration >= 0.4:
                        print(f"🛑 Silence confirmed ({silence_duration:.1f}s) — processing early.")
                        t_silence = time.time()
                        frames_remaining = 0  # Break the loop
                        
            frames_remaining -= frames
            chunk_index += 1

        # Add a brief silence tail so the decoder flushes the last tokens.
        streamer.add_audio(mx.zeros(int(rate * 0.5)))
        result = streamer.result

    audio_to_save = vad.kept_chunks if (vad.voice_detected and vad.kept_chunks) else raw_chunks
    if audio_to_save:
        label = "combined stream" if vad.voice_detected else "raw recording"
        full_audio = np.concatenate(audio_to_save).astype("float32")
        _log_audio_levels(full_audio, rate, label=label)
        sf.write(filename, full_audio.reshape(-1, 1), rate)
        
    t_process_start = time.time()
    print("🛑 Saved. Processing...")

    # Always perform a full transcription on the complete audio buffer for maximum accuracy and context.
    # The streaming result is often fragmented or hallucinated due to short context windows.
    metrics = {"t_silence": t_silence if 't_silence' in locals() else time.time()}
    
    if vad.voice_detected:
        print("🧠 Transcribing full audio for accuracy...")
        try:
            # We use the 'filename' which contains the full wav
            t_process_start = time.time()
            result = model.transcribe(filename, decoding_config=_DECODING_CONFIG)
            t_process_end = time.time()
            text = result.text.strip()
            metrics["transcription_latency"] = t_process_end - t_process_start
            print(f"✅ Transcription: '{text}' (Latency: {metrics['transcription_latency']:.3f}s)")
        except Exception as err:
            print("❌ Transcription failed:", err)
            text = ""
    else:
        text = ""
        print("⚠ No speech detected")
        print(
            f"⚠ VAD threshold (rms>{vad.current_threshold:.4f}) not crossed. "
            "Increase mic gain or speak closer."
        )

    return text, metrics


def _get_parakeet_model():
    global _PARAKEET_MODEL
    if _PARAKEET_MODEL is not None:
        return _PARAKEET_MODEL
    with _MODEL_LOCK:
        if _PARAKEET_MODEL is None:
            print("🔊 Loading Parakeet-MLX...")
            try:
                _PARAKEET_MODEL = from_pretrained(
                    PARAKEET_REPO,
                    dtype=mx.bfloat16,
                    cache_dir=str(PARAKEET_CACHE),
                )
                print("✅ Parakeet ready")
            except Exception as err:
                print("❌ Failed to load Parakeet-MLX:", err)
                raise
    return _PARAKEET_MODEL


def _transcribe_cli(audio_file):
    subprocess.run(
        [
            "parakeet-mlx",
            audio_file,
            "--output-format",
            "txt",
            "--cache-dir",
            str(PARAKEET_CACHE),
        ]
    )
    txt_file = audio_file.replace(".wav", ".txt")
    return open(txt_file).read().strip() if os.path.exists(txt_file) else ""


def _log_audio_levels(samples: np.ndarray, rate: int, label: str = ""):
    """Print debugging information about audio amplitude for troubleshooting."""
    if samples.size == 0:
        print(f"🔇 {label or 'audio'}: no samples captured.")
        return
    rms = float(np.sqrt(np.mean(np.square(samples))))
    peak = float(np.max(np.abs(samples)))
    duration = samples.size / rate if rate else 0.0
    tag = f"[{label}]" if label else ""
    print(f"🔎 Audio{tag}: duration={duration:.2f}s rms={rms:.4f} peak={peak:.4f}")


def _chunk_rms(samples: np.ndarray) -> float:
    if samples.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(samples))))
