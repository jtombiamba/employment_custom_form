import { DndContext, closestCenter, type DragEndEvent } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import type { Challenge } from "../../types/quests";
import { ChallengeCard } from "./ChallengeCard";

interface ChallengeListProps {
  challenges: Challenge[];
  selectedChallengeId: string | null;
  isEditable: boolean;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  onDragEnd: (event: DragEndEvent) => void;
}

export function ChallengeList({
  challenges,
  selectedChallengeId,
  isEditable,
  onSelect,
  onDelete,
  onDragEnd,
}: ChallengeListProps) {
  if (challenges.length === 0) {
    return (
      <div className="rounded-2xl border-2 border-dashed border-amber-200 p-12 text-center text-gray-500">
        <p>Aucun défi pour le moment.</p>
        <p className="mt-1 text-sm">Ajoutez un défi ci-dessus pour commencer.</p>
      </div>
    );
  }

  return (
    <DndContext collisionDetection={closestCenter} onDragEnd={onDragEnd}>
      <SortableContext
        items={challenges.map((c) => c.id)}
        strategy={verticalListSortingStrategy}
        disabled={!isEditable}
      >
        <ul className="space-y-3">
          {challenges.map((challenge) => (
            <ChallengeCard
              key={challenge.id}
              challenge={challenge}
              isSelected={challenge.id === selectedChallengeId}
              isEditable={isEditable}
              onSelect={onSelect}
              onDelete={onDelete}
            />
          ))}
        </ul>
      </SortableContext>
    </DndContext>
  );
}
