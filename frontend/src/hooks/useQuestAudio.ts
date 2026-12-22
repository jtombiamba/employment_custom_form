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
      utterance.rate = 0.85;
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
    let stallTimer: number | undefined;

    const clearStallTimer = () => {
      if (stallTimer !== undefined) {
        window.clearTimeout(stallTimer);
        stallTimer = undefined;
      }
    };

    const cleanup = () => {
      clearStallTimer();
      audio.removeEventListener("playing", onPlaying);
      audio.removeEventListener("error", onError);
      audio.removeEventListener("progress", armStallTimer);
    };

    const settle = () => {
      if (settled) return;
      settled = true;
      cleanup();
    };

    const fallback = () => {
      if (settled) return;
      settle();
      audio.pause();
      speak(spokenText);
    };

    const onPlaying = () => settle();

    const onError = () => fallback();

    const armStallTimer = () => {
      if (settled) return;
      clearStallTimer();
      stallTimer = window.setTimeout(fallback, getNarrationTimeoutMs());
    };

    audio.addEventListener("playing", onPlaying);
    audio.addEventListener("error", onError);
    audio.addEventListener("progress", armStallTimer);

    // Call play() immediately rather than waiting for `canplay`: browsers that
    // ignore `preload="auto"` (notably iOS Safari) never start loading on their
    // own, so a passive `canplay` wait leaves the narration silent until the
    // stall timer fires and falls back to the synthesizer. play() both triggers
    // the load and queues playback. The stall timer is reset on every
    // `progress` event, so a slow-but-alive S3 fetch never trips it.
    armStallTimer();
    audio.play().catch((err) => {
      if (err?.name === "AbortError") return;
      if (err?.name === "NotAllowedError") {
        // Autoplay is blocked (no user gesture yet). Stay silent instead of
        // falling back to the synthesizer; preload the audio in the background
        // so the next gesture (the "Réjouer" button) plays it instantly.
        settle();
        audio.load();
        return;
      }
      fallback();
    });

    narrationCleanupRef.current = () => {
      if (settled) return;
      settle();
      audio.pause();
    };
  }, [audioSrc, speak, spokenText]);

  useEffect(() => {
    return () => {
      narrationCleanupRef.current?.();
      narrationCleanupRef.current = null;
    };
  }, []);

  return { audioRef, hintAudioRef, playNarration, playHint };
}
