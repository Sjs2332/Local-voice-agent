# Local Voice Agent - Project Summary

## 🎯 What This Is

A **production-ready voice AI agent** achieving ~4 second end-to-end latency using a hybrid architecture:
- **Local STT** (Parakeet-MLX) - Privacy + Speed
- **Cloud LLM** (OpenAI GPT-4o-mini) - Quality + Accessibility  
- **Local TTS** (Kokoro) - Natural voice synthesis

## 📊 Key Metrics

| Metric | Value | Notes |
|--------|-------|-------|
| **Total Latency** | ~4.2s | Silence → Audio playback |
| **STT Latency** | 0.8-1.5s | Parakeet-MLX transcription |
| **LLM Latency** | 0.8-1.7s | GPT-4o-mini TTFT |
| **TTS Latency** | 0.9-1.6s | Kokoro generation |
| **Model Size** | 2.4GB | Parakeet download (one-time) |
| **RAM Usage** | ~4GB | During active conversation |

## 🏗️ Architecture Decisions

### Why Hybrid (Not Fully Local)?

**Tradeoff**: Cloud LLM vs. Local LLM

**Decision**: Use OpenAI GPT-4o-mini

**Rationale**:
1. **Accessibility**: No 8GB+ GPU requirement
2. **Quality**: GPT-4o-mini >> local 7B models for conversation
3. **Latency**: 0.8-1.7s TTFT vs. 3-5s+ for local inference
4. **Cost**: ~$0.0001/interaction vs. $2000+ GPU hardware

**Privacy**: Only text sent to OpenAI (audio stays local)

### Why Parakeet-MLX?

- Apple Silicon optimized (M1/M2/M3/M4)
- Streaming transcription (low latency)
- Competitive accuracy with Whisper
- Manageable model size (2.4GB)

### Why Kokoro TTS?

- Fast CPU inference
- Natural-sounding voice
- Lightweight (82M params)
- No API dependencies

## 🎨 Design Highlights

1. **Adaptive VAD**: Automatically adjusts to ambient noise
2. **Streaming Pipeline**: STT/LLM/TTS all stream for perceived speed
3. **Modular Architecture**: Easy to swap components
4. **Production-Ready**: Error handling, logging, metrics

## 📁 File Structure

```
voice-gpt/
├── agent.py                    # Entry point
├── verify_setup.py             # Setup validation
├── requirements.txt            # Dependencies
├── .env.example                # Config template
├── LICENSE                     # MIT
├── README.md                   # Main docs
├── CONTRIBUTING.md             # Contribution guide
└── voice_agent/
    ├── controller/             # Main loop
    ├── listening/              # STT + VAD
    ├── thinking/               # LLM client
    ├── speaking/               # TTS playback
    ├── tts/                    # Kokoro loader
    └── settings/               # Config
```

## 🚀 For Hiring Managers

**This project demonstrates**:

✅ **System Design**: Hybrid architecture balancing latency/quality/cost  
✅ **Performance Engineering**: Sub-5s latency optimization  
✅ **Production Code**: Error handling, logging, configuration  
✅ **Open Source**: Clean docs, MIT license, contribution guide  
✅ **Technical Writing**: Clear README explaining tradeoffs  

**Technologies**:
- Python 3.12+
- MLX (Apple's ML framework)
- OpenAI API integration
- Audio processing (sounddevice, soundfile)
- Streaming architectures

## 🔮 Future Enhancements

- Multi-language support (Whisper-MLX)
- Local LLM option (llama.cpp)
- Wake word detection
- Conversation memory
- Voice cloning

---

**Built to showcase senior-level engineering skills**
