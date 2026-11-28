export function passwordProblem(password) {
  if (typeof password !== "string" || password.length < 8 || password.length > 128) {
    return "Use 8 to 128 characters with at least one letter and one number.";
  }
  if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) {
    return "Use 8 to 128 characters with at least one letter and one number.";
  }
  return "";
}

export function emailProblem(email) {
  const value = String(email || "").trim();
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value) || value.length > 255) {
    return "Enter a valid email address.";
  }
  return "";
}

export function nameProblem(value, label) {
  const text = String(value || "").trim().replace(/\s+/g, " ");
  if (text.length < 1 || text.length > 80) return `Enter a ${label} of 1 to 80 characters.`;
  if (![...text].some((ch) => /\p{L}/u.test(ch))) return `Use letters in the ${label}.`;
  if (![...text].every((ch) => /\p{L}/u.test(ch) || " -'.".includes(ch))) return `Use letters in the ${label}.`;
  return "";
}
