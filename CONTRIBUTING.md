# Local Voice Agent - Contributing Guide

Thank you for considering contributing to Local Voice Agent! This document provides guidelines for contributing to the project.

## Development Setup

```bash
# Clone the repository
git clone https://github.com/Sjs2332/Local-voice-agent.git
cd Local-voice-agent

# Create virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Add your OpenAI API key to .env
```

## Code Style

- Follow PEP 8 guidelines
- Use type hints where applicable
- Add docstrings to public functions
- Keep functions focused and single-purpose

## Testing

Before submitting a PR:
1. Test the agent end-to-end
2. Verify VAD detection works with different microphones
3. Check that latency metrics are logged correctly

## Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Areas for Contribution

- **Multi-language support**: Integrate Whisper-MLX for non-English
- **Local LLM integration**: Add llama.cpp support
- **Wake word detection**: Implement always-listening mode
- **Performance optimization**: Reduce latency further
- **Documentation**: Improve setup guides and troubleshooting

## Questions?

Open an issue or start a discussion!
