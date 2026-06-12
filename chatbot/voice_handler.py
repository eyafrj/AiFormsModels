"""
Voice handler — optimisé vitesse
pip install faster-whisper edge-tts
"""

import os
import tempfile
import asyncio
import edge_tts
from faster_whisper import WhisperModel

# Charger le modèle une seule fois au démarrage (pas à chaque requête)
_whisper_model = WhisperModel("tiny", device="cpu", compute_type="int8")


def texte_vers_audio(texte: str, langue: str = "fr-FR") -> str:
    """
    Text-to-speech ultra rapide avec edge-tts (Microsoft, gratuit, offline-like).
    Voix naturelle, pas de délai réseau.
    """
    try:
        path = tempfile.mktemp(suffix=".mp3")

        async def _generer():
            communicate = edge_tts.Communicate(texte, voice="fr-FR-HenriNeural")
            await communicate.save(path)

        asyncio.run(_generer())
        return path

    except Exception as e:
        print(f"[VOICE] erreur TTS : {e}")
        return None


def audio_vers_texte(fichier_audio) -> str:
    """
    Speech-to-text ultra rapide avec faster-whisper (modèle tiny).
    ~3x plus rapide que whisper standard.
    """
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            fichier_audio.save(tmp.name)
            tmp_path = tmp.name

        segments, _ = _whisper_model.transcribe(
            tmp_path,
            language="fr",
            beam_size=1,          # plus rapide
            vad_filter=True,      # ignore les silences
        )
        texte = " ".join(s.text for s in segments).strip()
        os.unlink(tmp_path)
        return texte

    except Exception as e:
        print(f"[VOICE] erreur STT : {e}")
        return ""