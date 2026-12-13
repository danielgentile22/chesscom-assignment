import { Chessboard, COLOR, Arrows } from "./vendor/board.min.js";

export const byId = id => document.getElementById(id);
export const titleCase = value => value.charAt(0).toUpperCase() + value.slice(1).replaceAll("_", " ");

export async function request(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Can’t reach the local app. Check that it’s running and try again.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || !data) {
    throw new Error(typeof data?.detail === "string" ? data.detail : "Couldn’t load the data. Try again.");
  }
  return data;
}

export function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

export function button(label, action, className) {
  const node = element("button", label, className);
  node.onclick = action;
  return node;
}

// Only backticked chess notation gets formatting. All provider text stays plain text.
export function prose(tag, text) {
  const node = element(tag);
  text.split("`").forEach((part, i) => node.append(i % 2 ? element("code", part) : part));
  return node;
}

export function createBoard(container, color, moment) {
  return new Chessboard(container, {
    assetsUrl: "/static/vendor/",
    position: moment.fen,
    orientation: COLOR[color],
    style: { animationDuration: 0 },
    extensions: [{ class: Arrows, props: { headSize: 5, offsetTo: 0.38 } }],
  });
}

export function variations(moment) {
  return moment.played.uci === moment.best.uci
    ? [["best", "Played & best", moment.best]]
    : [["played", "Played", moment.played], ["best", "Best", moment.best]];
}

export function markPosition(board, moment) {
  board.removeArrows();
  board.setPosition(moment.fen, false);
  const descriptions = [];
  for (const [type, label, line] of variations(moment)) {
    const from = line.uci.slice(0, 2), to = line.uci.slice(2, 4);
    board.addArrow({ class: type }, from, to);
    descriptions.push(`${label} ${line.moves[0]} from ${from} to ${to}`);
  }
  board.context.setAttribute("aria-label", `Before move ${moment.number}. ${descriptions.join(". ")}.`);
}
