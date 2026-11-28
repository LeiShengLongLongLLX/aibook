function pad(n) {
  return String(n).padStart(2, "0");
}

// 时间段：同一天显示 "11月14日 14:00 ~ 15:00"，跨天则两端都带日期
export function formatRange(startIso, endIso) {
  if (!startIso || !endIso) return "";
  const s = new Date(startIso);
  const e = new Date(endIso);
  if (Number.isNaN(s.getTime()) || Number.isNaN(e.getTime())) {
    return `${startIso} ~ ${endIso}`;
  }
  const startStr = `${s.getMonth() + 1}月${s.getDate()}日 ${pad(s.getHours())}:${pad(s.getMinutes())}`;
  const sameDay =
    s.getFullYear() === e.getFullYear() &&
    s.getMonth() === e.getMonth() &&
    s.getDate() === e.getDate();
  if (sameDay) {
    return `${startStr} ~ ${pad(e.getHours())}:${pad(e.getMinutes())}`;
  }
  const endStr = `${e.getMonth() + 1}月${e.getDate()}日 ${pad(e.getHours())}:${pad(e.getMinutes())}`;
  return `${startStr} ~ ${endStr}`;
}

// Date → 'YYYY-MM-DD'（本地时区）
export function toDateInputValue(d) {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

// 明天的本地日期，跳过周末
export function tomorrowLocal() {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  while (d.getDay() === 0 || d.getDay() === 6) d.setDate(d.getDate() + 1);
  return toDateInputValue(d);
}
