# Local Voice Agent

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![MLX](https://img.shields.io/badge/MLX-Optimized-green.svg)](https://github.com/ml-explore/mlx)

> **Ultra-low latency voice AI agent with ~4 second end-to-end response time**

A production-ready voice assistant combining local speech processing (Parakeet-MLX STT + Kokoro TTS) with cloud LLM inference. Designed for Apple Silicon, achieving sub-5-second latency from speech to response.

## The Problem

Most voice AI solutions suffer from:
- **High latency** (10-15+ seconds) due to cloud-based STT/TTS
- **Privacy concerns** from sending all audio to third parties
- **GPU requirements** for running local LLMs (8GB+ VRAM)
- **Poor quality** when using fully local models

## The Solution

Local Voice Agent uses a **hybrid architecture**:
- ✅ **Local STT** (Parakeet-MLX on Apple Silicon) - 0.8-1.5s
- ✅ **Cloud LLM** (OpenAI GPT-4o-mini) - 0.8-1.7s  
- ✅ **Local TTS** (Kokoro-82M) - 0.9-1.6s

**Result**: ~4 second total latency with high-quality responses, accessible to any Mac user without expensive GPUs.

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/Sjs2332/Local-voice-agent.git
cd Local-voice-agent
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env and add your OpenAI API key

# 3. Run
python agent.py
```

**First run**: Parakeet model (~2.4GB) will download automatically.

## Architecture

```
┌─────────────┐
│ Microphone  │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────┐
│  Parakeet-MLX (Local STT)       │  ← Apple Silicon optimized
│  • Streaming transcription      │
│  • Adaptive VAD (0.4s silence)  │
└──────┬──────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│  OpenAI GPT-4o-mini (Cloud)     │  ← Quality + accessibility
│  • Streaming responses          │
└──────┬──────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│  Kokoro TTS (Local)             │  ← Natural voice synthesis
│  • Chunked generation           │
│  • Immediate playback           │
└──────┬──────────────────────────┘
       │
       ▼
┌─────────────┐
│  Speakers   │
└─────────────┘
```

### Key Design Decisions

**Why hybrid (local STT/TTS + cloud LLM)?**
- **Accessibility**: No 8GB+ GPU requirement for local LLM
- **Quality**: GPT-4o-mini >> local 7B models for conversational AI
- **Privacy**: Audio never leaves your machine (only text sent to OpenAI)
- **Cost**: ~$0.0001 per interaction vs. expensive GPU hardware

**Why Parakeet-MLX?**
- Optimized for Apple Silicon (M1/M2/M3/M4)
- Streaming transcription (low latency)
- 2.4GB model size (manageable download)
- Competitive accuracy with Whisper

**Why Kokoro TTS?**
- Fast inference on CPU
- Natural-sounding voice
- Lightweight (82M parameters)
- No external API calls

## Performance Metrics

| Component | Latency | Notes |
|-----------|---------|-------|
| **STT (Parakeet)** | 0.8-1.5s | Includes VAD + transcription |
| **LLM (GPT-4o-mini)** | 0.8-1.7s | TTFT (Time To First Token) |
| **TTS (Kokoro)** | 0.9-1.6s | Chunked streaming |
| **Total** | **~4.2s** | End-to-end (silence → audio) |

Tested on M3 MacBook Pro with 16GB RAM.

## Configuration

All settings in `.env`:

```bash
# Required
OPENAI_API_KEY=sk-...

# Optional: Parakeet model selection
PARAKEET_REPO=mlx-community/parakeet-tdt-0.6b-v3

# Optional: VAD tuning (adjust for your mic)
VAD_RMS_THRESHOLD=0.0035      # Voice detection threshold
VAD_MIN_RMS_THRESHOLD=0.0015  # Minimum threshold
```

### VAD Tuning

If the agent doesn't detect your voice:
- **Lower** `VAD_RMS_THRESHOLD` (e.g., 0.0020)
- Increase microphone gain in System Settings

If it picks up too much background noise:
- **Raise** `VAD_RMS_THRESHOLD` (e.g., 0.0050)

## Requirements

- **Hardware**: Apple Silicon Mac (M1/M2/M3/M4)
- **OS**: macOS 11.0+
- **Python**: 3.12+
- **Disk**: 3GB free (for models)
- **Network**: Internet connection (for OpenAI API)

## Project Structure

```
voice-gpt/
├── agent.py                    # Entry point
├── voice_agent/
│   ├── controller/             # Main agent loop
│   ├── listening/              # STT + VAD logic
│   ├── thinking/               # LLM integration
│   ├── speaking/               # TTS playback
│   ├── tts/                    # Kokoro loader
│   └── settings/               # Config + prompts
├── requirements.txt
├── .env.example
└── README.md
```

## Limitations

- **Apple Silicon only**: MLX framework requirement
- **English only**: Parakeet model trained on English
- **OpenAI dependency**: Requires API key + internet
- **Microphone quality**: Low-quality mics may need VAD tuning

## Roadmap

- [ ] Multi-language support (Whisper-MLX fallback)
- [ ] Local LLM option (Qwen/Llama via llama.cpp)
- [ ] Wake word detection
- [ ] Conversation history/memory
- [ ] Voice cloning (custom TTS voices)

## Contributing

Contributions welcome! Please:
1. Fork the repo
2. Create a feature branch
3. Add tests if applicable
4. Submit a PR

## License

MIT License - see [LICENSE](LICENSE) for details.

## Acknowledgments

- [Parakeet-MLX](https://github.com/JosefAlbers/parakeet-mlx) - Fast STT for Apple Silicon
- [Kokoro](https://github.com/hexgrad/kokoro) - High-quality TTS
- [MLX](https://github.com/ml-explore/mlx) - Apple's ML framework

---

**Built with ❤️ for the voice AI community**
