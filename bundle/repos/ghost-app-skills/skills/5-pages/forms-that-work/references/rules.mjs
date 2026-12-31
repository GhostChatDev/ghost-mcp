// The rules of the form, once. The page and the server both import this file, so they can never disagree.
export const DAYS = ["Mon 12 January", "Tue 13 January", "Thu 15 January", "Fri 16 January"];
export const KINDS = ["City bike", "E-bike", "Race or gravel", "Child’s bike"];

export function tidy(raw) { // forgive what a machine can mend: spaces around, spaces in a phone number
  const v = {};
  for (const k of ["kind", "problem", "day", "name", "email", "phone"]) v[k] = String(raw[k] ?? "").trim();
  v.phone = v.phone.replace(/[\s().\/-]/g, "");
  return v;
}

export function faults(v) { // {field: what to do}, empty when all is well
  const bad = {};
  if (!KINDS.includes(v.kind)) bad.kind = "Choose the kind of bike.";
  if (v.problem.length < 5) bad.problem = "Write in a few words what is wrong.";
  else if (v.problem.length > 600) bad.problem = `Make it shorter: ${v.problem.length} of 600 letters used.`;
  if (!DAYS.includes(v.day)) bad.day = "Choose a day.";
  if (!v.name) bad.name = "Write your name.";
  else if (v.name.length > 120) bad.name = "Write a shorter name, 120 letters at most.";
  if (!v.email) bad.email = "Write your email address. We send the price there.";
  else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.email) || v.email.length > 254) bad.email = "This is not a whole email address. It looks like name@example.com.";
  if (v.phone && !/^\+?\d{6,15}$/.test(v.phone)) bad.phone = "Use digits only, for example 020 555 0142, or leave it empty.";
  return bad;
}
