# Motore di analisi nel browser (Banzai e Zero Gravity)

Fairy-Stockfish è distribuito con licenza GPL v3 (vedi LICENSE).

Sorgenti: https://github.com/fairy-stockfish/fairy-stockfish.wasm, ramo nnue, commit 718ebc68,
più le modifiche in sources.patch.

Compilazione: `make build ARCH=wasm largeboards=yes embedded_nnue=no nnue=no minify_js=no`
(Emscripten 3.1.6 con clang 15: in quella sola macchina `main` è stata rinominata con un piccolo adattamento).
