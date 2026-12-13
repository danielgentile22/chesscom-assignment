// One UCI search at a time. Wait for bestmove even when movetime interrupts a depth.
class Stockfish {
  constructor() {
    this.worker = new Worker("/static/vendor/stockfish/stockfish-19-lite-single.js");
  }

  command(commands, finished, onLine) {
    return new Promise((resolve, reject) => {
      const timeout = setTimeout(fail, 20000);
      const worker = this.worker;
      function fail() {
        clearTimeout(timeout);
        worker.terminate();
        reject(new Error("Browser Stockfish stopped responding. Please retry."));
      }
      this.cancel = fail;
      worker.onerror = fail;
      worker.onmessage = ({ data }) => {
        if (data.startsWith(finished)) {
          clearTimeout(timeout);
          this.cancel = null;
          resolve(data);
        } else {
          onLine?.(data);
        }
      };
      commands.forEach(command => worker.postMessage(command));
    });
  }

  async init() {
    await this.command(["uci"], "uciok");
    await this.command(["ucinewgame", "isready"], "readyok");
  }

  async search(position, depth, seconds, count, root = "") {
    const iterations = new Map();
    const end = await this.command([
      "setoption name MultiPV value " + count,
      "position fen " + position,
      `go depth ${depth} movetime ${Math.round(seconds * 1000)}` + (root ? " searchmoves " + root : ""),
    ], "bestmove", line => {
      const info = line.match(/^info depth (\d+) .*?multipv (\d+) score (cp|mate) (-?\d+) .*? pv (.+)$/);
      if (!info) return;
      const [, d, rank, kind, value, moves] = info;
      if (!iterations.has(d)) iterations.set(d, []);
      iterations.get(d)[rank - 1] = {
        score: Number(value), mate: kind === "mate", pv: moves.trim().split(/\s+/).slice(0, 6),
      };
    });
    // Don't combine half-completed multi-PV iterations with older moves.
    const best = end.split(" ")[1];
    const levels = [...iterations.values()].reverse();
    const lines = levels.find(row => row[0]?.pv[0] === best && row.length === count)
      ?? levels.find(row => row[0]?.pv[0] === best) ?? levels[0];
    if (!lines?.[0]) throw new Error("Stockfish returned no moves. Please retry.");
    return lines.filter(Boolean);
  }

  close() {
    if (this.cancel) this.cancel();
    else this.worker.terminate();
  }
}

export async function analyze(selection, post, progress) {
  const { fen, moves, terminal, settings: s, version } = await post("/positions", selection);
  const key = [selection.game_id, selection.username, version].join("/");
  // Keep a small cache per device. A private window can run without storage.
  let cache = {};
  try { cache = JSON.parse(localStorage.getItem("sf19-lite-v1") || "{}"); } catch {}
  if (cache[key]) return { ...selection, ...cache[key] };

  const engine = new Stockfish();
  try {
    await engine.init();
    function position(i) {
      return i === 0 ? fen : fen + " moves " + moves.slice(0, i).join(" ");
    }
    const searches = [];
    for (let i = 0; i <= moves.length; i++) {
      progress("Evaluating the game", i, moves.length, 0, 60);
      searches.push(i === moves.length && terminal ? [] :
        await engine.search(position(i), s.pass1_depth, s.pass1_max_seconds, s.pass1_multipv));
    }
    const plies = await post("/candidates", { ...selection, searches });
    const deep = [];
    for (const ply of plies) {
      progress("Checking Key moments", deep.length, plies.length, 60, 25);
      const args = [position(ply), s.pass2_depth, s.pass2_max_seconds];
      const lines = await engine.search(...args, s.pass2_multipv);
      if (!lines.some(line => line.pv[0] === moves[ply])) {
        lines.push(...await engine.search(...args, 1, moves[ply]));
      }
      deep.push(lines);
    }
    const results = { searches, deep };
    try {
      cache[key] = results;
      localStorage.setItem("sf19-lite-v1", JSON.stringify(Object.fromEntries(Object.entries(cache).slice(-10))));
    } catch {}
    return { ...selection, ...results };
  } finally {
    engine.close();
  }
}

// Exploring is independent of the saved review. Superseded searches cannot update the board.
let active;
export function stopExploring() {
  active?.close();
  active = null;
}

export async function explore(fen, display) {
  stopExploring();
  const engine = active = new Stockfish();
  try {
    await engine.init();
    const [line] = await engine.search(fen, 15, 1, 1);
    if (active === engine) display(line);
  } catch {
    if (active === engine) display(null);
  } finally {
    if (active === engine) stopExploring();
  }
}

// Grade one move the way the deep pass grades a game move: a search from the Key moment
// position restricted to that move, at the deep pass's depth and time limit.
export async function gradeMove(fen, uci, depth, seconds) {
  const engine = new Stockfish();
  try {
    await engine.init();
    const [line] = await engine.search(fen, depth, seconds, 1, uci);
    if (line.pv[0] !== uci) throw new Error("Stockfish searched a different move. Please retry.");
    return line;
  } finally {
    engine.close();
  }
}
