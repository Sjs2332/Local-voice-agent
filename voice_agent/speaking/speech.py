import os
import re
import queue
import threading
from typing import Iterable, Iterator, Tuple, Dict

import numpy as np
import sounddevice as sd

CHUNK_CHAR_LIMIT = 160


def apply_emotion(text: str) -> Tuple[str, bool]:
    """Map tagged emotions + banned literal cues to phonetic speech noises."""
    emotion_map = {
        "laugh": "hhuhhh huhhhhhh huhhh",
        "giggle": "mmhmhmhmh",
        "smile": "mmhmmm",
        "flirty": "mhhh... mmhm...",
        "thinking": "mm... hmm...",
        "unsure": "uhhhh...",
        "excited": "ahhhh ok ok ok...",
        "surprised": "ohhhhhh!",
        "awkward": "uhm... mmhh— no wait...",
        "soft": "mmm... okay...",
        "confident": "mm. yeah.",
        "tease": "mmhm... you’re funny",
        "curious": "oh? mmh?",
        "embarrassed": "uhhh... stop...",
    }

    def _replace_tag(value: str, key: str, sound: str) -> Tuple[str, bool]:
        pattern = re.compile(re.escape(f"[{key}]"), re.IGNORECASE)
        new_value, count = pattern.subn(sound, value)
        return new_value, count > 0

    processed = text
    used_emotion = False
    for key, sound in emotion_map.items():
        processed, replaced = _replace_tag(processed, key, sound)
        used_emotion = used_emotion or replaced

    banned_map = {
        "haha": "mmhh...",
        "giggle": "mmhmhmhm",
        "laughs": "hhuhh...",
        "hehe": "mmh...",
        "lol": "mm...",
    }
    for word, replacement in banned_map.items():
        pattern = re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE)
        processed, replaced = pattern.subn(replacement, processed)
        used_emotion = used_emotion or replaced > 0

    return processed, used_emotion


def _pop_ready_chunk(buffer: str, max_chars: int) -> Tuple[str, str]:
    """Split the buffer when we reach punctuation or length thresholds."""
    working = buffer.lstrip()
    if not working:
        return "", ""

    punctuation_match = re.search(r'([.!?])( +|$)', working)
    if punctuation_match and punctuation_match.end() <= max_chars:
        idx = punctuation_match.end()
        chunk = working[:idx].strip()
        remainder = working[idx:].lstrip()
        if chunk:
            return chunk, remainder

    if len(working) > max_chars:
        split_idx = working.rfind(" ", 0, max_chars)
        if split_idx == -1:
            split_idx = max_chars
        chunk = working[:split_idx].strip()
        remainder = working[split_idx:].lstrip()
        if chunk:
            return chunk, remainder

    return "", working


import time

def speak_streaming(tts_pipeline, config, text_stream: Iterable[Tuple[str, Dict]]):
    """
    Generate audio chunks in the main thread (producer) and play them 
    in a background thread (consumer) to reduce latency intervals.
    """
    audio_queue = queue.Queue()
    stop_event = threading.Event()
    
    # Metrics
    t_first_audio_generated = None
    t_playback_start = None
    ttfa_printed = False

    def _playback_worker():
        nonlocal t_playback_start
        while not stop_event.is_set() or not audio_queue.empty():
            try:
                audio_chunk, sample_rate = audio_queue.get(timeout=0.1)
            except queue.Empty:
                continue

            if t_playback_start is None:
                t_playback_start = time.time()
                
            sd.play(audio_chunk, samplerate=sample_rate)
            sd.wait()
            audio_queue.task_done()

    playback_thread = threading.Thread(target=_playback_worker, daemon=True)
    playback_thread.start()

    buffer = ""
    chunk_index = 0
    t_tts_start = None

    try:
        def _process_chunk(text_chunk):
            nonlocal chunk_index, t_first_audio_generated, t_tts_start, ttfa_printed
            processed_text, used_emotions = apply_emotion(text_chunk)
            if used_emotions:
                print(f"🎭 Emotion cues detected in chunk {chunk_index} → phonetic delivery.")
            
            if t_tts_start is None:
                t_tts_start = time.time()
                
            print(f"🗣 Generating chunk {chunk_index}...")
            generator = tts_pipeline(processed_text, voice=config.voice)
            # Kokoro generator yields (graphemes, phonemes, audio)
            for _, _, audio in generator:
                if t_first_audio_generated is None:
                    t_first_audio_generated = time.time()
                    
                audio_f32 = np.array(audio, dtype="float32")
                audio_queue.put((audio_f32, config.output_sample_rate))

        for item in text_stream:
            if isinstance(item, tuple):
                piece, metrics = item
            else:
                piece, metrics = item, {}
                
            if not piece:
                continue
                
            # If we received TTFT metric from LLM, we can assume this is the start of flow
            if "t_ttft" in metrics and t_tts_start is None:
                 t_tts_start = time.time() # Roughly align with first token arrival

            buffer += piece
            chunk, remainder = _pop_ready_chunk(buffer, CHUNK_CHAR_LIMIT)
            while chunk:
                chunk_index += 1
                _process_chunk(chunk)
                buffer = remainder
                chunk, remainder = _pop_ready_chunk(buffer, CHUNK_CHAR_LIMIT)
            buffer = remainder

        if buffer.strip():
            chunk_index += 1
            _process_chunk(buffer.strip())
            
        # Wait for playback to start to capture metric
        while t_playback_start is None and playback_thread.is_alive():
             time.sleep(0.01)
             
        return {
            "t_tts_start": t_tts_start,
            "t_first_audio_generated": t_first_audio_generated, 
            "t_playback_start": t_playback_start
        }

    finally:
        stop_event.set()
        playback_thread.join()


def speak(tts_pipeline, config, text: str):
    """Fallback helper to speak a complete string (non-streaming)."""
    def singleton_stream() -> Iterator[str]:
        yield text

    speak_streaming(tts_pipeline, config, singleton_stream())
