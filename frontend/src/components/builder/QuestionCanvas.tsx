import { DndContext, closestCenter, DragEndEvent } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import type { Question } from "../../types";
import { QuestionCard } from "./QuestionCard";

interface QuestionCanvasProps {
  questions: Question[];
  selectedQuestionId: string | null;
  isEditable: boolean;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  onDuplicate: (id: string) => void;
  onDragEnd: (event: DragEndEvent) => void;
}

export function QuestionCanvas({
  questions,
  selectedQuestionId,
  isEditable,
  onSelect,
  onDelete,
  onDuplicate,
  onDragEnd,
}: QuestionCanvasProps) {
  return (
    <DndContext collisionDetection={closestCenter} onDragEnd={onDragEnd}>
      <SortableContext
        items={questions.map((q) => q.id)}
        strategy={verticalListSortingStrategy}
        disabled={!isEditable}
      >
        <div className="space-y-3">
          {questions.length === 0 ? (
            <div className="rounded-lg border-2 border-dashed border-gray-300 p-12 text-center text-gray-500">
              <p>No questions yet.</p>
              <p className="mt-1 text-sm">Click a question type above to add one.</p>
            </div>
          ) : (
            questions.map((question) => (
              <QuestionCard
                key={question.id}
                question={question}
                isSelected={question.id === selectedQuestionId}
                isEditable={isEditable}
                onSelect={onSelect}
                onDelete={onDelete}
                onDuplicate={onDuplicate}
              />
            ))
          )}
        </div>
      </SortableContext>
    </DndContext>
  );
}
