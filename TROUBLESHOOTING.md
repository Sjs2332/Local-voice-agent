# Troubleshooting Guide

## Common Issues

### 1. "No speech detected" / Agent doesn't hear me

**Symptoms**: 
```
⚠ No speech detected
⚠ VAD threshold (rms>0.0035) not crossed
```

**Solutions**:
1. **Increase microphone gain** in System Settings → Sound → Input
2. **Lower VAD threshold** in `.env`:
   ```bash
   VAD_RMS_THRESHOLD=0.0020  # Lower = more sensitive
   ```
3. **Speak louder** or move closer to microphone
4. **Check microphone** is selected correctly (not using wrong input device)

### 2. Agent keeps listening forever (doesn't stop)

**Symptoms**: Keeps recording past 30 seconds or never processes speech

**Solutions**:
1. **Raise VAD threshold** (background noise too high):
   ```bash
   VAD_RMS_THRESHOLD=0.0050  # Higher = less sensitive
   ```
2. **Reduce background noise** (fans, AC, etc.)
3. Check logs for RMS values - threshold should be between ambient noise and speech

### 3. "Audio overflow" warnings

**Symptoms**:
```
⚠ Audio overflow (input buffer full)
```

**Impact**: Usually harmless - just means processing is slightly behind capture

**Solutions** (if causing issues):
1. Close other audio applications
2. Reduce system load (close heavy apps)
3. This is normal during initial buffering

### 4. Slow download / model not found

**Symptoms**: Parakeet model download fails or is very slow

**Solutions**:
1. **Check disk space**: Need 3GB+ free
2. **Use curl download** (faster):
   ```bash
   mkdir -p ~/.cache/huggingface/hub/models--mlx-community--parakeet-tdt-0.6b-v3/snapshots/ed2b7e8c15f9aaa0b5772e2efb986255eaef7e15
   cd ~/.cache/huggingface/hub/models--mlx-community--parakeet-tdt-0.6b-v3/snapshots/ed2b7e8c15f9aaa0b5772e2efb986255eaef7e15
   curl -L -O "https://huggingface.co/mlx-community/parakeet-tdt-0.6b-v3/resolve/main/model.safetensors"
   curl -L -O "https://huggingface.co/mlx-community/parakeet-tdt-0.6b-v3/resolve/main/config.json"
   curl -L -O "https://huggingface.co/mlx-community/parakeet-tdt-0.6b-v3/resolve/main/tokenizer.model"
   curl -L -O "https://huggingface.co/mlx-community/parakeet-tdt-0.6b-v3/resolve/main/tokenizer.vocab"
   curl -L -O "https://huggingface.co/mlx-community/parakeet-tdt-0.6b-v3/resolve/main/vocab.txt"
   ```

### 5. OpenAI API errors

**Symptoms**:
```
Error: Invalid API key
Error: Rate limit exceeded
```

**Solutions**:
1. **Check API key** in `.env` is correct
2. **Verify billing** on OpenAI account
3. **Check rate limits** (free tier has limits)
4. **Network issues**: Verify internet connection

### 6. High latency (>6 seconds)

**Symptoms**: Responses take 6+ seconds

**Possible causes**:
1. **Slow internet**: LLM API calls timing out
2. **First run**: Models loading into memory (normal)
3. **System load**: Close other heavy applications
4. **Check logs** for breakdown:
   ```
   📊 --- Latency Breakdown ---
   Listening: XXX ms
   Thinking: XXX ms  ← If >3s, network issue
   Speaking: XXX ms
   ```

### 7. Python version issues

**Symptoms**:
```
ERROR: Could not find a version that satisfies the requirement parakeet-mlx
```

**Solution**: Must use Python 3.12+
```bash
# Check version
python3 --version

# Use specific version
python3.12 -m venv .venv
```

### 8. Not working on Intel Mac

**Symptoms**: MLX errors, slow performance

**Solution**: **Apple Silicon only** - MLX framework requires M1/M2/M3/M4 chip

## Debug Mode

To see detailed logs:

```python
# In voice_agent/listening/audio_io.py
# All debug logs are already enabled by default
# Look for lines starting with 🔎
```

## Getting Help

1. **Check logs** for specific error messages
2. **Run verify_setup.py** to check configuration
3. **Open an issue** on GitHub with:
   - Error message
   - System info (Mac model, macOS version)
   - Relevant log output

## Performance Tuning

### Optimize for Speed

```bash
# In .env
VAD_RMS_THRESHOLD=0.0050  # Higher = faster detection
```

### Optimize for Accuracy

```bash
# In .env  
VAD_RMS_THRESHOLD=0.0020  # Lower = catch quieter speech
```

### Balance (Recommended)

```bash
# In .env
VAD_RMS_THRESHOLD=0.0035  # Good middle ground
```
