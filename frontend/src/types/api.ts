/**
 * Types mirroring the FastAPI backend responses.
 * Source of truth: api/routes/*.py and schemas/*.py.
 */

export type Uuid = string;

export type Difficulty = "beginner" | "intermediate" | "advanced";

export type InterviewStatusValue = "created" | "in_progress" | "completed" | "cancelled";

export type QuestionKind = "main" | "followup";

// ---------------------------------------------------------------
// Auth
// ---------------------------------------------------------------

export interface AuthUser {
  user_id: Uuid;
  email: string;
  name: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_at: number;
  user: AuthUser;
}

export interface AuthStatus {
  registration_open: boolean;
  has_users: boolean;
}

// ---------------------------------------------------------------
// System
// ---------------------------------------------------------------

export interface SystemInfo {
  name: string;
  version: string;
  knowledge_base: { questions: number; categories: number; category_names: string[] };
  interviews_completed: number;
  speech_to_text_model: string;
  text_to_speech_enabled: boolean;
  dynamic_followups: boolean;
  evaluation_weights: Record<string, number>;
  main_weight: number;
  followup_weight: number;
  learning_weeks: number;
  limits: {
    document_extensions: string[];
    max_document_mb: number;
    audio_extensions: string[];
    max_audio_mb: number;
    max_answer_characters: number;
  };
  interview_defaults: {
    duration_minutes: number;
    total_questions: number;
    max_followups: number;
    language: string;
  };
  interview_languages: string[];
  voice: {
    vad_threshold: number;
    silence_seconds: number;
    min_speech_seconds: number;
    max_record_seconds: number;
    default_tts_rate: number;
  };
}

export interface HealthStatus {
  status: string;
  version: string;
  llm_model: string;
  llm_configured: boolean;
  database: string;
}

export interface TtsVoice {
  voice_id: string;
  name: string;
  languages: string[];
  gender: string | null;
  age: string | null;
  is_default: boolean;
}

// ---------------------------------------------------------------
// Candidates
// ---------------------------------------------------------------

export interface CandidateSummary {
  session_id: Uuid;
  candidate_name: string | null;
  candidate_title: string | null;
  job_title: string | null;
  company: string | null;
  experience_years: number | null;
  technical_skills: string[];
  required_skill_coverage: number | null;
  status: string;
  resume_file_name: string | null;
  jd_file_name: string | null;
  created_at: string | null;
  interview_plans: Uuid[];
}

export interface WorkExperience {
  company: string | null;
  job_title: string | null;
  duration: string | null;
  responsibilities: string[];
}

export interface Project {
  name: string;
  description: string | null;
  technologies: string[];
}

export interface Education {
  degree: string | null;
  institution: string | null;
  graduation_year: number | null;
}

export interface CandidateProfile {
  name: string | null;
  job_title: string | null;
  experience_years: number | null;
  professional_summary: string | null;
  technical_skills: string[];
  work_experience: WorkExperience[];
  projects: Project[];
  education: Education[];
  certifications: string[];
}

export interface JobRequirements {
  job_title: string | null;
  company: string | null;
  location: string | null;
  minimum_experience_years: number | null;
  maximum_experience_years: number | null;
  job_summary: string | null;
  required_skills: string[];
  preferred_skills: string[];
  responsibilities: string[];
  qualifications: string[];
}

export interface SkillMatch {
  matched_required_skills: string[];
  unlisted_required_skills: string[];
  matched_preferred_skills: string[];
  unlisted_preferred_skills: string[];
  required_skill_coverage: number | null;
  interview_focus_areas: string[];
}

export interface CandidateDetail {
  session_id: Uuid;
  metadata: Record<string, unknown> | null;
  candidate_profile: CandidateProfile;
  job_requirements: JobRequirements;
  skill_match: SkillMatch | null;
  interview_plans: Uuid[];
}

export interface UploadResult {
  session_id: Uuid;
  candidate_name: string | null;
  job_title: string | null;
  resume_chunks: number;
  jd_chunks: number;
  status: string;
  processing_seconds: number;
  candidate: CandidateSummary;
}

// ---------------------------------------------------------------
// Interview plans
// ---------------------------------------------------------------

export interface InterviewSettings {
  difficulty: Difficulty;
  duration_minutes: number;
  total_questions: number;
  max_followups: number;
  language: string;
}

export interface PlanRequest extends InterviewSettings {
  session_id: Uuid;
}

export interface PlanQuestion {
  question_id: string;
  sequence: number;
  question_type: string;
  difficulty: Difficulty;
  topic: string;
  question: string;
  estimated_minutes: number;
  max_followups: number;
}

export interface InterviewStrategy {
  interview_title: string;
  interview_objective: string;
  topics: { topic: string; priority: "high" | "medium" | "low"; reason: string }[];
  focus_areas: string[];
}

export interface InterviewPlan {
  interview_id: Uuid;
  session_id: Uuid;
  candidate_name: string | null;
  job_title: string | null;
  settings: InterviewSettings;
  strategy: InterviewStrategy;
  questions: PlanQuestion[];
  source_count: number;
  created_at: string;
  processing_seconds?: number;
}

export interface PlanListItem {
  interview_id: Uuid;
  job_title: string | null;
  difficulty: Difficulty;
  total_questions: number;
  duration_minutes: number;
  max_followups: number;
  language: string;
  created_at: string;
}

// ---------------------------------------------------------------
// Live interview
// ---------------------------------------------------------------

export interface PublicQuestion {
  question_id: string;
  sequence: number;
  question: string;
  question_kind: QuestionKind;
  followup_number: number;
  estimated_minutes: number;
}

export interface InterviewProgress {
  execution_id: Uuid;
  interview_id: Uuid;
  total_questions: number;
  answered_questions: number;
  skipped_questions: number;
  remaining_questions: number;
  progress_percentage: number;
  status: InterviewStatusValue;
}

export interface InterviewStatus {
  execution_id: Uuid;
  interview_id: Uuid;
  session_id: Uuid;
  status: InterviewStatusValue;
  current_question: PublicQuestion | null;
  progress: InterviewProgress | null;
  total_followups: number;
  answered_followups?: number;
  skipped_followups?: number;
  candidate_name?: string | null;
  job_title?: string | null;
  difficulty?: Difficulty;
  duration_minutes?: number;
  language?: string;
  started_at: string | null;
  completed_at: string | null;
  resumable: boolean;
}

export type AnswerAction = "answer" | "skip" | "cancel";

export interface AnswerRequest {
  execution_id: Uuid;
  question_id: string;
  action: AnswerAction;
  answer: string;
  voice_turn_id?: string | null;
}

export interface VoiceAnswerResult {
  execution_id: Uuid;
  question_id: string;
  turn_id: string;
  transcript: string;
  transcription: {
    language: string;
    language_probability: number | null;
    duration_seconds: number;
    processing_seconds: number;
    model: string;
  };
  submitted: boolean;
  interview: InterviewStatus | null;
}

export interface TranscriptEntry {
  answer_id: string;
  question_id: string;
  main_question_id: string;
  sequence: number;
  question_kind: QuestionKind;
  followup_number: number;
  question: string;
  answer: string;
  status: "answered" | "skipped";
  recorded_at: string;
}

export interface InterviewTranscript {
  execution_id: Uuid;
  status: InterviewStatusValue;
  answers: TranscriptEntry[];
}

export interface InterviewHistoryItem {
  execution_id: Uuid;
  interview_id: Uuid;
  session_id: Uuid;
  candidate_name: string | null;
  job_title: string | null;
  difficulty: Difficulty | null;
  total_questions: number | null;
  duration_minutes: number | null;
  status: InterviewStatusValue;
  progress: number;
  answered: number;
  followups: number;
  started_at: string | null;
  completed_at: string | null;
  updated_at: string | null;
  evaluation: {
    evaluation_id: Uuid;
    overall_score: number | null;
    status: EvaluationStatus;
    created_at: string;
  } | null;
  report_id: Uuid | null;
}

// ---------------------------------------------------------------
// Evaluations
// ---------------------------------------------------------------

export type EvaluationStatus = "completed" | "partial" | "unavailable";

export interface EvaluationMetrics {
  technical_correctness: number;
  relevance: number;
  completeness: number;
  clarity: number;
  practical_understanding: number | null;
}

export interface AnswerEvaluation {
  evaluation_id: Uuid;
  answer_id: Uuid;
  question_id: string;
  main_question_id: string;
  sequence: number;
  question_kind: QuestionKind;
  followup_number: number;
  topic: string;
  question: string;
  status: "evaluated" | "skipped" | "failed";
  metrics: EvaluationMetrics | null;
  weighted_score: number | null;
  strengths: string[];
  missing_concepts: string[];
  incorrect_concepts: string[];
  improvement_suggestions: string[];
  feedback: string;
  reference_used: boolean;
  reference_question_id: string | null;
  error: string | null;
  evaluated_at: string;
}

export interface QuestionGroupEvaluation {
  main_question_id: string;
  sequence: number;
  topic: string;
  main_score: number | null;
  followup_average: number | null;
  group_score: number | null;
  evaluated_followups: number;
  skipped_followups: number;
  failed_followups: number;
}

export interface SkillEvaluation {
  skill: string;
  total_questions: number;
  scored_questions: number;
  average_score: number | null;
}

export interface VoiceStatistics {
  total_turn_records: number;
  submitted_turns: number;
  voice_answers: number;
  text_answers: number;
  total_audio_seconds: number;
  average_tts_seconds: number;
  average_stt_seconds: number;
  average_agent_seconds: number;
  average_turn_seconds: number;
  unconfirmed_submissions: number;
}

export interface InterviewEvaluation {
  evaluation_id: Uuid;
  execution_id: Uuid;
  interview_id: Uuid;
  session_id: Uuid;
  overall_score: number | null;
  total_main_questions: number;
  scored_main_questions: number;
  evaluation_coverage: number;
  evaluated_answers: number;
  skipped_answers: number;
  failed_answers: number;
  status: EvaluationStatus;
  answer_evaluations: AnswerEvaluation[];
  question_groups: QuestionGroupEvaluation[];
  skill_evaluations: SkillEvaluation[];
  strengths: string[];
  improvement_areas: string[];
  scoring_weights: Record<string, number>;
  main_weight: number;
  followup_weight: number;
  created_at: string;
  voice_statistics?: VoiceStatistics | null;
}

export interface EvaluationSummary {
  evaluation_id: Uuid;
  execution_id: Uuid;
  interview_id: Uuid;
  session_id: Uuid;
  overall_score: number | null;
  status: EvaluationStatus;
  evaluation_coverage: number;
  scored_main_questions: number;
  total_main_questions: number;
  created_at: string;
}

// ---------------------------------------------------------------
// Reports
// ---------------------------------------------------------------

export interface EvidenceFeedback {
  title: string;
  description: string;
  evidence_answer_ids: string[];
}

export interface LearningWeek {
  week: number;
  focus_area: string;
  topics: string[];
  practical_tasks: string[];
  expected_outcome: string;
}

export interface PersonalizedFeedback {
  executive_summary: string;
  strengths: EvidenceFeedback[];
  improvement_areas: EvidenceFeedback[];
  learning_roadmap: LearningWeek[];
  final_recommendations: string[];
}

export interface QuestionFeedback {
  answer_id: string;
  question_id: string;
  main_question_id: string;
  sequence: number;
  question_kind: QuestionKind;
  topic: string;
  question: string;
  candidate_answer: string | null;
  status: string;
  score: number | null;
  metrics: Partial<EvaluationMetrics>;
  strengths: string[];
  missing_concepts: string[];
  incorrect_concepts: string[];
  improvement_suggestions: string[];
  feedback: string;
  reference_used: boolean;
}

export interface InterviewReport {
  report_id: Uuid;
  evaluation_id: Uuid;
  execution_id: Uuid;
  interview_id: Uuid;
  session_id: Uuid;
  candidate_name: string;
  job_title: string;
  experience_years: number | null;
  difficulty: Difficulty;
  overall_score: number | null;
  evaluation_status: EvaluationStatus;
  evaluation_coverage: number;
  total_main_questions: number;
  scored_main_questions: number;
  evaluated_answers: number;
  skipped_answers: number;
  failed_answers: number;
  answered_followups: number;
  skill_scores: SkillEvaluation[];
  question_groups: QuestionGroupEvaluation[];
  question_feedback: QuestionFeedback[];
  required_skills: string[];
  listed_candidate_skills: string[];
  missing_concepts: string[];
  incorrect_concepts: string[];
  evaluation_strengths: string[];
  evaluation_improvements: string[];
  scoring_weights: Record<string, number>;
  main_weight: number;
  followup_weight: number;
  voice_statistics: VoiceStatistics | null;
  personalized_feedback: PersonalizedFeedback;
  feedback_source: "openai" | "rule_based";
  created_at: string;
  disclaimer: string;
}

export interface ReportRecord {
  report_id: Uuid;
  evaluation_id: Uuid;
  execution_id: Uuid;
  interview_id: Uuid;
  session_id: Uuid;
  candidate_name: string;
  job_title: string;
  overall_score: number | null;
  feedback_source: "openai" | "rule_based";
  evaluation_status: EvaluationStatus;
  created_at: string;
}

export interface ReportGenerateResult {
  report_id: Uuid;
  evaluation_id: Uuid;
  execution_id: Uuid;
  feedback_source: "openai" | "rule_based";
  report: InterviewReport;
  processing_seconds: number;
}

// ---------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------

export interface ScorePoint {
  execution_id: Uuid;
  evaluation_id: Uuid;
  score: number;
  job_title: string | null;
  candidate_name: string | null;
  difficulty: Difficulty | null;
  date: string;
}

export interface DashboardData {
  totals: {
    candidates: number;
    interviews: number;
    completed: number;
    in_progress: number;
    cancelled: number;
    evaluated: number;
    reports: number;
  };
  average_score: number | null;
  best_performance: ScorePoint | null;
  score_trend: ScorePoint[];
  skill_performance: { skill: string; average_score: number; samples: number }[];
  metric_averages: Record<keyof EvaluationMetrics, number | null>;
  activity: { date: string; interviews: number }[];
  recent_interviews: InterviewHistoryItem[];
  resumable_interviews: InterviewHistoryItem[];
  recent_reports: ReportRecord[];
}
