import { useState } from "react";

import {
  completePlaythrough,
  skipChallenge,
  submitAttempt,
  submitHandwritingAttempt,
} from "../../api/publicQuests";
import type { AttemptResult, CompletionResult, PublicChallenge } from "../../types/quests";
import { extractApiError } from "../../utils/errors";
import type { ChallengeStatus } from "./HUD";
import type { MascotMood } from "./Mascot";

interface PlaythroughFlowDeps {
  playthroughId: string | null;
  challenge: PublicChallenge | undefined;
  statuses: ChallengeStatus[];
  currentIndex: number;
  setScore: (score: number) => void;
  setStatuses: (statuses: ChallengeStatus[]) => void;
  setFeedback: (feedback: string | null) => void;
  setTranscribedText: (text: string | null) => void;
  setMascotMood: (mood: MascotMood) => void;
  setCompletion: (completion: CompletionResult) => void;
  setError: (error: string) => void;
  setSelectedValue: (value: string | null) => void;
  setNumberValue: (value: string) => void;
  setCurrentIndex: (updater: (index: number) => number) => void;
  incrementAttempt: () => void;
}

export function usePlaythroughFlow(deps: PlaythroughFlowDeps) {
  const {
    playthroughId,
    challenge,
    statuses,
    currentIndex,
    setScore,
    setStatuses,
    setFeedback,
    setTranscribedText,
    setMascotMood,
    setCompletion,
    setError,
    setSelectedValue,
    setNumberValue,
    setCurrentIndex,
    incrementAttempt,
  } = deps;

  const [isSubmitting, setIsSubmitting] = useState(false);

  const advance = (nextStatuses: ChallengeStatus[], delayMs: number) => {
    const isLast = nextStatuses.every((s) => s !== "pending");
    setTimeout(() => {
      if (isLast) {
        completePlaythrough(playthroughId!)
          .then((done) => setCompletion(done))
          .catch((err) => setError(extractApiError(err).message));
      } else {
        setSelectedValue(null);
        setNumberValue("");
        setTranscribedText(null);
        setFeedback(null);
        setMascotMood("idle");
        setCurrentIndex((i) => i + 1);
      }
    }, delayMs);
  };

  const processResult = async (result: AttemptResult) => {
    const finished = result.is_correct || result.skipped || result.auto_failed;
    setScore(result.score);
    setFeedback(
      result.skipped && result.correct_answer
        ? `Question passée. Réponse : ${result.correct_answer}`
        : result.feedback,
    );
    setTranscribedText(result.transcribed_text);

    const nextStatuses = [...statuses];
    nextStatuses[currentIndex] =
      result.skipped || result.auto_failed ? "skipped" : result.is_correct ? "correct" : "retry";
    setStatuses(nextStatuses);

    if (finished) {
      setMascotMood(result.skipped || result.auto_failed ? "idle" : "cheer");
      advance(nextStatuses, result.skipped || result.auto_failed ? 2000 : 3000);
    } else {
      setMascotMood("idle");
      setSelectedValue(null);
      setNumberValue("");
      incrementAttempt();
    }
  };

  const runAttempt = async (mood: MascotMood, action: () => Promise<AttemptResult>) => {
    if (!playthroughId || !challenge) return;
    setIsSubmitting(true);
    setMascotMood(mood);
    try {
      await processResult(await action());
    } catch (err) {
      const apiError = extractApiError(err);
      setFeedback(
        apiError.code === "AI_UNAVAILABLE"
          ? "Le service d'IA est indisponible. Tu peux passer cette question."
          : apiError.message,
      );
      setMascotMood("idle");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSubmit = (answer: string) =>
    runAttempt("thinking", () => submitAttempt(playthroughId!, challenge!.id, answer));

  const handleRecognize = (imageBlob: Blob) =>
    runAttempt("thinking", () =>
      submitHandwritingAttempt(playthroughId!, challenge!.id, imageBlob),
    );

  const handleSkip = () => runAttempt("idle", () => skipChallenge(playthroughId!, challenge!.id));

  return { isSubmitting, handleSubmit, handleRecognize, handleSkip };
}
