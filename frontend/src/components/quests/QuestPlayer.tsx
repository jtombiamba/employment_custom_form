import { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import {
  completePlaythrough,
  getPublicQuest,
  startPlaythrough,
  submitAttempt,
  submitHandwritingAttempt,
} from "../../api/publicQuests";
import type {
  AttemptResult,
  CompletionResult,
  PublicChallenge,
  PublicQuest,
} from "../../types/quests";
import { extractApiError } from "../../utils/errors";
import { getNarrationTimeoutMs, resolveMediaUrl } from "../../utils/runtimeConfig";
import { ChoiceGrid } from "./ChoiceGrid";
import { CompletionView } from "./CompletionView";
import { HandwritingPad } from "./HandwritingPad";
import { HUD, type ChallengeStatus } from "./HUD";
import { Mascot, type MascotMood } from "./Mascot";
import { NumberPad } from "./NumberPad";
import { StarBurst } from "./StarBurst";

export function QuestPlayer() {
  const { pin } = useParams<{ pin: string }>();

  const [quest, setQuest] = useState<PublicQuest | null>(null);
  const [playthroughId, setPlaythroughId] = useState<string | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [statuses, setStatuses] = useState<ChallengeStatus[]>([]);
  const [score, setScore] = useState(0);
  const [totalPoints, setTotalPoints] = useState(0);
  const [selectedValue, setSelectedValue] = useState<string | null>(null);
  const [numberValue, setNumberValue] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [mascotMood, setMascotMood] = useState<MascotMood>("idle");
  const [muted, setMuted] = useState<boolean>(() => localStorage.getItem("quest-muted") === "1");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [transcribedText, setTranscribedText] = useState<string | null>(null);
  const [completion, setCompletion] = useState<CompletionResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const challenge: PublicChallenge | undefined = quest?.challenges[currentIndex];
  const audioRef = useRef<HTMLAudioElement>(null);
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

  const toggleMute = useCallback(() => {
    setMuted((m) => {
      const next = !m;
      localStorage.setItem("quest-muted", next ? "1" : "0");
      return next;
    });
  }, []);

  const loadQuest = useCallback(async () => {
    if (!pin) return;
    try {
      const data = await getPublicQuest(pin);
      setQuest(data);
      setStatuses(data.challenges.map(() => "pending"));
      setTotalPoints(data.challenges.reduce((sum, c) => sum + c.points, 0));
      const { playthrough_id } = await startPlaythrough(pin);
      setPlaythroughId(playthrough_id);
    } catch (err) {
      setError(extractApiError(err).message);
    }
  }, [pin]);

  useEffect(() => {
    loadQuest();
  }, [loadQuest]);

  const currentChallengeId = challenge?.id;
  const spokenText = challenge?.spoken_text || challenge?.display_text || "";
  const audioSrc = challenge?.audio_url ? resolveMediaUrl(challenge.audio_url) : null;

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
    if (currentChallengeId && quest?.settings.auto_read_questions !== false) {
      playNarration();
    }
  }, [currentChallengeId, quest?.settings.auto_read_questions, playNarration]);

  useEffect(() => {
    return () => {
      narrationCleanupRef.current?.();
      narrationCleanupRef.current = null;
    };
  }, []);

  const processResult = async (result: AttemptResult) => {
    setScore(result.score);
    setFeedback(result.feedback);
    setTranscribedText(result.transcribed_text);

    const nextStatuses = [...statuses];
    nextStatuses[currentIndex] = result.is_correct ? "correct" : "retry";
    setStatuses(nextStatuses);

    if (result.is_correct) {
      setMascotMood("cheer");
      const isLast = nextStatuses.every((s) => s !== "pending");
      if (isLast) {
        const done = await completePlaythrough(playthroughId!);
        setCompletion(done);
      } else {
        setTimeout(() => {
          setSelectedValue(null);
          setNumberValue("");
          setTranscribedText(null);
          setFeedback(null);
          setMascotMood("idle");
          setCurrentIndex((i) => i + 1);
        }, 1200);
      }
    } else {
      setMascotMood("idle");
      setSelectedValue(null);
      setNumberValue("");
    }
  };

  const handleSubmit = async (answer: string) => {
    if (!playthroughId || !challenge) return;
    setIsSubmitting(true);
    setMascotMood("thinking");
    try {
      const result = await submitAttempt(playthroughId, challenge.id, answer);
      await processResult(result);
    } catch (err) {
      setFeedback(extractApiError(err).message);
      setMascotMood("idle");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleRecognize = async (imageBlob: Blob) => {
    if (!playthroughId || !challenge) return;
    setIsSubmitting(true);
    setMascotMood("thinking");
    try {
      const result = await submitHandwritingAttempt(playthroughId, challenge.id, imageBlob);
      await processResult(result);
    } catch (err) {
      setFeedback(extractApiError(err).message);
      setMascotMood("idle");
    } finally {
      setIsSubmitting(false);
    }
  };

  if (error) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#8ECAE6] p-6">
        <div className="rounded-2xl bg-white p-8 text-center shadow-lg">
          <p className="text-3xl">😢</p>
          <p className="mt-2 text-lg font-semibold text-gray-800">{error}</p>
        </div>
      </div>
    );
  }

  if (!quest || !challenge || !playthroughId) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#8ECAE6]">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-white border-t-transparent" />
      </div>
    );
  }

  if (completion) {
    return <CompletionView completion={completion} />;
  }
  return (
    <div
      className="min-h-screen"
      style={{
        background: "radial-gradient(circle at 30% 30%, #FFD166 0%, #FF8C7A 55%, #8ECAE6 100%)",
      }}
    >
      {audioSrc && (
        <audio ref={audioRef} src={audioSrc} preload="auto" data-testid="narration-audio" />
      )}
      <div className="mx-auto max-w-5xl px-4 py-6">
        <HUD
          statuses={statuses}
          score={score}
          totalPoints={totalPoints}
          muted={muted}
          onToggleMute={toggleMute}
        />

        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {/* Left: mascot & celebration zone */}
          <div className="relative flex flex-col items-center justify-center rounded-3xl p-6">
            <div className="h-48 w-48 md:h-64 md:w-64">
              <Mascot mood={mascotMood} />
            </div>
            {mascotMood === "cheer" && (
              <p className="mt-2 text-xl font-bold text-white">🌟 Bravo ! 🌟</p>
            )}
            {mascotMood === "cheer" && <StarBurst />}
          </div>

          {/* Right: question & input zone */}
          <div className="rounded-3xl bg-[#FFF8E7] p-6 shadow-lg">
            <div className="mb-3 flex items-center justify-between">
              <span className="rounded-full bg-white px-3 py-1 text-xs font-bold text-gray-500 shadow">
                Question {currentIndex + 1} / {quest.challenges.length}
              </span>
              <div className="flex gap-2">
                <button
                  onClick={playNarration}
                  aria-label="Réécouter"
                  className="rounded-full bg-[#8ECAE6] px-3 py-1.5 text-sm font-semibold text-gray-900 shadow hover:bg-[#7bb8d4]"
                >
                  🔊 Rejouer
                </button>
                {challenge.hint_text && (
                  <button
                    onClick={() => speak(challenge.hint_text)}
                    aria-label="Indice"
                    className="rounded-full bg-[#FFD166] px-3 py-1.5 text-sm font-semibold text-gray-900 shadow hover:bg-amber-200"
                  >
                    💡 Indice
                  </button>
                )}
              </div>
            </div>

            <p className="mb-4 text-2xl font-bold leading-snug text-gray-900">
              {challenge.display_text}
            </p>

            {challenge.input_type === "multiple_choice" ? (
              <ChoiceGrid
                options={challenge.options}
                selectedValue={selectedValue}
                onSelect={setSelectedValue}
                onSubmit={() => selectedValue && handleSubmit(selectedValue)}
                disabled={isSubmitting}
              />
            ) : challenge.input_type === "handwriting_pad" ? (
              <HandwritingPad disabled={isSubmitting} onRecognize={handleRecognize} />
            ) : (
              <NumberPad
                value={numberValue}
                onChange={setNumberValue}
                onSubmit={() => handleSubmit(numberValue)}
                disabled={isSubmitting}
              />
            )}

            {transcribedText && (
              <p className="mt-3 rounded-xl bg-[#eef7fb] px-3 py-2 text-center text-base font-semibold text-[#2b6f95]">
                ✍️ J'ai lu : « {transcribedText} »
              </p>
            )}

            {feedback && (
              <p
                className={`mt-3 rounded-xl px-3 py-2 text-center text-base font-semibold ${
                  mascotMood === "cheer"
                    ? "bg-green-100 text-green-700"
                    : "bg-rose-100 text-rose-700"
                }`}
              >
                {feedback}
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
