# XTTS v2 Fixes for ROCm/PyTorch 2.9+

## Fix 1: CUDA Assertion in Synthesizer (TTS/utils/synthesizer.py:90)

**Error**: `AssertionError: CUDA is not available on this machine.`

**File**: `/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/utils/synthesizer.py`

**Original (line 89-91)**:
```python
if self.use_cuda:
    assert torch.cuda.is_available(), "CUDA is not availabe on this machine."
```

**Fixed**:
```python
if self.use_cuda:
    # Support both CUDA and ROCm (AMD)
    cuda_available = torch.cuda.is_available()
    rocm_available = hasattr(torch.version, 'hip') and torch.version.hip is not None
    assert cuda_available or rocm_available, "CUDA/ROCm is not available on this machine."
```

---

## Fix 2: weights_only=False for Checkpoint Loading (TTS/utils/io.py:54)

**Error**: `_pickle.UnpicklingError: Weights only load failed... Unsupported global: GLOBAL TTS.tts.configs.xtts_config.XttsConfig`

**File**: `/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/utils/io.py`

**Original (lines 51-54)**:
```python
with fsspec.open(path, "rb") as f:
    return torch.load(f, map_location=map_location, **kwargs)
```

**Fixed**:
```python
with fsspec.open(path, "rb") as f:
    return torch.load(f, map_location=map_location, weights_only=False, **kwargs)
```

---

## Fix 3: Replace torchaudio.load with soundfile (TTS/tts/models/xtts.py:69)

**Error**: `ImportError: TorchCodec is required for load_with_torchcodec. Please install torchcodec to use this function.`

**File**: `/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/tts/models/xtts.py`

**Original (lines 69-88)**:
```python
def load_audio(audiopath, sampling_rate):
    # better load setting following: https://github.com/faroit/python_audio_loading_benchmark

    # torchaudio should chose proper backend to load audio depending on platform
    audio, lsr = torchaudio.load(audiopath)

    # stereo to mono if needed
    if audio.size(0) != 1:
        audio = torch.mean(audio, dim=0, keepdim=True)

    if lsr != sampling_rate:
        audio = torchaudio.functional.resample(audio, lsr, sampling_rate)
    ...
```

**Fixed**:
```python
def load_audio(audiopath, sampling_rate):
    # better load setting following: https://github.com/faroit/python_audio_loading_benchmark
    # Use soundfile directly to avoid torchcodec issues on ROCm
    import soundfile as sf
    audio, lsr = sf.read(audiopath)
    
    # stereo to mono
    if audio.ndim > 1:
        audio = audio.mean(axis=0, keepdims=True)
    else:
        audio = audio[None, :]
    
    # Convert to torch tensor
    import torch
    audio = torch.from_numpy(audio).float()
    
    if lsr != sampling_rate:
        audio = torchaudio.functional.resample(audio, lsr, sampling_rate)
    ...
```

---

## Fix 4: SpeakerManager.name_to_id returns dict (TTS/tts/layers/xtts/xtts_manager.py)

**Error**: `TypeError: 'dict_keys' object is not subscriptable` when accessing `speaker_manager.name_to_id[speaker_name]`

**File**: `/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/tts/layers/xtts/xtts_manager.py`

**Original (lines 7-17)**:
```python
@property
def name_to_id(self):
    return self.speakers.keys()
    
@property
def num_speakers(self):
    return len(self.name_to_id)
    
@property
def speaker_names(self):
    return list(self.name_to_id.keys())
```

**Fixed**:
```python
@property
def name_to_id(self):
    # Return a dict mapping speaker names to their index
    return {name: idx for idx, name in enumerate(self.speakers.keys())}

@property
def num_speakers(self):
    return len(self.speakers)

@property
def speaker_names(self):
    return list(self.speakers.keys())
```

---

## Fix 5: XTTS speaker_name → speaker_id conversion (TTS/utils/synthesizer.py:310)

**Error**: `ValueError: Looks like you are using a multi-speaker model. You need to define either a speaker_idx or a speaker_wav` when using XTTS with speaker name.

**File**: `/home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/utils/synthesizer.py`

**Original (lines 310-328)**:
```python
if self.tts_speakers_file or hasattr(self.tts_model.speaker_manager, "name_to_id"):
    if speaker_name and isinstance(speaker_name, str) and not self.tts_config.model == "xtts":
        if self.tts_config.use_d_vector_file:
            ...
        else:
            speaker_id = self.tts_model.speaker_manager.name_to_id[speaker_name]
    ...
```

**Fixed**:
```python
if self.tts_speakers_file or hasattr(self.tts_model.speaker_manager, "name_to_id"):
    # For XTTS models, convert speaker_name to speaker_id
    if self.tts_config.model == "xtts" and speaker_name:
        speaker_id = self.tts_model.speaker_manager.name_to_id[speaker_name]
    elif speaker_name and isinstance(speaker_name, str) and not self.tts_config.model == "xtts":
        if self.tts_config.use_d_vector_file:
            ...
        else:
            speaker_id = self.tts_model.speaker_manager.name_to_id[speaker_name]
    ...
```

---

## Complete Patch Application Script

```bash
#!/bin/bash
# Apply all XTTS fixes for ROCm

# Fix 1: synthesizer.py CUDA assertion
sed -i '89,91c\
        if self.use_cuda:\
            # Support both CUDA and ROCm (AMD)\
            cuda_available = torch.cuda.is_available()\
            rocm_available = hasattr(torch.version, '"'"'hip'"'"') and torch.version.hip is not None\
            assert cuda_available or rocm_available, '"'"'CUDA/ROCm is not available on this machine.'"'"'' /home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/utils/synthesizer.py

# Fix 2: io.py weights_only=False
sed -i '54s/torch.load(f, map_location=map_location, \*\*kwargs)/torch.load(f, map_location=map_location, weights_only=False, **kwargs)/' /home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/utils/io.py

# Fix 3: xtts.py load_audio - requires manual patch (multi-line)

# Fix 4: xtts_manager.py name_to_id
sed -i '8,17c\
    @property\
    def name_to_id(self):\
        # Return a dict mapping speaker names to their index\
        return {name: idx for idx, name in enumerate(self.speakers.keys())}\
\
    @property\
    def num_speakers(self):\
        return len(self.speakers)\
\
    @property\
    def speaker_names(self):\
        return list(self.speakers.keys())' /home/thomas/.hermes/hermes-agent/venv/lib/python3.11/site-packages/TTS/tts/layers/xtts/xtts_manager.py

# Fix 5: synthesizer.py XTTS speaker handling - requires manual patch (multi-line)
```

---

## Verification

After applying all fixes:
```bash
# Test XTTS CPU mode
python3 -c "
from TTS.api import TTS
tts = TTS(model_name='tts_models/multilingual/multi-dataset/xtts_v2', gpu=False)
tts.tts_to_file(text='Test', speaker='Claribel Dervla', language='en', file_path='/tmp/test.wav')
print('SUCCESS:', os.path.exists('/tmp/test.wav'))
"
```

Expected: `SUCCESS: True` with ~200KB WAV file.