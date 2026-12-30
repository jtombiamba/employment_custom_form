import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getPublicQuest, startPlaythrough } from "../../api/publicQuests";
import type { CompletionResult, PublicChallenge, PublicQuest } from "../../types/quests";
import { useQuestAudio } from "../../hooks/useQuestAudio";
import { extractApiError } from "../../utils/errors";
import { resolveMediaUrl } from "../../utils/runtimeConfig";
import { gradeAllowsDecimals } from "../../utils/grades";
import { remainingAttempts } from "../../utils/attemptLimit";
import { ChallengeInput } from "./ChallengeInput";
import { CompletionView } from "./CompletionView";
import { HUD, type ChallengeStatus } from "./HUD";
import { Mascot, type MascotMood } from "./Mascot";
import { StarBurst } from "./StarBurst";
import { usePlaythroughFlow } from "./usePlaythroughFlow";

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
  const [transcribedText, setTranscribedText] = useState<string | null>(null);
  const [completion, setCompletion] = useState<CompletionResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attemptCounts, setAttemptCounts] = useState<number[]>([]);

  const challenge: PublicChallenge | undefined = quest?.challenges[currentIndex];

  const incrementAttempt = useCallback(() => {
    setAttemptCounts((counts) => {
      const next = [...counts];
      next[currentIndex] = (next[currentIndex] ?? 0) + 1;
      return next;
    });
  }, [currentIndex]);

  const { isSubmitting, handleSubmit, handleRecognize, handleSkip } = usePlaythroughFlow({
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
  });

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
      // Fetch the quest and create the playthrough in parallel, then apply all
      // state in a single (batched) render. Otherwise the auto-read effect can
      // fire while the player is still in its loading state (playthroughId not
      // yet set) and the narration <audio> element is not mounted, so the
      // first question falls back to speech synthesis instead of the S3 audio.
      const [data, { playthrough_id }] = await Promise.all([
        getPublicQuest(pin),
        startPlaythrough(pin),
      ]);
      setQuest(data);
      setStatuses(data.challenges.map(() => "pending"));
      setAttemptCounts(data.challenges.map(() => 0));
      setTotalPoints(data.challenges.reduce((sum, c) => sum + c.points, 0));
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
  const hintAudioSrc = challenge?.hint_audio_url ? resolveMediaUrl(challenge.hint_audio_url) : null;
  const { audioRef, hintAudioRef, playNarration, playHint } = useQuestAudio({
    muted,
    audioSrc,
    hintAudioSrc,
    spokenText,
    hintText: challenge?.hint_text ?? "",
  });

  useEffect(() => {
    if (currentChallengeId && quest?.settings.auto_read_questions !== false) {
      playNarration();
    }
  }, [currentChallengeId, quest?.settings.auto_read_questions, playNarration]);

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
      {hintAudioSrc && (
        <audio ref={hintAudioRef} src={hintAudioSrc} preload="auto" data-testid="hint-audio" />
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
            {quest.child_name && (
              <p
                data-testid="player-greeting"
                className="mb-3 text-xl font-bold text-white drop-shadow"
              >
                Bonjour, {quest.child_name} !
              </p>
            )}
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
                    onClick={playHint}
                    aria-label="Indice"
                    className="rounded-full bg-[#FFD166] px-3 py-1.5 text-sm font-semibold text-gray-900 shadow hover:bg-amber-200"
                  >
                    💡 Indice
                  </button>
                )}
                <button
                  onClick={handleSkip}
                  disabled={isSubmitting}
                  aria-label="Passer"
                  className="rounded-full border border-gray-300 bg-white px-3 py-1.5 text-sm font-semibold text-gray-500 shadow hover:bg-gray-50 disabled:opacity-50"
                >
                  Passer →
                </button>
              </div>
            </div>

            {challenge.input_type === "dictee" ? (
              <div className="mb-4 rounded-2xl bg-[#FFD166] px-4 py-3 text-center shadow-sm">
                <p className="text-2xl font-bold text-gray-900">✏️ Dictée</p>
                <p className="mt-1 text-sm font-semibold text-gray-700">
                  Écoute, puis écris le mot sur l'ardoise. Appuie sur « 🔊 Rejouer » pour réécouter.
                </p>
              </div>
            ) : (
              <p className="mb-4 text-2xl font-bold leading-snug text-gray-900">
                {challenge.display_text}
              </p>
            )}

            <ChallengeInput
              challenge={challenge}
              selectedValue={selectedValue}
              numberValue={numberValue}
              isSubmitting={isSubmitting}
              remaining={remainingAttempts(attemptCounts[currentIndex] ?? 0)}
              onSelect={setSelectedValue}
              onNumberChange={setNumberValue}
              onSubmitAnswer={handleSubmit}
              onRecognize={handleRecognize}
              allowDecimal={gradeAllowsDecimals(quest.target_grade)}
            />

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
