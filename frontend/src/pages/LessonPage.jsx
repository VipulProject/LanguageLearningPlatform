import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import api from "../api/client";
import { useGet } from "../api/useGet";
import { MediaPlayer } from "../components/MediaPlayer";
import { BackLink, Banner, LoadError, Loading } from "../components/ui";
import { clock, difficultyLabel, percent } from "../format";

const TABS = [
  { id: "content", label: "Content" },
  { id: "practice", label: "Practice" },
  { id: "notes", label: "Notes" },
];

export function LessonPage() {
  const { lessonId } = useParams();
  const [params, setParams] = useSearchParams();
  const lessonState = useGet(lessonId ? `/api/lessons/${lessonId}` : null);
  const questionState = useGet(lessonId ? `/api/lessons/${lessonId}/questions` : null);
  const playerRef = useRef(null);
  const [time, setTime] = useState(0);
  const [answers, setAnswers] = useState({});
  const [feedback, setFeedback] = useState({});
  const [ready, setReady] = useState(false);
  const [completed, setCompleted] = useState(false);
  const [message, setMessage] = useState("");
  const [busyId, setBusyId] = useState("");
  const [completing, setCompleting] = useState(false);
  const [mediaError, setMediaError] = useState("");
  const [index, setIndex] = useState(0);
  const [notes, setNotes] = useState("");

  const lesson = lessonState.data;
  const questions = questionState.data?.questions || [];
  const tab = TABS.some((item) => item.id === params.get("tab")) ? params.get("tab") : "content";
  const activeCue = useMemo(() => {
    const cues = lesson?.media?.cues || [];
    return cues.find((cue) => time >= cue.start && time < cue.end) || null;
  }, [lesson, time]);
  const question = questions[index] || null;

  useEffect(() => {
    document.title = lesson?.title ? `${lesson.title} · Lumen` : "Lesson · Lumen";
  }, [lesson]);

  useEffect(() => {
    setAnswers({});
    setFeedback({});
    setMessage("");
    setMediaError("");
    setTime(0);
    setIndex(0);
    setNotes(window.localStorage.getItem(`lumen.notes.${lessonId}`) || "");
  }, [lessonId]);

  useEffect(() => {
    if (questionState.data) setReady(Boolean(questionState.data.readyToComplete));
  }, [questionState.data]);

  useEffect(() => {
    if (lesson) setCompleted(Boolean(lesson.isCompleted));
  }, [lesson]);

  if ((lessonState.loading && !lesson) || (questionState.loading && !questionState.data)) {
    return <Loading label="Setting up the lesson" />;
  }
  if (lessonState.error || questionState.error) {
    return (
      <LoadError
        message={lessonState.error || questionState.error}
        onRetry={() => {
          lessonState.reload();
          questionState.reload();
        }}
      />
    );
  }

  function selectTab(next) {
    setParams({ tab: next }, { replace: true });
  }

  function saveNotes(value) {
    setNotes(value);
    window.localStorage.setItem(`lumen.notes.${lessonId}`, value);
  }

  async function playClip(start, end) {
    setMediaError("");
    try {
      await playerRef.current?.playRange(start || 0, end);
    } catch (error) {
      setMediaError(error.message || "Press play on the lesson player.");
    }
  }

  async function submit(current) {
    const submitted = (answers[current.id] || "").trim();
    if (!submitted) {
      setFeedback((existing) => ({
        ...existing,
        [current.id]: { error: "Enter an answer before you check it." },
      }));
      return;
    }
    setBusyId(current.id);
    setMessage("");
    try {
      const { data } = await api.post("/api/practice/attempts", {
        practiceQuestionId: current.id,
        submittedAnswer: submitted,
      });
      setFeedback((existing) => ({ ...existing, [current.id]: data.attempt }));
      setReady(Boolean(data.readyToComplete));
      questionState.reload();
    } catch (error) {
      setFeedback((existing) => ({ ...existing, [current.id]: { error: error.message } }));
    } finally {
      setBusyId("");
    }
  }

  async function completeLesson() {
    setCompleting(true);
    setMessage("");
    try {
      await api.post(`/api/lessons/${lesson.id}/complete`);
      setCompleted(true);
      setReady(false);
      setMessage("Lesson complete. Your progress is saved.");
      lessonState.reload();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setCompleting(false);
    }
  }

  const note = question ? feedback[question.id] : null;
  const cues = lesson.media?.cues || [];

  return (
    <section>
      <BackLink to={`/courses/${lesson.course.id}`}>Back to chapter</BackLink>
      <header className="page-head">
        <div>
          <p className="eyebrow">
            {lesson.chapter.title} · Lesson {lesson.sequenceOrder}
          </p>
          <h1>{lesson.title}</h1>
          {lesson.objective ? <p className="lede">{lesson.objective}</p> : null}
        </div>
        <span className={completed ? "pill pill-ok" : "pill"}>{completed ? "Complete" : "In progress"}</span>
      </header>
      <p className="page-guide">
        Play the lesson, then answer every practice question at least once. You can mark the lesson complete only after each question has an answer. Notes stay in this browser.
      </p>
      <div className="tabs" role="tablist" aria-label="Lesson">
        {TABS.map((item) => (
          <button key={item.id} type="button" role="tab" id={`tab-${item.id}`} aria-selected={tab === item.id} aria-controls={`panel-${item.id}`} onClick={() => selectTab(item.id)}>
            {item.label}
          </button>
        ))}
      </div>

      {tab === "content" ? (
        <div role="tabpanel" id="panel-content" aria-labelledby="tab-content">
          <div className="card stage">
            <div className="stage-phrase" aria-live="polite">
              <p className="phrase">{activeCue ? activeCue.phrase : "Listen"}</p>
              <p className="gloss">{activeCue ? activeCue.gloss : "Play the lesson, or choose a phrase in the table."}</p>
            </div>
            <MediaPlayer ref={playerRef} media={lesson.media} onTime={setTime} />
            {mediaError ? <p className="field-error">{mediaError}</p> : null}
          </div>
          {cues.length ? (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Phrase</th>
                    <th>Meaning</th>
                    <th>Time</th>
                  </tr>
                </thead>
                <tbody>
                  {cues.map((cue) => (
                    <tr key={`${cue.start}-${cue.phrase}`}>
                      <td>
                        <button type="button" className="btn btn-ghost" onClick={() => playClip(cue.start, cue.end)}>
                          {cue.phrase}
                        </button>
                      </td>
                      <td>{cue.gloss}</td>
                      <td>
                        {clock(cue.start)}–{clock(cue.end)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
          <CompleteBar
            completed={completed}
            ready={ready}
            completing={completing}
            message={message}
            onComplete={completeLesson}
            lesson={lesson}
            questionCount={questionState.data?.questionCount ?? questions.length}
            attemptedCount={questionState.data?.attemptedCount ?? 0}
          />
        </div>
      ) : null}

      {tab === "practice" ? (
        <div role="tabpanel" id="panel-practice" aria-labelledby="tab-practice">
          {question ? (
            <article className="question">
              <header className="page-head">
                <div>
                  <p className="eyebrow">{difficultyLabel(question.difficultyIndex)}</p>
                  <h2>
                    Practice question {index + 1}/{questions.length}
                  </h2>
                </div>
                <span className="muted">{percent(index + 1, questions.length)}%</span>
              </header>
              <div className="meter" aria-hidden="true">
                <span style={{ width: `${percent(index + 1, questions.length)}%` }} />
              </div>
              <p className="lede">{question.questionText}</p>
              {question.mediaStartOffset != null ? (
                <button className="btn btn-ghost" type="button" onClick={() => playClip(question.mediaStartOffset, question.mediaEndOffset)}>
                  Play clip {clock(question.mediaStartOffset)}–{clock(question.mediaEndOffset)}
                </button>
              ) : null}
              {question.questionType === "multiple_choice" ? (
                <fieldset>
                  <legend className="sr-only">{question.questionText}</legend>
                  {(question.options || []).map((option, optionIndex) => (
                    <label key={option} className="choice-card">
                      <input
                        type="radio"
                        name={question.id}
                        value={option}
                        checked={answers[question.id] === option}
                        onChange={() => setAnswers((current) => ({ ...current, [question.id]: option }))}
                      />
                      <span className="choice-letter">{String.fromCharCode(65 + optionIndex)}</span>
                      <span>{option}</span>
                    </label>
                  ))}
                </fieldset>
              ) : (
                <label className="field">
                  <span>Your answer</span>
                  <input
                    value={answers[question.id] || ""}
                    onChange={(event) => setAnswers((current) => ({ ...current, [question.id]: event.target.value }))}
                    autoComplete="off"
                  />
                </label>
              )}
              <button className="btn btn-secondary" type="button" disabled={busyId === question.id} onClick={() => submit(question)}>
                {busyId === question.id ? "Checking" : "Check answer"}
              </button>
              {note?.error ? <p className="field-error">{note.error}</p> : null}
              {note && !note.error ? (
                <p className={note.isCorrect ? "result result-good" : "result result-bad"}>
                  {note.isCorrect ? "That's the one." : `Not yet. The answer is ${note.expectedAnswer}.`}
                </p>
              ) : null}
              {!note && question.lastAttempt ? (
                <p className="hint">
                  Last answer: {question.lastAttempt.submittedAnswer} · {question.lastAttempt.isCorrect ? "correct" : "not yet"}
                </p>
              ) : null}
              <div className="practice-nav">
                <button className="btn btn-ghost" type="button" disabled={index === 0} onClick={() => setIndex((value) => value - 1)}>
                  Previous
                </button>
                <button className="btn btn-ghost" type="button" disabled={index >= questions.length - 1} onClick={() => setIndex((value) => value + 1)}>
                  Next question
                </button>
              </div>
            </article>
          ) : (
            <div className="empty">
              <h2>No practice questions yet</h2>
              <p>This lesson has nothing to answer.</p>
            </div>
          )}
          <CompleteBar
            completed={completed}
            ready={ready}
            completing={completing}
            message={message}
            onComplete={completeLesson}
            lesson={lesson}
            questionCount={questionState.data?.questionCount ?? questions.length}
            attemptedCount={questionState.data?.attemptedCount ?? 0}
          />
        </div>
      ) : null}

      {tab === "notes" ? (
        <div role="tabpanel" id="panel-notes" aria-labelledby="tab-notes" className="card">
          <h2>Notes</h2>
          <p className="hint">These notes stay in this browser. They are not sent to the studio.</p>
          <label className="field">
            <span className="sr-only">Lesson notes</span>
            <textarea className="notes" value={notes} onChange={(event) => saveNotes(event.target.value)} />
          </label>
        </div>
      ) : null}
    </section>
  );
}

function lessonStatus({ completed, ready, questionCount, attemptedCount }) {
  if (completed) return "This lesson is complete.";
  if (ready) {
    if (!questionCount) return "There is no practice to finish. You can complete this lesson.";
    return "Every practice question has an answer. You can complete this lesson.";
  }
  const left = Math.max(0, questionCount - attemptedCount);
  if (left === 1) return "1 practice question still needs an answer.";
  if (left > 1) return `${left} practice questions still need an answer.`;
  return "Answer each practice question once before you complete this lesson.";
}

function CompleteBar({ completed, ready, completing, message, onComplete, lesson, questionCount, attemptedCount }) {
  return (
    <div className="card lesson-foot">
      {message ? <Banner kind={completed ? "good" : "error"}>{message}</Banner> : null}
      <div className="lesson-finish">
        <p className="lesson-status">{lessonStatus({ completed, ready, questionCount, attemptedCount })}</p>
        {completed ? (
          <span className="pill pill-ok">Completed</span>
        ) : (
          <button className="btn btn-primary" type="button" disabled={!ready || completing} onClick={onComplete}>
            {completing ? "Saving" : "Mark as complete"}
          </button>
        )}
      </div>
      <nav className="lesson-nav" aria-label="Lesson navigation">
        {lesson.previousLesson ? (
          <Link className="btn btn-ghost" to={`/lessons/${lesson.previousLesson.id}`}>
            Previous lesson
          </Link>
        ) : (
          <button className="btn btn-ghost" type="button" disabled>
            Previous lesson
          </button>
        )}
        {lesson.nextLesson ? (
          <Link className="btn btn-ghost" to={`/lessons/${lesson.nextLesson.id}`}>
            Next lesson
          </Link>
        ) : (
          <button className="btn btn-ghost" type="button" disabled>
            Next lesson
          </button>
        )}
        <Link className="btn btn-ghost" to={`/courses/${lesson.course.id}/progress`}>
          Progress
        </Link>
      </nav>
    </div>
  );
}
