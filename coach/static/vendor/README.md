[cm-chessboard 8.15.8](https://github.com/shaack/cm-chessboard) is bundled locally under the
MIT license in LICENSE. The unmodified standard piece sprite includes the Wikimedia
authors and [CC BY-SA 3.0 attribution](https://creativecommons.org/licenses/by-sa/3.0/).

To refresh the bundle, install cm-chessboard and esbuild in a temporary directory.
Create board.js with these exports and run `npx esbuild board.js --bundle --minify --format=esm --outfile=board.min.js`.
Copy the bundle, LICENSE and the two SVGs from the package's assets directory here.

```js
export {Chessboard, COLOR} from "cm-chessboard/src/Chessboard.js";
export {Arrows} from "cm-chessboard/src/extensions/arrows/Arrows.js";
```

The browser runs the unmodified Stockfish.js 19 lite single-threaded worker
and WASM from npm stockfish@19.0.2. [Corresponding source and build scripts](https://github.com/nmrugg/stockfish.js/tree/v19.0.2)
are available from the authors. See stockfish/Copying.txt for GPLv3.
Copy the two stockfish-19-lite-single files from bin/ and Copying.txt to refresh.

[chess.js 1.4.0](https://github.com/jhlywa/chess.js/tree/v1.4.0) checks legal
moves locally. See chess-LICENSE. Minify dist/esm/chess.js with esbuild
using `--minify --format=esm --outfile=chess.min.js`.
