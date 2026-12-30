export function clock(seconds) {
  if (seconds == null || Number.isNaN(Number(seconds))) return "";
  const total = Math.max(0, Math.floor(Number(seconds)));
  const minutes = Math.floor(total / 60);
  const secs = total % 60;
  return `${minutes}:${String(secs).padStart(2, "0")}`;
}

export function difficultyLabel(index) {
  if (index <= 1) return "Warm-up";
  if (index === 2) return "Stretch";
  return "Challenge";
}

export const LEVEL_BLURB = {
  Novice: "Basic greetings and first conversations",
  Intermediate: "Longer sentences and everyday detail",
  Expert: "Nuance, register, and tone",
};

export function monogram(code) {
  return (code || "?").slice(0, 2).toUpperCase();
}

export function flattenCourses(dashboard) {
  return (dashboard?.languages || []).flatMap((language) =>
    (language.courses || []).map((course) => ({
      ...course,
      languageName: language.name,
      languageId: language.id,
      languageCode: language.code,
    }))
  );
}

export function percent(part, total) {
  if (!total) return 0;
  return Math.round((part / total) * 100);
}
