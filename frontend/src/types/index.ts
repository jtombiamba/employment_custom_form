export interface Choice {
  id: string;
  order_index: number;
  label: string;
  value: string;
}

export type QuestionType =
  "integer" | "decimal" | "single_choice" | "multiple_choice" | "short_text" | "long_text";

export interface Question {
  id: string;
  form_version_id: string;
  order_index: number;
  question_type: QuestionType;
  title: string;
  label: string;
  is_required: boolean;
  extra_config: Record<string, unknown>;
  choices?: Choice[];
}

export interface FormVersion {
  id: string;
  form_id: string;
  version_number: number;
  schema_snapshot: Record<string, unknown> | null;
  status: "draft" | "validated" | "published";
  created_at: string;
  validated_at: string | null;
}

export interface Form {
  id: string;
  owner_id: string;
  title: string;
  description: string;
  created_at: string;
  updated_at: string;
  is_archived: boolean;
}

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  created_at: string;
}

export interface FormListItem {
  id: string;
  title: string;
  description: string;
  versions_count: number;
  created_at: string;
  updated_at: string;
  is_archived: boolean;
}
