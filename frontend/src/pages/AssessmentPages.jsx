import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import api from "../api/client";
import { useGet } from "../api/useGet";
import { BackLink, Banner, LoadError, Loading } from "../components/ui";

const START_STAGES = [
  "Reading your recent practice",
  "Shaping questions for this course",
  "Checking the question set",
];

const SCORE_STAGES = ["Reading your answers", "Scoring each skill", "Saving your result"];

function wait(ms) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

function prefersReducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function Stars({ value }) {
  const filled = Math.max(0, Math.min(5, Number(value) || 0));
  return (
    <span className="stars" aria-label={`${filled} of 5 stars`}>
      {Array.from({ length: 5 }, (_, index) => (
        <span key={index} className={index < filled ? "is-on" : undefined} aria-hidden="true">
          ★
        </span>
      ))}
    </span>
  );
}

function StageList({ labels, active }) {
  return (
    <ol className="stage-list" aria-live="polite">
      {labels.map((label, index) => {
        const state = index < active ? "is-done" : index === active ? "is-active" : "";
        return (
          <li key={label} className={state}>
            {label}
          </li>
        );
      })}
    </ol>
  );
}

function GateList({ gate }) {
  return (
    <ul className="gate-list">
      <li>
        <span>
          Lessons complete ({gate.lessonsCompleted}/{gate.lessonsTotal})
        </span>
        <span className={gate.lessonsComplete ? "pill pill-ok" : "pill pill-wait"}>
          {gate.lessonsComplete ? "Ready" : "Not yet"}
        </span>
      </li>
      <li>
        <span>
          Latest practice answers ({gate.practicePercent}% · need {gate.practiceRequired}%)
        </span>
        <span className={gate.practiceMet ? "pill pill-ok" : "pill pill-wait"}>
          {gate.practiceMet ? "Ready" : "Below 70%"}
        </span>
      </li>
      {gate.reviewRequired ? (
        <li>
          <span>
            Mandatory review sitting ({gate.reviewSittingPercent}% · need {gate.practiceRequired}%)
          </span>
          <span className={gate.reviewSittingMet ? "pill pill-ok" : "pill pill-wait"}>
            {gate.reviewSittingMet ? "Retake open" : gate.reviewSittingComplete ? "Below 70%" : "Practice again"}
          </span>
        </li>
      ) : null}
    </ul>
  );
}

function HistoryList({ rows }) {
  const history = (rows || []).filter((row) => row.status === "completed" || row.ratings);
  if (!history.length) return null;
  return (
    <article className="card">
      <h2>Assessment history</h2>
      <ul className="activity-list">
        {history.map((row) => (
          <li key={row.id}>
            <div>
              <strong>{row.ratings ? `${row.ratings.overall} stars` : "In progress"}</strong>
              <p className="muted">{row.completed || row.created}</p>
            </div>
            <span className={row.ratings?.passed ? "pill pill-ok" : "pill pill-wait"}>
              {row.ratings?.passed ? "Passed" : row.status === "completed" ? "Review" : row.status}
            </span>
          </li>
        ))}
      </ul>
    </article>
  );
}

export function AssessmentsPage() {
  const overview = useGet("/api/assessments");
  useEffect(() => {
    document.title = "Assessments · Lumen";
  }, []);
  if (overview.loading && !overview.data) return <Loading label="Opening assessments" />;
  if (overview.error) return <LoadError message={overview.error} onRetry={overview.reload} />;
  const courses = overview.data.courses || [];
  return (
    <section>
      <p className="eyebrow">Assessments</p>
      <h1>Final module assessment</h1>
      <p className="lede">
        Each course has a final test. Finish every lesson first.
        <br />
        Your latest practice must be at least 70%. Three stars overall opens the next level.
        A score under 3 stars starts mandatory review before a retake.
      </p>
      {courses.length === 0 ? (
        <div className="empty">
          <h2>Enroll before an assessment</h2>
          <p>Open a language and start Novice. The assessment desk lists courses you can already study.</p>
          <Link className="btn btn-primary" to="/languages">
            Browse courses
          </Link>
        </div>
      ) : (
        <div className="stack">
          {courses.map((course) => (
            <article key={course.courseId} className="card">
              <p className="eyebrow">
                {course.language.name} · {course.level}
              </p>
              <h2>{course.title}</h2>
              <p className="muted">
                {course.gate.lessonsCompleted}/{course.gate.lessonsTotal} lessons · practice {course.gate.practicePercent}%
                {course.result ? ` · ${course.result.ratings.overall} stars` : ""}
                {course.gate.reviewRequired ? " · mandatory review" : ""}
                {course.gate.retakeOpen && course.result ? " · retake open" : ""}
              </p>
              <div className="actions">
                <Link className="btn btn-primary" to={`/courses/${course.courseId}/assessment`}>
                  {course.assessment?.status === "ready" ? "Continue assessment" : "Open assessment"}
                </Link>
                {course.result ? (
                  <Link className="btn btn-ghost" to={`/courses/${course.courseId}/results`}>
                    View results
                  </Link>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

export function AssessmentPage() {
  const { courseId } = useParams();
  const navigate = useNavigate();
  const overview = useGet(courseId ? `/api/courses/${courseId}/assessment` : null);
  const [phase, setPhase] = useState("overview");
  const [stage, setStage] = useState(0);
  const [questions, setQuestions] = useState(null);
  const [assessmentId, setAssessmentId] = useState("");
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [error, setError] = useState("");

  useEffect(() => {
    document.title = overview.data?.title ? `Assessment · ${overview.data.title}` : "Assessment · Lumen";
  }, [overview.data]);

  useEffect(() => {
    if (phase !== "overview" || !overview.data?.questions) return;
    setQuestions(overview.data.questions);
    setAssessmentId(overview.data.assessment?.id || "");
  }, [overview.data, phase]);

  async function playStages(labels, apply) {
    if (prefersReducedMotion()) {
      apply(labels.length - 1);
      return;
    }
    for (let step = 0; step < labels.length; step += 1) {
      apply(step);
      await wait(700);
    }
  }

  async function start() {
    setError("");
    setPhase("staging");
    setStage(0);
    try {
      const [response] = await Promise.all([
        api.post(`/api/courses/${courseId}/assessment`),
        playStages(START_STAGES, setStage),
      ]);
      if (response.data.status === "completed") {
        navigate(`/courses/${courseId}/results`);
        return;
      }
      setAssessmentId(response.data.assessmentId);
      setQuestions(response.data.questions || []);
      setIndex(0);
      setPhase("questions");
    } catch (err) {
      setError(err.message);
      setPhase("overview");
    }
  }

  async function submit() {
    setError("");
    setPhase("scoring");
    setStage(0);
    const payload = {
      assessmentId,
      answers: (questions || []).map((question) => ({
        questionId: question.id,
        submittedAnswer: answers[question.id] || "",
      })),
    };
    try {
      await Promise.all([
        api.post(`/api/courses/${courseId}/assessment/responses`, payload),
        playStages(SCORE_STAGES, setStage),
      ]);
      navigate(`/courses/${courseId}/results`);
    } catch (err) {
      setError(err.message);
      setPhase("questions");
    }
  }

  if (overview.loading && !overview.data) return <Loading label="Opening the assessment" />;
  if (overview.error) return <LoadError message={overview.error} onRetry={overview.reload} />;

  const data = overview.data;
  const resume = data.assessment?.status === "ready" && questions?.length;
  const question = questions?.[index];
  const answer = question ? answers[question.id] || "" : "";
  const canNext = question?.questionType === "multiple_choice" ? Boolean(answer) : answer.trim().length > 0;

  return (
    <section>
      <BackLink to="/assessments">Back to assessments</BackLink>
      <p className="eyebrow">
        {data.language.name} · {data.level}
      </p>
      <h1>Final assessment · {data.title}</h1>

      {phase === "staging" ? (
        <article className="card">
          <h2>Preparing your assessment</h2>
          <p className="muted">This uses your recent practice in this course. It takes a moment.</p>
          <StageList labels={START_STAGES} active={stage} />
        </article>
      ) : null}

      {phase === "scoring" ? (
        <article className="card">
          <h2>Scoring your answers</h2>
          <p className="muted">Stars are calculated in the studio from each question score.</p>
          <StageList labels={SCORE_STAGES} active={stage} />
        </article>
      ) : null}

      {phase === "questions" && question ? (
        <article className="question">
          <p className="eyebrow">
            Question {index + 1} of {questions.length} · {question.skillDimension}
            {question.skillDimension === "Speaking" ? " · written" : ""}
          </p>
          <h2>{question.questionText}</h2>
          {question.skillDimension === "Speaking" ? (
            <p className="muted">Speaking is written in this studio. Type the words you would say.</p>
          ) : null}
          {question.questionType === "multiple_choice" ? (
            <fieldset>
              <legend className="sr-only">Choose an answer</legend>
              {question.options.map((option) => (
                <label key={option} className="choice-card">
                  <input
                    type="radio"
                    name="assessment-answer"
                    value={option}
                    checked={answer === option}
                    onChange={() => setAnswers((current) => ({ ...current, [question.id]: option }))}
                  />
                  {option}
                </label>
              ))}
            </fieldset>
          ) : (
            <div className="field">
              <label htmlFor="assessment-answer">Your answer</label>
              <textarea
                id="assessment-answer"
                className="notes"
                value={answer}
                maxLength={500}
                onChange={(event) => setAnswers((current) => ({ ...current, [question.id]: event.target.value }))}
              />
            </div>
          )}
          {error ? <Banner>{error}</Banner> : null}
          {error ? <p className="hint">You can submit again. This attempt was not saved.</p> : null}
          <div className="practice-nav">
            <button
              className="btn btn-ghost"
              type="button"
              disabled={index === 0}
              onClick={() => setIndex((current) => current - 1)}
            >
              Back
            </button>
            {index < questions.length - 1 ? (
              <button className="btn btn-primary" type="button" disabled={!canNext} onClick={() => setIndex((current) => current + 1)}>
                Next
              </button>
            ) : (
              <button className="btn btn-primary" type="button" disabled={!canNext} onClick={submit}>
                Submit assessment
              </button>
            )}
          </div>
        </article>
      ) : null}

      {phase === "overview" ? (
        <>
        <article className="card">
          {data.result ? (
            <>
              <span className={data.result.ratings.passed ? "pill pill-ok" : "pill pill-wait"}>
                {data.result.ratings.passed ? "Passed" : "Not passed"}
              </span>
              <p className="lede">{data.result.ratings.summary}</p>
              <Stars value={data.result.ratings.overall} />
              {data.gate.reviewRequired ? (
                <p className="hint">
                  Mandatory review is on. Practice this course again and score at least 70% in the new sitting before a retake.
                  {" "}
                  Current sitting: {data.gate.reviewSittingPercent}%.
                </p>
              ) : null}
              <GateList gate={data.gate} />
              {error ? <Banner>{error}</Banner> : null}
              <div className="actions" style={{ marginTop: 16 }}>
                <Link className="btn btn-primary" to={`/courses/${data.courseId}/results`}>
                  View results
                </Link>
                <button
                  className="btn btn-secondary"
                  type="button"
                  disabled={!data.gate.retakeOpen}
                  onClick={start}
                >
                  Retake assessment
                </button>
                <Link className="btn btn-ghost" to={`/courses/${data.courseId}`}>
                  Back to course
                </Link>
              </div>
              {!data.gate.retakeOpen ? (
                <ul className="hint">
                  {data.gate.reasons.map((reason) => (
                    <li key={reason}>{reason}</li>
                  ))}
                </ul>
              ) : null}
            </>
          ) : (
            <>
              <p className="lede">
                The assessment opens when every lesson is complete and your latest answer on each practice question is at least 70% correct.
              </p>
              <div className="info-grid" style={{ margin: "16px 0" }}>
                <div className="info-tile">
                  <strong>
                    {data.gate.lessonsCompleted}/{data.gate.lessonsTotal}
                  </strong>
                  <span>Lessons complete</span>
                </div>
                <div className="info-tile">
                  <strong>
                    {data.gate.practicePercent}% · need {data.gate.practiceRequired}%
                  </strong>
                  <span>Latest practice</span>
                </div>
                <div className="info-tile">
                  <strong>3 stars</strong>
                  <span>Overall rating that opens the next level</span>
                </div>
              </div>
              <GateList gate={data.gate} />
              {error ? <Banner>{error}</Banner> : null}
              {error ? <p className="hint">You can try again. This attempt was not saved.</p> : null}
              <div className="actions" style={{ marginTop: 16 }}>
                {resume ? (
                  <button className="btn btn-primary" type="button" onClick={() => setPhase("questions")}>
                    Continue assessment
                  </button>
                ) : (
                  <button className="btn btn-primary" type="button" disabled={!data.gate.open} onClick={start}>
                    {error ? "Try again" : "Start assessment"}
                  </button>
                )}
                <Link className="btn btn-ghost" to={`/courses/${data.courseId}`}>
                  Back to course
                </Link>
              </div>
              {!data.gate.open ? (
                <ul className="hint">
                  {data.gate.reasons.map((reason) => (
                    <li key={reason}>{reason}</li>
                  ))}
                </ul>
              ) : null}
            </>
          )}
        </article>
        <HistoryList rows={data.history} />
        </>
      ) : null}
    </section>
  );
}

export function ResultsPage() {
  const { courseId } = useParams();
  const result = useGet(courseId ? `/api/courses/${courseId}/assessment/result` : null);
  useEffect(() => {
    document.title = result.data?.course?.title ? `Results · ${result.data.course.title}` : "Results · Lumen";
  }, [result.data]);
  if (result.loading) return <Loading label="Opening the result" />;
  if (result.error) return <LoadError message={result.error} onRetry={result.reload} />;
  const ratings = result.data.ratings;
  const course = result.data.course;
  const lines = [
    ["Overall", ratings.overall],
    ["Reading", ratings.reading],
    ["Writing", ratings.writing],
    ["Speaking", ratings.speaking],
  ];
  return (
    <section>
      <BackLink to={`/courses/${course.id}/assessment`}>Back to assessment</BackLink>
      <p className="eyebrow">
        {course.language.name} · {course.level}
      </p>
      <h1>Assessment results</h1>
      <p className="lede">Completed on {course.title}. Three stars overall opens the next level. A score under 3 stars starts mandatory review before a retake.</p>
      <div className="results-grid">
        <article className="card">
          <h2>{ratings.passed ? "Level opened" : "Next level stays locked"}</h2>
          <Stars value={ratings.overall} />
          <p className="big-score">{ratings.overall} / 5</p>
          <p>{ratings.summary}</p>
          <p className="muted">Stars come from the question scores. The model does not assign them.</p>
          <div className="star-table">
            {lines.map(([label, value]) => (
              <div key={label} className="star-line">
                <span>{label}</span>
                <Stars value={value} />
              </div>
            ))}
          </div>
          <div className="actions" style={{ marginTop: 16 }}>
            <Link className="btn btn-ghost" to={`/courses/${course.id}`}>
              Back to course
            </Link>
            <Link className="btn btn-secondary" to={`/courses/${course.id}/assessment`}>
              {result.data.gate?.retakeOpen ? "Retake assessment" : "Review eligibility"}
            </Link>
            {ratings.passed && ratings.nextLevel ? (
              <Link className="btn btn-primary" to={`/languages/${course.language.id}`}>
                See {ratings.nextLevel}
              </Link>
            ) : null}
          </div>
        </article>
        <article className="card">
          <h2>Notes</h2>
          <div className="note-list">
            {result.data.questions.map((question, index) => (
              <article key={question.id}>
                <p className="eyebrow">
                  {index + 1} · {question.skillDimension}
                </p>
                <h3>{question.questionText}</h3>
                <p>
                  <strong>Your answer.</strong> {question.submittedAnswer}
                </p>
                <p>{question.notes}</p>
              </article>
            ))}
          </div>
        </article>
      </div>
      <HistoryList rows={result.data.history} />
    </section>
  );
}
