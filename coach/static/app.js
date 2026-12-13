import { Chessboard, COLOR, Arrows } from "./vendor/board.min.js";

const byId = id => document.getElementById(id);
const username = byId("username");
const titleCase = value => value.charAt(0).toUpperCase() + value.slice(1).replaceAll("_", " ");

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function button(label, action, className) {
  const node = element("button", label, className);
  node.onclick = action;
  return node;
}

// Only backticked chess notation gets formatting. All provider text stays plain text.
function prose(tag, text) {
  const node = element(tag);
  text.split("`").forEach((part, i) => node.append(i % 2 ? element("code", part) : part));
  return node;
}

function show(id) {
  for (const view of document.querySelectorAll("main > section")) {
    view.hidden = view.id !== id;
  }
  document.title = byId(id).querySelector("h1").textContent + " · Chess coach";
  byId(id).querySelector("h1").focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

async function request(url, options) {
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

function timeControl(game) {
  const control = game.time_control;
  if (control.includes("/")) {
    const days = Number(control.split("/")[1]) / 86400;
    return days === 1 ? "Daily · 1 day per move" : `Daily · ${days} days per move`;
  }
  const [seconds, increment] = control.split("+").map(Number);
  const base = seconds % 60 ? `${seconds} sec` : `${seconds / 60} min`;
  return `${titleCase(game.time_class)} · ${base}` + (increment ? ` + ${increment} sec` : "");
}

function match(game) {
  const me = game[game.color];
  const opponent = game[game.color === "white" ? "black" : "white"];
  const result = game.result === "1/2-1/2" ? "Draw" : me.result === "win" ? "Win" : "Loss";
  const date = new Date(game.end_time * 1000).toLocaleString(undefined, {
    dateStyle: "medium", timeStyle: "short",
  });
  const name = opponent.username + (opponent.rating ? ` (${opponent.rating})` : "");
  return { me: me.username, name, result, date };
}

byId("change").onclick = () => {
  show("home");
  username.focus();
  username.select();
};
byId("retry").onclick = () => show("games");

byId("lookup").onsubmit = async event => {
  event.preventDefault();
  const name = username.value.trim();
  const status = byId("lookup-status");
  if (!/^[A-Za-z0-9_-]+$/.test(name)) {
    status.textContent = "Use letters, numbers, underscores or hyphens.";
    username.focus();
    return;
  }
  const controls = [username, event.currentTarget.querySelector("button"), byId("demo")];
  controls.forEach(control => control.disabled = true);
  status.textContent = "Loading recent games…";
  try {
    const games = await request(`/players/${encodeURIComponent(name)}/games`);
    if (!games.length) {
      status.textContent = "No finished standard chess games found. Try another username.";
      return;
    }
    status.textContent = "";
    byId("prompt").textContent = `Choose a game to review as ${match(games[0]).me}.`;
    byId("game-list").replaceChildren(...games.map(game => {
      const { name, result, date } = match(game);
      const row = button("", () => startReview(game), "game");
      const player = element("span", name, "opponent");
      player.prepend(element("span", "vs ", "muted"));
      row.append(player, element("span", result, "result"), element("span", timeControl(game)),
        element("span", "As " + titleCase(game.color)), element("span", date));
      return row;
    }));
    show("games");
  } catch (error) {
    status.textContent = error.message;
  } finally {
    controls.forEach(control => control.disabled = false);
  }
};

async function startReview(game) {
  const { me, name } = match(game);
  const progress = byId("progress");
  const stage = byId("stage");
  byId("match").textContent = `${me} vs ${name} · ${timeControl(game)}`;
  byId("retry").hidden = true;
  progress.hidden = false;
  progress.removeAttribute("value");
  stage.textContent = "Starting review…";
  show("working");
  try {
    const { id } = await request("/jobs", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: me, game_id: game.id }),
    });
    while (true) {
      const job = await request(`/jobs/${id}`);
      if (job.error) throw new Error(job.error);
      if (job.review) {
        openReview(game, job.review);
        return;
      }
      if (job.stage === "analyzing") {
        const percent = Math.round(job.fraction * 100);
        progress.value = percent;
        stage.textContent = `Stockfish is analyzing your moves · ${percent}%`;
      } else {
        progress.removeAttribute("value");
        stage.textContent = job.stage === "explaining"
          ? "Writing and checking the coaching explanations…"
          : "Summarizing your game…";
      }
      await new Promise(resolve => setTimeout(resolve, 1000));
    }
  } catch (error) {
    progress.hidden = true;
    stage.textContent = error.message;
    byId("retry").hidden = false;
  }
}

function createBoard(container, color, moment) {
  return new Chessboard(container, {
    assetsUrl: "/static/vendor/",
    position: moment.fen,
    orientation: COLOR[color],
    style: { animationDuration: 0 },
    extensions: [{ class: Arrows, props: { headSize: 5, offsetTo: 0.38 } }],
  });
}

function variations(moment) {
  return moment.played.uci === moment.best.uci
    ? [["best", "Played & best", moment.best]]
    : [["played", "Played", moment.played], ["best", "Best", moment.best]];
}

function markPosition(board, moment) {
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

function showLines(board, moment, color) {
  const lines = byId("lines");
  const reset = button("Before the move", () => {
    markPosition(board, moment);
    select(reset);
  }, "reset");
  function select(current) {
    for (const control of lines.querySelectorAll("button")) {
      control.setAttribute("aria-pressed", control === current);
    }
  }
  lines.replaceChildren(reset, element("span", "Select a move to see the position.", "hint"));
  for (const [type, label, line] of variations(moment)) {
    const row = element("div", "", "line");
    row.append(element("span", label, "key " + type));
    line.moves.forEach((move, i) => {
      const ply = i + (color === "black" ? 1 : 0);
      const number = moment.number + Math.floor(ply / 2);
      const prefix = ply % 2 === 0 ? number + ". " : i === 0 ? number + "... " : "";
      const step = button(prefix + move, () => {
        board.removeArrows();
        board.setPosition(line.positions[i], false);
        board.context.setAttribute("aria-label", `${label} line after ${number}, ${move}.`);
        select(step);
      });
      row.append(step);
    });
    lines.append(row);
  }
  reset.click();
}

function showCoaching(moment) {
  const article = byId("coaching");
  const text = moment.explanation;
  article.replaceChildren();
  if (!moment.verified) {
    const warning = element("div", "", "warning");
    warning.append(element("strong", text ? "Unverified explanation" : "Explanation unavailable"));
    for (const issue of moment.issues) warning.append(prose("p", issue));
    article.append(warning);
  }
  if (text) article.append(prose("h2", text.headline));
  const chances = moment.classification === "only_move"
    ? `You kept a ${Math.round(moment.after)}% win chance.`
    : `Your win chance went from ${Math.round(moment.before)}% to ${Math.round(moment.after)}%.`;
  article.append(element("p", chances, "chances"));
  if (text) {
    article.append(prose("p", text.what_happened), prose("p", text.why_it_matters),
      element("h3", "Lesson"), prose("p", text.lesson));
  } else {
    article.append(element("p", "You can still compare the moves Stockfish analyzed on the board."));
  }
}

function showSummary(summary, moments) {
  const section = byId("summary");
  section.hidden = !summary;
  if (!summary) return;
  section.replaceChildren(element("h2", "Game summary"), element("p", summary.summary));
  if (summary.study_suggestions.length) section.append(element("h2", "Study suggestions"));
  for (const suggestion of summary.study_suggestions) {
    section.append(element("h3", suggestion.title), element("p", suggestion.why));
    for (const number of new Set(suggestion.moment_move_numbers)) {
      const index = moments.findIndex(m => m.number === number && m.verified);
      if (index < 0) continue;
      section.append(button("Move " + number, () => {
        const choice = byId("choices").children[index];
        choice.click();
        choice.focus();
        choice.scrollIntoView({ block: "start" });
      }, "link"));
    }
  }
}

let board;
function openReview(game, review, example = false) {
  const { me, name, result, date } = match(game);
  const { moments, summary } = review;
  byId("back").textContent = example ? "Find your games" : "Back to recent games";
  byId("back").onclick = () => show(example ? "home" : "games");
  byId("review").querySelector("h1").textContent = example ? "Example review" : "Game review";
  byId("details").textContent = [
    `${me} as ${titleCase(game.color)} vs ${name}`, result, timeControl(game), date, game.opening,
  ].filter(Boolean).join(" · ");
  show("review");
  board?.destroy();
  board = null;
  byId("workspace").hidden = !moments.length;
  showSummary(summary, moments);
  const choices = byId("choices");
  if (!moments.length) {
    choices.replaceChildren(element("p", "Stockfish found no Key moments after the opening. Try another game."));
    return;
  }
  board = createBoard(byId("board"), game.color, moments[0]);
  choices.replaceChildren(...moments.map(moment => {
    const dots = game.color === "white" ? "." : "...";
    const choice = button("", () => {
      for (const node of choices.children) node.setAttribute("aria-pressed", node === choice);
      showLines(board, moment, game.color);
      showCoaching(moment);
    });
    choice.append(element("strong", moment.number + dots + " " + moment.played.moves[0]),
      element("span", titleCase(moment.classification)));
    return choice;
  }));
  choices.firstChild.click();
}

async function loadExample() {
  const { game, review } = await request("/static/example.json");
  const first = review.moments[0];
  byId("preview").hidden = false;
  const sample = createBoard(byId("sample-board"), game.color, first);
  markPosition(sample, first);
  byId("sample-legend").append(element("span", "Move " + first.number),
    ...variations(first).map(([type, label, line]) => element("span", label + " " + line.moves[0], "key " + type)));
  byId("demo").onclick = () => openReview(game, review, true);
  byId("demo").hidden = false;
}

loadExample().catch(() => { byId("preview").hidden = true; });
