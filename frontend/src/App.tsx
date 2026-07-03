import { useState } from "react";

interface AnalyzeResponse {
  video_base64: string;
  analysis: string;
}

export default function App() {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<string | null>(null);

  async function handleAnalyze() {
    if (!file) return;
    setLoading(true);
    setError(null);
    setVideoUrl(null);
    setAnalysis(null);

    try {
      const formData = new FormData();
      formData.append("video", file);

      const res = await fetch("/api/analyze", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const body = await res.json().catch(() => null);
        throw new Error(body?.detail ?? `Request failed (${res.status})`);
      }

      const data: AnalyzeResponse = await res.json();
      setVideoUrl(`data:video/mp4;base64,${data.video_base64}`);
      setAnalysis(data.analysis);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="page">
      <h1>Deadlift Mechanics</h1>
      <p className="subtitle">
        Upload a short deadlift clip (under 20s) to get a skeleton overlay and a form
        review.
      </p>

      <div className="upload-row">
        <input
          type="file"
          accept="video/*"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
        <button onClick={handleAnalyze} disabled={!file || loading}>
          {loading ? "Analyzing..." : "Analyze"}
        </button>
      </div>

      {error && <p className="error">{error}</p>}

      {videoUrl && (
        <section className="result">
          <video src={videoUrl} controls />
          {analysis && (
            <div className="analysis">
              <h2>Form review</h2>
              <p>{analysis}</p>
            </div>
          )}
        </section>
      )}
    </main>
  );
}
