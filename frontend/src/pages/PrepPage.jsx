import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { Banner, Field, LoadError, Loading } from "../components/ui";

const EXAMS = ["IELTS", "TOEFL"];

export function PrepPage() {
  const { user } = useAuth();
  const isAdmin = Boolean(user?.roles?.includes("Admin"));
  const [languages, setLanguages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [languageId, setLanguageId] = useState("");
  const [examType, setExamType] = useState("IELTS");
  const [documents, setDocuments] = useState([]);
  const [docsError, setDocsError] = useState("");
  const [title, setTitle] = useState("");
  const [sourceTitle, setSourceTitle] = useState("");
  const [text, setText] = useState("");
  const [uploadError, setUploadError] = useState("");
  const [uploadFields, setUploadFields] = useState({});
  const [uploadNote, setUploadNote] = useState("");
  const [uploading, setUploading] = useState(false);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [askError, setAskError] = useState("");
  const [messages, setMessages] = useState([]);

  useEffect(() => {
    document.title = "Exam prep · Lumen";
    let active = true;
    api
      .get("/api/languages")
      .then((response) => {
        if (!active) return;
        const rows = response.data.languages || [];
        setLanguages(rows);
        const first = rows.find((language) => isAdmin || language.enrolled);
        if (first) setLanguageId(first.id);
        setLoading(false);
      })
      .catch((error) => {
        if (!active) return;
        setLoadError(error.message);
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [isAdmin]);

  useEffect(() => {
    if (!languageId) return undefined;
    let active = true;
    api
      .get("/api/prep/documents", { params: { languageId, examType } })
      .then((response) => {
        if (active) {
          setDocuments(response.data.documents || []);
          setDocsError("");
        }
      })
      .catch((error) => {
        if (active) setDocsError(error.message);
      });
    return () => {
      active = false;
    };
  }, [languageId, examType, uploadNote]);

  async function onFile(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    if (file.size > 12000) {
      setUploadError("Choose a text file of 12,000 characters or less.");
      return;
    }
    const contents = await file.text();
    setText(contents.slice(0, 12000));
    setUploadError("");
  }

  async function upload(event) {
    event.preventDefault();
    setUploading(true);
    setUploadError("");
    setUploadFields({});
    setUploadNote("");
    try {
      const response = await api.post("/api/prep/documents", {
        languageId,
        examType,
        title,
        sourceTitle,
        text,
      });
      const saved = response.data.document;
      setUploadNote(`Saved ${saved.chunkCount} sections from ${saved.title}.`);
      setTitle("");
      setSourceTitle("");
      setText("");
    } catch (error) {
      setUploadError(error.message);
      setUploadFields(error.fields || {});
    } finally {
      setUploading(false);
    }
  }

  async function ask(event) {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) return;
    setAsking(true);
    setAskError("");
    setMessages((current) => [...current, { role: "user", text: trimmed }]);
    setQuestion("");
    try {
      const response = await api.post("/api/prep/ask", {
        languageId,
        examType,
        question: trimmed,
      });
      setMessages((current) => [
        ...current,
        {
          role: "studio",
          text: response.data.answer,
          citations: response.data.citations || [],
          preview: response.data.preview,
        },
      ]);
    } catch (error) {
      setAskError(error.message);
    } finally {
      setAsking(false);
    }
  }

  if (loading) return <Loading label="Opening exam prep" />;
  if (loadError) return <LoadError message={loadError} onRetry={() => window.location.reload()} />;

  const choices = languages.filter((language) => isAdmin || language.enrolled);
  const selected = choices.find((language) => language.id === languageId);

  return (
    <section>
      <p className="eyebrow">Exam prep</p>
      <h1>IELTS and TOEFL</h1>
      <p className="lede">
        This desk is separate from your courses. Questions stay inside material an admin has uploaded for the exam you pick.
      </p>

      {choices.length === 0 ? (
        <div className="empty">
          <h2>Enroll to use exam prep</h2>
          <p>Prep search follows the languages you study.</p>
          <Link className="btn btn-primary" to="/languages">
            Browse courses
          </Link>
        </div>
      ) : (
        <>
          <div className="prep-choice">
            <div className="prep-choice-row">
              <label className="prep-choice-item" htmlFor="prep-language">
                <span>Language</span>
                <select id="prep-language" value={languageId} onChange={(event) => setLanguageId(event.target.value)}>
                  {choices.map((language) => (
                    <option key={language.id} value={language.id}>
                      {language.name}
                    </option>
                  ))}
                </select>
              </label>
              <div className="prep-choice-item">
                <span id="prep-exam-label">Exam</span>
                <div className="exam-toggle" role="group" aria-labelledby="prep-exam-label">
                  {EXAMS.map((exam) => (
                    <button
                      key={exam}
                      type="button"
                      className={exam === examType ? "btn exam-choice is-selected" : "btn exam-choice"}
                      aria-pressed={exam === examType}
                      onClick={() => setExamType(exam)}
                    >
                      {exam}
                    </button>
                  ))}
                </div>
              </div>
            </div>
            <p className="hint">
              Showing {selected?.name || "your language"} · {examType}. Questions use only passages uploaded for this pair.
            </p>
          </div>

          {isAdmin ? (
            <form className="card" onSubmit={upload} style={{ marginTop: 16 }}>
              <h2>Upload prep material</h2>
              <p className="muted">Admins only. A .txt file or pasted passage is stored for {selected?.name || "this language"}.</p>
              {uploadError ? <Banner>{uploadError}</Banner> : null}
              {uploadNote ? <Banner kind="good">{uploadNote}</Banner> : null}
              <Field id="prep-title" label="Title" error={uploadFields.title}>
                <input id="prep-title" value={title} maxLength={200} onChange={(event) => setTitle(event.target.value)} />
              </Field>
              <Field id="prep-source" label="Source title" error={uploadFields.sourceTitle}>
                <input
                  id="prep-source"
                  value={sourceTitle}
                  maxLength={200}
                  onChange={(event) => setSourceTitle(event.target.value)}
                />
              </Field>
              <Field id="prep-text" label="Passage" error={uploadFields.text}>
                <textarea id="prep-text" className="notes" value={text} maxLength={12000} onChange={(event) => setText(event.target.value)} />
              </Field>
              <div className="actions">
                <label className="btn btn-ghost">
                  Choose text file
                  <input className="sr-only" type="file" accept=".txt,.md,text/plain" onChange={onFile} />
                </label>
                <button className="btn btn-primary" type="submit" disabled={uploading}>
                  {uploading ? "Saving" : "Save material"}
                </button>
              </div>
            </form>
          ) : null}

          <article className="card" style={{ marginTop: 16 }}>
            <h2>Material on file</h2>
            {docsError ? <Banner>{docsError}</Banner> : null}
            {documents.length === 0 ? (
              <p className="muted">
                No {examType} material is on file for {selected?.name || "this language"} yet.
              </p>
            ) : (
              <ul className="skill-list">
                {documents.map((document) => (
                  <li key={document.id}>
                    <span>
                      {document.title}
                      <small className="muted"> · {document.sourceTitle}</small>
                    </span>
                    <strong>
                      v{document.version} · {document.chunkCount} sections
                    </strong>
                  </li>
                ))}
              </ul>
            )}
          </article>

          <form className="card" onSubmit={ask} style={{ marginTop: 16 }}>
            <h2>Ask the prep desk</h2>
            <div className="chat-log" aria-live="polite">
              {messages.length === 0 ? (
                <p className="muted">Ask about a passage that has been uploaded. Answers stay inside that material.</p>
              ) : (
                messages.map((message, index) => (
                  <article key={`${message.role}-${index}`} className={`chat-bubble ${message.role === "user" ? "user" : ""}`}>
                    <p>{message.text}</p>
                    {message.citations?.length ? (
                      <div className="citation">
                        {message.citations.map((citation) => (
                          <p key={citation.chunkId}>
                            From {citation.documentTitle}: {citation.excerpt}
                          </p>
                        ))}
                      </div>
                    ) : null}
                    {message.preview ? (
                      <p className="hint">Preview answer from the local stand-in. A live model is not connected.</p>
                    ) : null}
                  </article>
                ))
              )}
            </div>
            {askError ? <Banner>{askError}</Banner> : null}
            <Field id="prep-question" label="Question">
              <textarea
                id="prep-question"
                className="notes"
                value={question}
                maxLength={500}
                onChange={(event) => setQuestion(event.target.value)}
              />
            </Field>
            <button className="btn btn-primary" type="submit" disabled={asking || !question.trim()}>
              {asking ? "Looking it up" : "Ask"}
            </button>
          </form>
        </>
      )}
    </section>
  );
}
