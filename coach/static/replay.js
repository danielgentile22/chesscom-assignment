import { Chess } from "./vendor/chess.min.js";
import { explore, gradeMove, stopExploring } from "./engine.js";
import { byId, button, createBoard, element, markPosition, prose, request, titleCase, variations } from "./ui.js";

const marks = { brilliant: "!!", only_move: "!", best: "★", good: "✓", inaccuracy: "?!", mistake: "?", blunder: "??" };
const notation = move => move.number + (move.color === "white" ? ". " : "... ") + move.san;
const other = color => color === "white" ? "black" : "white";

function badge(grade) {
  const mark = element("span", marks[grade], "badge " + grade);
  mark.title = titleCase(grade);
  mark.setAttribute("aria-label", mark.title);
  return mark;
}

function formatScore({ cp, mate }) {
  if (mate === 0) return "Mate";
  if (mate != null) return (mate > 0 ? "+" : "−") + "M" + Math.abs(mate);
  return (cp > 0 ? "+" : "") + (cp / 100).toFixed(2);
}

function advantage({ cp, mate, fen }) {
  if (mate === 0) return fen.split(" ")[1] === "w" ? -1 : 1;
  return mate != null ? Math.sign(mate) : Math.tanh(cp / 500);
}

function showScore(position, color) {
  const bar = byId("evaluation");
  const white = (1 + advantage(position)) * 50;
  bar.firstChild.style.height = white + "%";
  bar.classList.toggle("inverted", color === "black");
  bar.lastChild.textContent = formatScore(position);
  bar.title = "White’s evaluation " + formatScore(position);
}

function renderPlayer(id, side, color, clock) {
  const name = element("strong", side.username);
  const rating = element("span", side.rating ? "(" + side.rating + ")" : "");
  const piece = element("span", "", "side " + color);
  piece.setAttribute("aria-label", titleCase(color));
  byId(id).replaceChildren(piece, name, rating);
  if (clock != null) {
    const time = Math.floor(clock / 60) + ":" + String(Math.floor(clock % 60)).padStart(2, "0");
    byId(id).append(element("time", time));
  }
}

function buildSheet(review, go) {
  const { moves, moments } = review;
  const list = byId("moves");
  list.replaceChildren();
  let row;
  const cells = moves.map((move, i) => {
    if (!row || move.color === "white") {
      row = element("div", "", "pair");
      row.append(element("span", move.number + "."));
      if (move.color === "black") row.append(element("span"));
      list.append(row);
    }
    const cell = button(move.san, () => go(i + 1));
    cell.title = notation(move) + " · " + titleCase(move.classification) + " · " + formatScore(move);
    cell.append(badge(move.classification));
    if (moments.some(m => m.ply === i)) cell.classList.add("key-move");
    row.append(cell);
    return cell;
  });
  const graph = byId("timeline");
  const positions = [review.start, ...moves];
  graph.replaceChildren(...positions.map((position, i) => {
    const point = button("", () => go(i));
    point.title = (i ? notation(position) : "Start") + " · " + formatScore(position);
    point.setAttribute("aria-label", point.title);
    point.tabIndex = -1;
    point.style.setProperty("--level", (50 - advantage(position) * 48) + "%");
    return point;
  }));
  return index => {
    for (const [i, point] of [...graph.children].entries()) {
      point.classList.toggle("current", i === index);
      if (i) cells[i - 1].setAttribute("aria-current", i === index);
    }
    if (index) {
      const selected = cells[index - 1].getBoundingClientRect();
      const bounds = list.getBoundingClientRect();
      list.scrollTop += selected.top - bounds.top - (bounds.height - selected.height) / 2;
      list.scrollLeft += selected.left - bounds.left - (bounds.width - selected.width) / 2;
    }
    else list.scrollTo(0, 0);
  };
}

function summaryView(review, go) {
  const { summary, moments } = review;
  const section = byId("summary");
  section.replaceChildren(element("h2", "Game summary"));
  if (!summary) {
    section.append(element("p", review.notice || "No verified summary is available for this game."));
    return;
  }
  section.append(element("p", summary.summary));
  if (summary.study_suggestions.length) section.append(element("h3", "Study suggestions"));
  for (const suggestion of summary.study_suggestions) {
    section.append(element("h4", suggestion.title), element("p", suggestion.why));
    for (const number of new Set(suggestion.moment_move_numbers)) {
      const moment = moments.find(m => m.number === number && m.verified);
      if (moment) section.append(button("Move " + number, () => go(moment.ply + 1), "link"));
    }
  }
}

function setTab(summary) {
  byId("summary").hidden = !summary;
  byId("coaching").hidden = summary;
  byId("choices").hidden = summary;
  byId("summary-tab").setAttribute("aria-pressed", summary);
  byId("coach-tab").setAttribute("aria-pressed", !summary);
}

function explain(article, moment) {
  const text = moment.explanation;
  if (!moment.verified) {
    const warning = element("div", text ? "Unverified explanation" : "Explanation unavailable", "warning");
    for (const issue of moment.issues) warning.append(prose("p", issue));
    article.append(warning);
  }
  if (!text) return;
  article.append(prose("h2", text.headline));
  const before = Math.round(moment.before), after = Math.round(moment.after);
  article.append(element("p", before === after ? `Your win chance held at ${after}%.` :
    `Your win chance went from ${before}% to ${after}%.`, "chances"));
  article.append(prose("p", text.what_happened), prose("p", text.why_it_matters),
    element("h3", "Lesson"), prose("p", text.lesson));
}

// index counts actual moves played, including both sides. An engine or custom line
// has its own history and cursor. Neither can edit the game's moves or scores.
export function openReview(game, review, jobId = null) {
  const { moves, moments, start } = review;
  const board = createBoard(byId("board"), game.color, start);
  const article = byId("coaching");
  const choices = byId("choices");
  const selectMove = buildSheet(review, go);
  const at = i => i === 0 ? start : moves[i - 1];
  let index = 0, branch = null, comparing = false, currentFen;
  let closed = false;
  const tries = new Map();  // Tried move explanations by "moment index:uci", kept while open
  byId("result").textContent = game.result;
  byId("coach-tab").onclick = () => setTab(false);
  byId("summary-tab").onclick = () => setTab(true);
  summaryView(review, go);
  choices.replaceChildren(...moments.map(m => {
    const move = moves[m.ply];
    const control = button(notation(move), () => go(m.ply + 1));
    control.prepend(badge(move.classification));
    control.append(element("span", titleCase(move.classification), "grade"));
    return control;
  }));

  function go(i) {
    stopExploring();
    index = Math.max(0, Math.min(moves.length, i));
    branch = null;
    comparing = false;
    render();
  }

  function transport(i) {
    if (!branch) return go(i);
    branch.cursor = Math.max(0, Math.min(branch.steps.length - 1, i));
    render();
  }
  function step(delta) {
    if (comparing) return go(delta < 0 ? index - 1 : index);
    transport((branch?.cursor ?? index) + delta);
  }
  byId("first").onclick = () => transport(0);
  byId("last").onclick = () => transport(moves.length + (branch?.steps.length ?? 0));
  byId("prev").onclick = () => step(-1);
  byId("next").onclick = () => step(1);

  function onKey(event) {
    if (event.target.closest("input,textarea,select,dialog,[contenteditable]") ||
        event.altKey || event.metaKey || event.ctrlKey || event.defaultPrevented) return;
    const keys = { ArrowLeft: "prev", ArrowRight: "next", Home: "first", End: "last" };
    if (keys[event.key]) {
      event.preventDefault();
      byId(keys[event.key]).click();
    } else if (event.key === "Escape" && (branch || comparing)) go(index);
  }
  document.addEventListener("keydown", onKey);

  function followLine(moment, line, cursor) {
    const position = new Chess(moment.fen);
    const steps = [{ fen: moment.fen }];
    for (const san of line.moves) {
      const move = position.move(san);
      steps.push({ san, fen: position.fen(), uci: move.lan });
    }
    branch = { title: "Engine line", steps, cursor, base: moment.ply };
    render();
  }

  function showBranch() {
    const { title, steps, cursor } = branch;
    article.append(element("h2", title), button("Return to game", () => go(index), "primary return"));
    const sequence = element("div", "", "line");
    steps.forEach((item, i) => {
      const move = button(item.san || "Start", () => transport(i));
      move.setAttribute("aria-pressed", i === cursor);
      sequence.append(move);
    });
    const info = element("p", "Evaluating position…", "live-score");
    article.append(sequence, info);
    const coach = triedMove();
    if (coach) article.append(coach);
    else article.append(element("p", "Play a move on the board to continue this variation."));
    const pos = new Chess(currentFen);
    const display = (score, best) => {
      showScore({ ...score, fen: currentFen }, game.color);
      info.textContent = "White’s evaluation " + formatScore(score) + (best ? " · Best " + best : "");
    };
    if (pos.isGameOver()) {
      display(pos.isCheckmate() ? { mate: 0 } : { cp: 0 });
      return;
    }
    byId("evaluation").lastChild.textContent = "…";
    byId("evaluation").firstChild.style.height = "50%";
    explore(currentFen, line => {
      if (!line) {
        info.textContent = "Stockfish unavailable. Try another move.";
        return;
      }
      const score = line.score * (pos.turn() === "w" ? 1 : -1);
      const best = pos.move(line.pv[0]).san;
      display(line.mate ? { mate: score } : { cp: score }, best);
    });
  }

  // A single move played on the board from a Key moment position can be explained by the coach.
  function triedMove() {
    const { title, steps, cursor } = branch;
    const sameSpot = (a, b) => a.split(" ").slice(0, 4).join(" ") === b.split(" ").slice(0, 4).join(" ");
    const at = moments.findIndex(m => sameSpot(m.fen, steps[0].fen));
    if (title !== "Your variation" || steps.length !== 2 || cursor !== 1 || at < 0) return null;
    const moment = moments[at], uci = steps[1].uci, key = at + ":" + uci;
    const box = element("section", "", "tried");
    if (uci === moment.played.uci) {
      box.append(element("p", "This is the move from the game. Its explanation is on the Key moment."));
      return box;
    }
    if (!jobId || !review.deep) {
      box.append(element("p", "Explaining your own moves needs a live review with coaching."));
      return box;
    }
    const done = tries.get(key);
    if (done) {
      const heading = element("div", "", "verdict");
      heading.append(badge(done.classification), element("strong", "Your move " + done.move),
        element("span", titleCase(done.classification)));
      box.append(heading);
      explain(box, done);
      return box;
    }
    const status = element("p", "", "live-score");
    const ask = button("Explain this move", async () => {
      ask.disabled = true;
      try {
        status.textContent = "Checking the move with Stockfish…";
        const line = await gradeMove(steps[0].fen, uci, review.deep.depth, review.deep.seconds);
        status.textContent = "Writing and checking the explanation…";
        const result = await request(`/jobs/${jobId}/tries`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ moment: at, line }),
        });
        tries.set(key, result);
        // Only redraw if the player is still looking at this move.
        if (!closed && branch?.steps[1]?.uci === uci && branch.cursor === 1) render();
      } catch (error) {
        status.textContent = error.message;
        ask.disabled = false;
      }
    }, "primary");
    box.append(element("p", `Ask the coach about ${steps[1].san} instead of ${moment.played.moves[0]}.`), ask, status);
    return box;
  }

  function showMove(move, moment) {
    if (!move) {
      article.append(element("h2", "Starting position"),
        element("p", "Use the arrow keys or select a move below to replay the game. Move a piece to try your own variation."));
      if (!moments.length) article.append(element("p", "No Key moments were selected. Every move is available below."));
      return;
    }
    const heading = element("div", "", "verdict");
    heading.append(badge(move.classification), element("strong", notation(move)),
      element("span", titleCase(move.classification)), element("strong", formatScore(move), "score"));
    article.append(heading);
    const compare = button(comparing ? "Show game position" : "Compare moves", () => {
      comparing = !comparing;
      render();
    }, "compare");
    const best = element("div", "", "comparison");
    if (move.uci === move.best_uci) {
      best.append(element("span", "Played & best " + move.san, "key best"));
      compare.textContent = comparing ? "Show game position" : "Before the move";
    } else {
      best.append(element("span", "Played " + move.san, "key played"),
        element("span", "Best " + move.best, "key best"));
    }
    best.append(compare);
    article.append(best);
    if (!moment || review.notice) {
      article.append(element("p", "Rewind one move to try an alternative on the board, or select a Key moment for coaching."));
      return;
    }
    explain(article, moment);
    article.append(element("h3", "Engine lines"));
    for (const [type, , line] of variations(moment)) {
      const row = element("div", "", "line");
      row.append(element("span", type === "played" ? "After" : "Best", "key " + type));
      line.moves.forEach((san, i) => row.append(button(san, () => followLine(moment, line, i + 1))));
      article.append(row);
    }
    if (jobId && review.deep) {
      const before = move.uci === move.best_uci ? "Before the move" : "Compare moves";
      article.append(element("p", `Have your own idea? Choose ${before}, play your move on the board and select Explain this move.`));
      const ready = review.ready_tries?.[moments.indexOf(moment)];
      if (ready?.length) article.append(prose("p", "Ready in this example without an API key: " +
        ready.map(san => "`" + san + "`").join(", ") + ". Any other move needs a key."));
    }
  }

  function render() {
    stopExploring();
    setTab(false);
    board.cancelMoveInput();
    board.removeArrows();
    const move = moves[index - 1];
    const pos = branch ? branch.steps[branch.cursor] : at(comparing ? index - 1 : index);
    currentFen = pos.fen;
    if (comparing) {
      markPosition(board, { fen: currentFen, number: move.number,
        played: { uci: move.uci, moves: [move.san] }, best: { uci: move.best_uci, moves: [move.best] } });
    } else {
      board.setPosition(currentFen, false);
      board.context.setAttribute("aria-label", pos.san ? "Position after " + pos.san : "Starting position");
    }
    board.context.querySelector(".badge")?.remove();
    if (move && !comparing && !branch) {
      const badgeNode = badge(move.classification);
      const file = move.uci.charCodeAt(2) - 97, rank = Number(move.uci[3]) - 1;
      const white = game.color === "white";
      badgeNode.style.left = ((white ? file : 7 - file) + .8) * 12.5 + "%";
      badgeNode.style.top = ((white ? 7 - rank : rank) + .2) * 12.5 + "%";
      board.context.append(badgeNode);
    }
    const played = moves.slice(0, branch?.base ?? (comparing ? index - 1 : index));
    for (const [id, color] of [["top-player", other(game.color)], ["bottom-player", game.color]]) {
      const clock = played.findLast(m => m.color === color)?.clock;
      renderPlayer(id, game[color], color, clock);
    }
    const cursor = branch?.cursor ?? index;
    const max = branch ? branch.steps.length - 1 : moves.length;
    byId("first").disabled = byId("prev").disabled = !cursor;
    byId("last").disabled = byId("next").disabled = cursor === max && !comparing;
    byId("current").textContent = branch ? (pos.san || "Line start") : !move ? "Start" :
      (comparing ? "Before " : "") + notation(move);
    selectMove(index);
    for (const [i, choice] of [...choices.children].entries()) {
      choice.setAttribute("aria-pressed", moments[i].ply === index - 1);
    }
    article.replaceChildren();
    if (review.notice && !branch) article.append(element("p", review.notice, "warning"));
    if (branch) showBranch();
    else {
      showScore(pos, game.color);
      showMove(move, moments.find(m => m.ply === index - 1));
    }
    article.scrollTop = 0;
    highlight();
  }

  function highlight(from) {
    const pos = branch ? branch.steps[branch.cursor] : at(index);
    const uci = comparing ? "" : pos.uci || "";
    for (const square of board.context.querySelectorAll(".square")) {
      const name = square.dataset.square;
      square.classList.toggle("recent", name === uci.slice(0, 2) || name === uci.slice(2, 4));
      square.classList.toggle("picked", name === from);
    }
  }
  const observer = new ResizeObserver(() => highlight());
  observer.observe(board.context);
  board.enableMoveInput(event => {
    const { type, squareFrom: from, squareTo: to } = event;
    if (type === "moveInputStarted") {
      const position = new Chess(currentFen);
      if (position.isGameOver() || position.get(from)?.color !== position.turn()) return false;
      highlight(from);
      return true;
    }
    if (type === "moveInputCanceled") highlight();
    if (type !== "validateMoveInput") return;
    const position = new Chess(currentFen);
    const legal = position.moves({ square: from, verbose: true }).find(m => m.to === to);
    highlight();
    if (!legal) return false;
    const origin = currentFen;
    const play = promotion => {
      if (closed || currentFen !== origin) return;
      const move = position.move({ from, to, promotion });
      const steps = branch ? branch.steps.slice(0, branch.cursor + 1) : [{ fen: origin }];
      steps.push({ fen: position.fen(), san: move.san, uci: move.lan });
      branch = { title: "Your variation", steps, cursor: steps.length - 1,
        base: branch?.base ?? (comparing ? index - 1 : index) };
      comparing = false;
      render();
    };
    // Apply the entire rules-checked position after the board resets its drag state.
    if (legal.promotion) {
      const dialog = byId("promote");
      dialog.returnValue = "";
      dialog.onclose = () => { if (dialog.returnValue) play(dialog.returnValue); };
      dialog.showModal();
    } else queueMicrotask(() => play());
    return false;
  });
  go(moments.length ? moments[0].ply + 1 : 0);
  return () => {
    closed = true;
    stopExploring();
    observer.disconnect();
    document.removeEventListener("keydown", onKey);
    board.destroy();
    board.context?.querySelector(".badge")?.remove();
  };
}
