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
      audio.removeEventListener("canplay", onCanPlay);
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

    const armStallTimer = () => {
      if (settled) return;
      clearStallTimer();
      stallTimer = window.setTimeout(fallback, getNarrationTimeoutMs());
    };

    const start = () => {
      if (settled) return;
      audio.play().catch((err) => {
        if (err?.name === "AbortError") return;
        fallback();
      });
    };

    const onCanPlay = () => {
      if (settled) return;
      start();
    };

    audio.addEventListener("playing", onPlaying);
    audio.addEventListener("error", onError);
    audio.addEventListener("progress", armStallTimer);

    // Only start playback once enough data is buffered. On the first question
    // the S3 presigned URL is fetched cold, so waiting for `canplay` keeps the
    // stall timer from racing a slow-but-alive download. The timer is reset on
    // every `progress` event, so it only fires when the load truly stalls.
    if (audio.readyState >= 3) {
      start();
    } else {
      audio.addEventListener("canplay", onCanPlay);
      armStallTimer();
    }

    narrationCleanupRef.current = () => {
      if (settled) return;
      settled = true;
      cleanup();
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
