# Installation IA - Raspberry Pi 5 (node15.lan)

## Resume

Installation complete des outils d'intelligence artificielle sur Raspberry Pi 5 avec Raspberry Pi OS (Debian Bookworm).

**Date**: Installation terminee
**Systeme**: Raspberry Pi 5, 4GB RAM, Python 3.11.2

## Bibliotheques installees

### Bibliotheques scientifiques de base
- NumPy 2.2.6
- Pandas 2.3.3
- SciPy 1.16.3
- Scikit-learn 1.8.0
- Matplotlib 3.10.8
- Seaborn 0.13.2

### Deep Learning
- PyTorch 2.9.1+cpu
- TorchVision 0.24.1
- TorchAudio 2.9.1

### Hugging Face
- Transformers 4.57.3
- Accelerate 1.12.0
- Datasets 4.4.1
- HuggingFace Hub 0.36.0

### Vision par ordinateur
- OpenCV 4.12.0 (headless)

### STT - Speech-to-Text
- Whisper 20250625 (14 modeles disponibles)
- SpeechRecognition 3.14.4
- Vosk

### LLM - Large Language Models
- LangChain 1.1.3
- Sentence-Transformers 5.2.0
- ChromaDB 1.3.7
- FAISS

### TTS - Text-to-Speech
- gTTS 2.5.4
- pyttsx3 2.99

### Outils audio
- soundfile 0.13.1
- librosa 0.11.0
- pydub

### Jupyter
- Jupyter Core 5.9.1
- IPython 9.8.0
- ipykernel 7.1.0

## Emplacement

Tous les packages sont installes globalement dans:
```
/usr/local/lib/python3.11/dist-packages/
```

## Commandes d'installation

Toutes les installations ont ete faites avec:
```bash
sudo -H pip3 install --break-system-packages --no-cache-dir [package]
```

## Verification

Pour verifier que tout fonctionne:
```bash
python3 -c "import numpy, torch, cv2, whisper, transformers, langchain; print('OK')"
```

## Fichiers sur le serveur

- `NOTE_INSTALLATION.md` - Cette note (documentation complete)

## Notes importantes

1. Installation globale avec `sudo -H pip3` pour eviter les problemes de permissions
2. Utilisation de `--break-system-packages` pour contourner PEP 668 (Debian Bookworm)
3. NumPy 2.2.6 est utilise pour compatibilite avec OpenCV
4. Tous les packages principaux ont ete testes et fonctionnent correctement
5. JupyterLab a un probleme avec `/usr/local/share/jupyter` (corrompu), mais Jupyter Core fonctionne

## Utilisation

### STT (Speech-to-Text)
```python
import whisper
model = whisper.load_model("base")
result = model.transcribe("audio.wav")
```

### LLM (Large Language Models)
```python
from transformers import pipeline
generator = pipeline('text-generation', model='gpt2')
```

### TTS (Text-to-Speech)
```python
from gtts import gTTS
tts = gTTS(text='Bonjour', lang='fr')
tts.save('output.mp3')
```

## Modeles recommandes pour Raspberry Pi

Vu les limitations de ressources:
- **Whisper**: utiliser "tiny" ou "base" pour la vitesse
- **LLM**: GPT-2 Small, DistilBERT, T5-Small
- **TTS**: pyttsx3 pour offline, gTTS pour online

## Contact

Pour toute question ou probleme, consulter la documentation de chaque bibliotheque.

