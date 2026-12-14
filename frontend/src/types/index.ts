export type Mode = 'rule' | 'llm' | 'hybrid' | 'local_model';
export type Style = 'academic' | 'professional' | 'casual' | 'conversational' | 'technical' | 'neutral';

export type DetectionLabel = 'strong_ai' | 'mixed' | 'weak_ai' | 'human_like';
export type Classification =
  | 'strong_ai_signals'
  | 'mixed_signals'
  | 'weak_ai_signals'
  | 'mostly_human_like';

export interface HumanizeOptions {
  intensity: number;
  style: Style;
  mode: Mode;
  preserve_meaning: boolean;
  preserve_formatting: boolean;
  enable_synonyms: boolean;
  enable_phrase_rewrite: boolean;
  enable_ai_tell_scrubber: boolean;
  enable_contraction: boolean;
  enable_discourse_rotate: boolean;
  enable_sentence_variation: boolean;
  enable_ngram_audit: boolean;
  protected_terms: string[];
  seed?: number | null;
}

export interface HumanizeResponse {
  success: boolean;
  original_text: string;
  humanized_text: string;
  mode_used: string;
  word_count_original: number;
  word_count_humanized: number;
  modifications_count: number;
  applied_stages: string[];
  telemetry: Record<string, unknown>;
  warnings: string[];
}

export interface PatternMatch {
  pattern: string;
  count: number;
  examples: string[];
}

export interface SentenceAnalysis {
  index: number;
  text: string;
  ai_likelihood: number;
  label: DetectionLabel;
  signals: string[];
  start: number;
  end: number;
  paragraph_index: number;
  word_count: number;
  explanation: string;
}

export interface ParagraphAnalysis {
  index: number;
  text: string;
  start: number;
  end: number;
  ai_likelihood: number;
  label: DetectionLabel;
  signals: string[];
  sentence_count: number;
  word_count: number;
  explanation: string;
}

export interface RepeatedPhrase {
  phrase: string;
  count: number;
}

export interface TransitionCount {
  transition: string;
  count: number;
}

export interface OpenerCount {
  word: string;
  count: number;
}

export interface TechnicalAnalysis {
  total_word_count: number;
  unique_word_count: number;
  vocabulary_diversity_percent: number | null;
  mean_sentence_length_words: number;
  sentence_length_stdev_words: number;
  sentence_length_cv: number;
  min_sentence_length_words: number;
  max_sentence_length_words: number;
  mean_paragraph_length_words: number;
  repeated_phrases: RepeatedPhrase[];
  repeated_transitions: TransitionCount[];
  repeated_sentence_openers: OpenerCount[];
  em_dash_count: number;
  double_hyphen_count: number;
  exclamation_count: number;
  question_count: number;
  comma_count: number;
}

export interface DetectionResponse {
  success: boolean;
  source_text: string;
  analyzed_at: string;
  ai_likelihood: number;
  human_likelihood: number;
  mixed_likelihood: number;
  classification: Classification;
  confidence_note: string;
  word_count: number;
  char_count: number;
  sentence_count: number;
  paragraph_count: number;
  signals: PatternMatch[];
  suggestions: string[];
  sentence_analysis: SentenceAnalysis[];
  paragraph_analysis: ParagraphAnalysis[];
  sentence_label_distribution: Record<string, number>;
  sentence_label_percentages: Record<string, number>;
  technical_analysis: Partial<TechnicalAnalysis>;
  highlighted_segments: string[];
  limitations: string[];
  summary: string;
}

export interface ReportPayload {
  title: string;
  filename: string;
  text: string;
  detection: DetectionResponse;
  report_id?: string;
  analyzed_at?: string;
}

export interface ExtractResponse {
  filename: string;
  file_type: string;
  char_count: number;
  word_count: number;
  page_count?: number | null;
  text: string;
  warnings: string[];
}

export interface HistoryItem {
  id: string;
  created_at: string;
  operation_type: string;
  filename?: string | null;
  mode?: string | null;
  style?: string | null;
  word_count: number;
  status: string;
  summary?: string | null;
  metadata: Record<string, unknown>;
}
