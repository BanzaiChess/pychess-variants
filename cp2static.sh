#!/bin/sh
cp ./node_modules/ffish-es6/ffish.wasm static/
cp ./node_modules/ffish-alice-es6/ffish-alice.wasm static/
cp ./node_modules/fairy-stockfish-nnue.wasm/stockfish.* static/
# Banzai / Zero Gravity: our build of the analysis engine replaces the official one
cp ./engine-wasm/stockfish.* static/
cp ./node_modules/@toast-ui/editor/dist/toastui-editor.css static/
cp ./node_modules/@toast-ui/editor/dist/theme/toastui-editor-dark.css static/
