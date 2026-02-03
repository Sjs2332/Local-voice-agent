from time import sleep

from kokoro import KPipeline


def load_tts():
    print("🔊 Loading Kokoro...")
    pipeline = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    print("✅ Ready (CTRL+C to stop)")
    sleep(1)
    return pipeline
