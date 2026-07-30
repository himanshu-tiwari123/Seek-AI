const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export type JobStatus = "queued" | "processing" | "ready" | "failed";
export type JobStage =
  | "queued"
  | "extracting_audio"
  | "transcribing"
  | "chunking"
  | "embedding"
  | "indexing"
  | "ready"
  | "failed";

export interface Job {
  id: string;
  video_id: string;
  status: JobStatus;
  stage: JobStage;
  progress_pct: number;
  queue_position: number | null;
  message: string | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface Video {
  id: string;
  original_filename: string;
  content_type: string | null;
  size_bytes: number;
  duration_seconds: number | null;
  created_at: string;
}

export interface VideoWithJob extends Video {
  job: Job | null;
}

export interface SearchHit {
  score: number;
  video_id: string | null;
  chunk_index: number | null;
  start_time: number | null;
  end_time: number | null;
  text: string | null;
}

export interface SearchResponse {
  query: string;
  count: number;
  results: SearchHit[];
}

export interface UploadResponse {
  video: Video;
  job: Job;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? JSON.stringify(body);
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === "string" ? detail : "Request failed");
  }
  return res.json() as Promise<T>;
}

export function mediaUrl(videoId: string): string {
  return `${API_BASE}/api/videos/${videoId}/media`;
}

export function uploadFile(file: File): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  return request<UploadResponse>("/api/upload", { method: "POST", body: form });
}

export function getJob(jobId: string): Promise<Job> {
  return request<Job>(`/api/jobs/${jobId}`);
}

export function listLibrary(): Promise<VideoWithJob[]> {
  return request<VideoWithJob[]>("/api/videos/library");
}

export function searchVideos(q: string, videoId?: string): Promise<SearchResponse> {
  const params = new URLSearchParams({ q, limit: "8" });
  if (videoId) params.set("video_id", videoId);
  return request<SearchResponse>(`/api/search?${params}`);
}
