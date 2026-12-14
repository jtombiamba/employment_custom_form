import { useCallback, useEffect, useRef } from "react";
import { getNarrationTimeoutMs } from "../utils/runtimeConfig";

interface UseQuestAudioArgs {
  muted: boolean;
  audioSrc: string | null;
  hintAudioSrc: string | null;
  spokenText: string;
  hintText: string;
}

export function useQuestAudio({
  muted,
  audioSrc,
  hintAudioSrc,
  spokenText,
  hintText,
}: UseQuestAudioArgs) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const hintAudioRef = useRef<HTMLAudioElement>(null);
  const narrationCleanupRef = useRef<(() => void) | null>(null);

  const speak = useCallback(
    (text: string) => {
      if (muted || !("speechSynthesis" in window)) return;
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = "fr-FR";
      utterance.rate = 0.9;
      window.speechSynthesis.speak(utterance);
    },
    [muted],
  );

  const playHint = useCallback(() => {
    if (muted || !hintText) return;
    const audio = hintAudioRef.current;
    if (hintAudioSrc && audio) {
      audio.play().catch(() => speak(hintText));
    } else {
      speak(hintText);
    }
  }, [hintAudioSrc, hintText, muted, speak]);

  const playNarration = useCallback(() => {
    narrationCleanupRef.current?.();
    narrationCleanupRef.current = null;

    const audio = audioRef.current;
    if (!audioSrc || !audio) {
      speak(spokenText);
      return;
    }

    let settled = false;

    const cleanup = () => {
      window.clearTimeout(timer);
      audio.removeEventListener("playing", onPlaying);
      audio.removeEventListener("error", onError);
    };

    const fallback = () => {
      if (settled) return;
      settled = true;
      cleanup();
      audio.pause();
      speak(spokenText);
    };

    const onPlaying = () => {
      if (settled) return;
      settled = true;
      cleanup();
    };

    const onError = () => fallback();

    const timer = window.setTimeout(fallback, getNarrationTimeoutMs());

    audio.addEventListener("playing", onPlaying);
    audio.addEventListener("error", onError);

    narrationCleanupRef.current = () => {
      if (settled) return;
      settled = true;
      cleanup();
      audio.pause();
    };

    audio.play().catch((err) => {
      if (err?.name === "AbortError") return;
      fallback();
    });
  }, [audioSrc, speak, spokenText]);

  useEffect(() => {
    return () => {
      narrationCleanupRef.current?.();
      narrationCleanupRef.current = null;
    };
  }, []);

  return { audioRef, hintAudioRef, playNarration, playHint };
}
