from ..listening import record_and_transcribe
from ..thinking import stream_reply_chunks
from ..speaking import speak, speak_streaming
from ..tts import load_tts


class VoiceAgent:
    def __init__(self, config):
        self.config = config
        self.tts = load_tts()

    def run_cycle(self):
        # 1. Listening
        text, listening_metrics = record_and_transcribe(self.config)

        if not text:
            print("⚠ No speech detected")
            return

        print("🧑 You:", text)
        print("🤖 AI: ", end="", flush=True)

        # 2. Thinking
        reply_stream = stream_reply_chunks(self.config, text)
        collected = []
        llm_metrics = {}

        def _display_and_forward():
            nonlocal llm_metrics
            for chunk, metrics in reply_stream:
                if metrics:
                    llm_metrics.update(metrics)
                if not chunk:
                    continue
                collected.append(chunk)
                print(chunk, end="", flush=True)
                # Yield tuple for speak_streaming
                yield chunk, metrics

        # 3. Speaking
        try:
            tts_metrics = speak_streaming(self.tts, self.config, _display_and_forward())
        except Exception as err:
            print("\n❌ TTS streaming failed:", err)
            fallback = self.config.fallback_reply
            print("🤖 AI:", fallback)
            speak(self.tts, self.config, fallback)
            return

        print()
        if not collected:
            fallback = self.config.fallback_reply
            print("🤖 AI:", fallback)
            speak(self.tts, self.config, fallback)

        # 4. Latency Report
        self._print_latency_report(listening_metrics, llm_metrics, tts_metrics)

    def _print_latency_report(self, listening, llm, tts):
        if not (listening and llm and tts):
            return

        t_silence = listening.get("t_silence", 0)
        t_trans_lat = listening.get("transcription_latency", 0)
        
        t_llm_start = llm.get("t_llm_start", 0)
        t_ttft = llm.get("t_ttft", 0)
        
        t_tts_start = tts.get("t_tts_start", 0)
        t_tts_first_audio = tts.get("t_first_audio_generated", 0)
        t_playback = tts.get("t_playback_start", 0)
        
        # Derived metrics
        vad_to_transcription = t_trans_lat # Audio processed immediately after VAD
        # LLM Overhead: time between transcription end and LLM start (should be near 0)
        # TTS Latency: time from TTS start to first audio generated
        tts_gen_lat = (t_tts_first_audio - t_tts_start) if (t_tts_first_audio and t_tts_start) else 0
        
        # Audio-to-Audio (E2E)
        # From 'Silence Confirmed' to 'Playback Start'
        e2e_latency = (t_playback - t_silence) if (t_playback and t_silence) else 0

        print("\n📊 --- Latency Breakdown ---")
        print(f"   Listening (VAD->Text):    {t_trans_lat*1000:.0f} ms")
        print(f"   Thinking (LLM TTFT):      {t_ttft*1000:.0f} ms")
        print(f"   Speaking (TTS Gen):       {tts_gen_lat*1000:.0f} ms")
        print(f"   -------------------------")
        print(f"⚡ TOTAL (Silence->Audio):   {e2e_latency*1000:.0f} ms")
        print(f"   -------------------------\n")

    def start(self):
        while True:
            try:
                self.run_cycle()
            except KeyboardInterrupt:
                print("\n👋 Exit")
                break
