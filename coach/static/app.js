import { analyze } from "./engine.js";
import { openReview } from "./replay.js";
import { byId, button, element, titleCase, createBoard, markPosition, request, variations } from "./ui.js";
const username = byId("username");

function show(id) {
  for (const view of document.querySelectorAll("main > section")) {
    view.hidden = view.id !== id;
  }
  document.title = byId(id).querySelector("h1").textContent + " · Chess coach";
  byId(id).querySelector("h1").focus({ preventScroll: true });
  window.scrollTo(0, 0);
}


function timeControl(game) {
  const control = game.time_control;
  if (control === "-") return `${titleCase(game.time_class)} · no clock`;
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
  // An example older than Chess.com carries its own date label.
  const date = game.when ?? new Date(game.end_time * 1000).toLocaleString(undefined, {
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
  const controls = [username, event.currentTarget.querySelector("button"),
    ...byId("examples").querySelectorAll("button")];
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
    const post = (url, data) => request(url, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
    });
    const results = await analyze({ username: me, game_id: game.id }, post,
      (message, done, total, base, span) => {
        stage.textContent = message + " · " + done + " of " + total;
        progress.value = base + span * done / Math.max(total, 1);
      });
    progress.value = 85;
    stage.textContent = "Writing and checking coaching explanations…";
    const { id } = await post("/jobs", results);
    while (true) {
      const job = await request("/jobs/" + id);
      if (job.error) throw new Error(job.error);
      if (job.review) {
        present(game, job.review, false, id);
        return;
      }
      if (job.stage === "summarizing") {
        progress.value = 95;
        stage.textContent = "Summarizing your game…";
      }
      await new Promise(resolve => setTimeout(resolve, 1000));
    }
  } catch (error) {
    progress.hidden = true;
    stage.textContent = error.message;
    byId("retry").hidden = false;
  }
}

function present(game, review, example = false, jobId = null) {
  const { result, date } = match(game);
  byId("review").querySelector("h1").textContent = example ? "Example review" : "Game review";
  byId("details").textContent = [result, timeControl(game), date, game.opening].filter(Boolean).join(" · ");
  byId("back").textContent = example ? "Find your games" : "Recent games";
  show("review");
  const close = openReview(game, review, jobId);
  byId("back").onclick = () => {
    close();
    show(example ? "home" : "games");
  };
}

async function loadExample(link, preview) {
  const name = link.dataset.example;
  const { game, review } = await request(`/static/examples/${name}.json`);
  if (preview) {
    const first = review.moments[0];
    byId("preview").hidden = false;
    const sample = createBoard(byId("sample-board"), game.color, first);
    markPosition(sample, first);
    byId("sample-legend").append(element("span", "Move " + first.number),
      ...variations(first).map(([type, label, line]) => element("span", label + " " + line.moves[0], "key " + type)));
  }
  link.onclick = () => present(game, review, true, "example-" + name);
  link.hidden = false;
  byId("examples").hidden = false;
}

// The first example also fills the home page's sample board.
byId("examples").querySelectorAll("button").forEach((link, i) =>
  loadExample(link, i === 0).catch(() => { if (i === 0) byId("preview").hidden = true; }));
