const paths = {
  home: "M3 10 12 3l9 7v10H3Z M9 20v-7h6v7",
  bolt: "M14 2 4 14h7l-1 8 10-12h-7Z",
  spark:
    "m10 4 2.3 6.7L19 13l-6.7 2.3L10 22l-2.3-6.7L1 13l6.7-2.3Z M19 2v6m-3-3h6",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 4 3q-1 .5-1 2m0 3h.01",
  receipt: "M5 3l3 1 4-1 4 1 3-1v18l-3-1-4 1-4-1-3 1Z M9 8h6m-6 4h6m-6 4h3",
  calc: "M6 2h12q2 0 2 2v16q0 2-2 2H6q-2 0-2-2V4q0-2 2-2 M8 7h8M8 12h.1m4 0h.1m4 0h.1M8 16h.1m4 0h.1m4 0h.1",
  calendar: "M3 5h18v16H3Z M3 10h18M8 3v4m8-4v4",
  history: "M3 4v5h5M3 9a9 9 0 1 1 1 9M12 7v6l4 2",
  reset: "M3 3v6h6M3 9a9 9 0 1 1 1 9",
  plug: "M8 3v6m8-6v6M5 9h14v2a7 7 0 0 1-14 0ZM12 18v4",
  chart: "M4 20v-6m7 6V5m7 15V9",
  trend: "M2 17 9 10l4 4 9-10m-7 0h7v7",
  sun: "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2",
  print: "M6 8V3h12v5M6 17H2V8h20v9h-4M6 14h12v8H6Z",
  bookmark: "M6 3h12v18l-6-4-6 4Z",
  pin: "M12 22Q4 14 4 10a8 8 0 0 1 16 0q0 4-8 12ZM15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  meter: "M3 18a10 10 0 1 1 18 0ZM12 14l5-6",
  pie: "M10 3a9 9 0 1 0 11 11H10ZM14 2v8h8a9 9 0 0 0-8-8Z",
  bulb: "M9 18c0-5-4-4-4-9a7 7 0 1 1 14 0c0 5-4 4-4 9ZM10 22h4",
  snow: "M12 2v20M3 7l18 10M3 17 21 7M9 4l3 3 3-3M9 20l3-3 3 3",
  leaf: "M20 3C19 6 1 3 5 17 19 24 22 7 20 3ZM3 21 15 10",
  flower: "M9 8C4-1 20-1 15 8 25 3 25 20 15 16 20 25 4 25 9 16-1 20-1 3 9 8Z",
};
export const icon = (k) =>
  '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="' +
  paths[k] +
  '"/></svg>';
document
  .querySelectorAll("[data-i]")
  .forEach((el) => el.insertAdjacentHTML("afterbegin", icon(el.dataset.i)));
